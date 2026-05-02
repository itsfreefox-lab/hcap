#!/usr/bin/env python3

import asyncio
import random
import re
import time
import os
import base64
from io import BytesIO
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from playwright.async_api import async_playwright, Page, BrowserContext
from playwright_stealth import stealth_async
from PIL import Image
import numpy as np
import cv2
from transformers import CLIPProcessor, CLIPModel
import torch
import requests

app = FastAPI(title="Advanced hCaptcha Solver API", version="3.1")

# Enable CORS for browser extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy load CLIP model to save memory
clip_processor = None
clip_model = None
device = "cuda" if torch.cuda.is_available() else "cpu"

def load_clip_model():
    global clip_processor, clip_model
    if clip_processor is None or clip_model is None:
        print("🔄 Loading CLIP model (lazy)...")
        # Use smaller model for memory efficiency
        clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch16")
        clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch16").to(device)
        # Enable eval mode and gradient checkpointing for memory
        clip_model.eval()
        print(f"✅ Model ready on {device}")
    return clip_processor, clip_model

async def human_delay(min_ms: int = 500, max_ms: int = 1500):
    await asyncio.sleep(random.uniform(min_ms, max_ms) / 1000)

def solve_image_with_ai(image_bytes: bytes, target: str) -> float:
    processor, model = load_clip_model()
    
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    # Resize to smaller size for memory efficiency
    image = image.resize((224, 224))
    
    inputs = processor(
        text=[f"a photo of {target}", "other objects"],
        images=image,
        return_tensors="pt",
        padding=True
    ).to(device)
    
    with torch.no_grad():
        outputs = model(**inputs)
    
    probs = outputs.logits_per_image.softmax(dim=1)
    return probs[0][0].item()

async def get_hcaptcha_token(page: Page) -> Optional[str]:
    try:
        for name in ["h-captcha-response", "g-recaptcha-response"]:
            token = await page.get_attribute(f'textarea[name="{name}"]', "value")
            if token and len(token) > 10:
                return token
        token = await page.evaluate("() => document.querySelector('[name=\"h-captcha-response\"]')?.value")
        return token if token and len(token) > 10 else None
    except:
        return None

async def solve_puzzle(challenge_frame) -> bool:
    try:
        print("🧩 Detecting puzzle points...")
        canvas = await challenge_frame.wait_for_selector("canvas", timeout=5000)
        if not canvas: return False
        
        # Take screenshot of canvas to find puzzle piece and slot
        screenshot = await canvas.screenshot()
        img = Image.open(BytesIO(screenshot)).convert("RGB")
        img_array = np.array(img)
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        
        # Simple circle/blob detection for puzzle slot
        circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1, minDist=30, param1=50, param2=30, minRadius=10, maxRadius=40)
        
        if circles is not None:
            circles = np.uint16(np.around(circles))
            points = sorted([{'x': int(c[0]), 'y': int(c[1])} for c in circles[0, :]], key=lambda p: (p['y'], p['x']))
            
            if len(points) >= 2:
                print(f"✅ Found {len(points)} points. Performing drag...")
                start, end = points[0], points[1]
                
                # Perform drag and drop
                box = await canvas.bounding_box()
                await challenge_frame.page.mouse.move(box['x'] + start['x'], box['y'] + start['y'])
                await challenge_frame.page.mouse.down()
                await asyncio.sleep(0.5)
                await challenge_frame.page.mouse.move(box['x'] + end['x'], box['y'] + end['y'], steps=20)
                await asyncio.sleep(0.5)
                await challenge_frame.page.mouse.up()
                return True
        return False
    except Exception as e:
        print(f"❌ Puzzle error: {e}")
        return False

async def solve_hcaptcha_logic(sitekey: str, url: str) -> Dict:
    async with async_playwright() as p:
        # Memory-optimized browser launch
        browser = await p.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--disable-software-rasterizer',
                '--disable-extensions',
                '--disable-background-networking',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--no-zygote',
                '--single-process',  # Reduces memory but less stable
                '--memory-pressure-off'
            ]
        )
        context = await browser.new_context(
            viewport={'width': 1280, 'height': 720},  # Smaller viewport
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        await stealth_async(page)
        
        try:
            print(f"🚀 Navigating to: {url}")
            await page.goto(url, wait_until="networkidle")
            await human_delay(2000, 4000)
            
            hcaptcha_iframe_selector = "iframe[src*='hcaptcha.com/captcha/v1/']"
            await page.wait_for_selector(hcaptcha_iframe_selector, timeout=15000)
            
            iframes = await page.query_selector_all(hcaptcha_iframe_selector)
            checkbox_frame = None
            for frame in iframes:
                src = await frame.get_attribute("src")
                if "checkbox" in src:
                    checkbox_frame = await frame.content_frame()
                    break
            
            if not checkbox_frame: return {"success": False, "error": "Checkbox iframe not found"}
            
            await checkbox_frame.click("#anchor")
            print("✅ Checkbox clicked")
            await human_delay(2000, 4000)
            
            challenge_frame = None
            for frame in await page.query_selector_all(hcaptcha_iframe_selector):
                src = await frame.get_attribute("src")
                if "challenge" in src:
                    challenge_frame = await frame.content_frame()
                    break
            
            if not challenge_frame:
                token = await get_hcaptcha_token(page)
                return {"success": True, "token": token, "method": "auto_solve"} if token else {"success": False, "error": "No challenge and no token"}

            # Detect challenge type
            is_puzzle = await challenge_frame.query_selector("canvas")
            
            if is_puzzle:
                print("🎯 Puzzle detected")
                success = await solve_puzzle(challenge_frame)
                await human_delay(2000, 3000)
            else:
                print("🎯 Image grid detected")
                await challenge_frame.wait_for_selector(".prompt-text", timeout=10000)
                prompt_text = await challenge_frame.inner_text(".prompt-text")
                match = re.search(r'Select all ([a-z ]+)', prompt_text, re.IGNORECASE)
                target = match.group(1).strip().rstrip('s').lower() if match else "object"
                
                img_elements = await challenge_frame.query_selector_all(".task-image")
                for i, img_element in enumerate(img_elements):
                    img_style = await img_element.get_attribute("style")
                    img_url_match = re.search(r'url\("(.+)"\)', img_style)
                    if img_url_match:
                        img_response = requests.get(img_url_match.group(1))
                        if solve_image_with_ai(img_response.content, target) > 0.50:
                            await img_element.click()
                            await human_delay(200, 500)
                
                await challenge_frame.click(".button-submit")
                await human_delay(2000, 4000)
            
            token = await get_hcaptcha_token(page)
            return {"success": True, "token": token} if token else {"success": False, "error": "Token not received after solve"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            await browser.close()

@app.get("/solve")
async def solve(sitekey: str = Query(...), url: str = Query(...)):
    result = await solve_hcaptcha_logic(sitekey, url)
    return JSONResponse(content=result)

@app.get("/health")
async def health():
    return {"status": "online"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
