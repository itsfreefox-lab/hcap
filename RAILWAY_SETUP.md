# Railway.com Deployment Guide (Recommended)

## Why Railway over Render?
- **2GB RAM** (vs 512MB on Render) ✅
- **No sleep mode** on free plan ✅
- **Better for AI/ML workloads**

## Step 1: Sign Up
1. [railway.app](https://railway.app) যান
2. GitHub দিয়ে login করুন

## Step 2: New Project
1. Dashboard → **New Project**
2. **Deploy from GitHub repo**
3. আপনার repo সিলেক্ট করুন

## Step 3: Deploy Settings
Railway auto-detect করবে:
- **Dockerfile** থেকে build করবে
- Port auto-detect

Manual settings:
```yaml
Start Command: (auto-detected from Dockerfile)
Healthcheck: /health
Port: 10000
```

## Step 4: Environment Variables (Optional)
```
PORT=10000
PYTORCH_NO_CUDA_MEMORY_CACHING=1
```

## Step 5: Deploy
**Deploy** ক্লিক করুন!

URL পাবেন:
```
https://hcaptcha-solver-production.up.railway.app
```

---

## Step 6: Extension Update
Extension popup-এ নতুন URL দিন:
```
https://your-project.up.railway.app
```

---

## ⚡ Benefits
- **Never sleeps** (always ready)
- **2GB RAM** (CLIP model + Browser easily fits)
- **Faster** than Render

## 💰 Pricing
- **Free tier:** $5/month credit
- এত কম usage-এ ফ্রি থাকবে

---

## Test
```bash
curl https://your-url.up.railway.app/health
```
