# Render.com Deployment Guide

## Step 1: GitHub-এ Push করুন

```bash
git add .
git commit -m "Setup for Render deployment"
git push
```

## Step 2: Render.com-এ Account খুলুন

1. [render.com](https://render.com) যান
2. GitHub দিয়ে Sign up করুন
3. Dashboard-এ **New +** → **Web Service** ক্লিক করুন

## Step 3: Web Service Configure করুন

| Setting | Value |
|---------|-------|
| Name | `hcaptcha-solver` (or your choice) |
| Runtime | **Docker** |
| Branch | `main` |
| Root Directory | (blank) |
| Dockerfile Path | `./Dockerfile` |
| Plan | **Free** |

### Environment Variables:
```
PORT=10000
```

## Step 4: Deploy করুন

**Create Web Service** ক্লিক করুন।

Build ৫-১০ মিনিট লাগবে (Playwright browsers download করে)।

## Step 5: URL নিন

Deploy হলে উপরে URL দেখাবে:
```
https://hcaptcha-solver-xxx.onrender.com
```

## Step 6: Extension-এ URL Update করুন

Extension popup-এ গিয়ে নতুন URL দিন:
```
https://hcaptcha-solver-xxx.onrender.com
```

---

## ⚠️ Free Plan Limitations

- **Sleep after 15 min inactivity** (first request slow)
- **512 MB RAM** (স্টার্টআপে সময় লাগে)
- **100 GB bandwidth/month**

**Sleep issue fix:**
Cron job দিয়ে ১০ মিনিট পরপর ping করুন:
```bash
# UptimeRobot বা similar service ব্যবহার করুন
# Or: render.com-এ "Keep Alive" addon (paid)
```

---

## 🔧 Troubleshooting

### Build failed?
```
Dockerfile-এ সমস্যা হলে Render dashboard-এ Logs দেখুন
```

### Playwright browser error?
```
Dockerfile-এ `playwright install chromium` আছে কিনা চেক করুন
```

### CORS error?
```
app.py-এ CORS middleware enable আছে (already added)
```

---

## 📝 Health Check

Deploy হলে test করুন:
```bash
curl https://your-url.onrender.com/health
```

Response:
```json
{"status": "online"}
```
