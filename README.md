# ⬇ YTGrab

**Download YouTube videos in high quality.** Free, open-source, no ads.

Built for video editors who need clean source footage for their edits.

![YTGrab Screenshot](screenshot.png)

## ✨ Features

- 🎬 **Best quality** — up to 4K, any resolution
- 📱 **Works on mobile** — responsive PWA, install on iOS & Android
- ✂️ **Trim clips** — set start & end time, download only what you need
- 🔇 **Mute option** — download video without audio
- ✏️ **Rename** — custom filename before downloading
- 🎵 **MP3 extract** — audio-only download
- 📊 **Real-time progress** — WebSocket-powered progress bar

## 🚀 Deploy Your Own

### Option 1: One-click Railway deploy

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/template/ytgrab)

### Option 2: Manual deploy

#### Backend

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The API runs on `http://localhost:8000`.

#### Frontend

Serve the `frontend/` folder with any static host (GitHub Pages, Vercel, Netlify...).

Edit `index.html` and set your backend URL:
```js
const API_BASE = 'https://your-backend-url.com';
```

### Option 3: Docker

```bash
cd backend
docker build -t ytgrab-api .
docker run -p 8000:8000 ytgrab-api
```

## 📱 Install as App

- **Android**: Open the site in Chrome → "Add to Home Screen"
- **iPhone/iPad**: Open in Safari → Share → "Add to Home Screen"
- **Desktop**: Chrome shows an install prompt automatically

## ⚙️ Requirements (backend)

- Python 3.10+
- FFmpeg
- yt-dlp
- Deno or Node.js 22+ (for YouTube's JS challenges)

## 📄 License

MIT — do whatever you want with it.

## ⚠️ Disclaimer

This tool is for downloading videos you have the right to download (Creative Commons, your own content, etc.). Respect copyright and YouTube's Terms of Service.
