<p align="center">
  <img src="frontend/icon-512.png" width="120" alt="YTGrab logo">
</p>

<h1 align="center">YTGrab</h1>

<p align="center">
  <strong>Download YouTube videos in the highest quality available.</strong><br>
  Free, open-source, no ads, no account needed.
</p>

<p align="center">
  <a href="https://ibrabg.github.io/ytgrab/frontend/">Try it now</a> · 
  <a href="#-install-as-app">Install as app</a> · 
  <a href="#-deploy-your-own">Self-host</a>
</p>

---

## Why YTGrab?

Most YouTube downloaders are full of ads, install malware, or cap quality at 720p. YTGrab is different:

- **No ads, no popups, no tracking** — the code is right here, check for yourself
- **Direct download from YouTube's CDN** — your browser downloads straight from Google's servers, not through our backend, so it's as fast as your internet allows
- **Works on your phone** — install it like an app on iPhone or Android, no App Store needed
- **Built for video editors** — trim clips, mute audio, rename files, pick your quality, and get clean source footage ready for After Effects, Premiere, DaVinci or CapCut

## ✨ Features

| Feature | Description |
|---|---|
| 🎬 **Up to 4K** | Download the best quality available — 4K, 1080p, 720p, you choose |
| ⚡ **Direct download** | Files come straight from YouTube's CDN — no server bottleneck |
| ✂️ **Trim clips** | Set start and end timestamps, download only the part you need |
| 🔇 **Mute option** | Download video without audio — perfect for edits with custom music |
| ✏️ **Rename** | Set a custom filename before downloading |
| 🎵 **MP3 extract** | Pull just the audio from any video |
| 📱 **PWA** | Install as an app on iOS, Android, Mac or Windows — works offline |
| 📊 **Live progress** | Real-time download progress with speed and ETA |

## 🎯 Use Cases

**🎬 Video editors — K-pop edits, AMVs, fan edits**
Download fancams and scenepacks in full quality, trim to the exact clip you need, remove the original audio so you can drop your own track in After Effects.

**🎵 Music producers & DJs**
Extract audio from live performances, remixes, or samples in high-quality MP3.

**📚 Students & researchers**
Save lectures, tutorials, and talks for offline viewing. Trim to the section that matters.

**📱 Anyone on mobile**
No app to install from a store. Open the link, add to home screen, paste a YouTube link, done.

**🌐 Content creators**
Download your own videos from YouTube to repurpose on other platforms, without re-rendering from your editing timeline.

## ⚡ How It Works

```
You paste a link
       ↓
Our server extracts the direct YouTube URL (lightweight, fast)
       ↓
Your browser downloads directly from Google's CDN (full speed)
```

No files pass through our server for standard downloads. The backend is only used for operations that need processing: trimming, muting, or merging separate video+audio streams for 4K.

## 📱 Install as App

| Platform | How |
|---|---|
| **iPhone / iPad** | Open in Safari → tap Share → "Add to Home Screen" |
| **Android** | Open in Chrome → tap "Add to Home Screen" when prompted |
| **Mac / Windows** | Chrome shows an install icon in the address bar |

The app works offline and launches from your home screen like a native app.

## 🚀 Deploy Your Own

Want to run your own instance? Three options:

### Option 1 — Docker (recommended)

```bash
git clone https://github.com/IbraBG/ytgrab.git
cd ytgrab/backend
docker build -t ytgrab-api .
docker run -p 8000:8000 ytgrab-api
```

Then open `frontend/index.html` and change the API URL:

```js
const API_BASE = 'http://localhost:8000';
```

### Option 2 — Manual

```bash
cd backend
pip install -r requirements.txt
python main.py
```

Requires Python 3.10+, FFmpeg, yt-dlp, and Deno or Node.js 22+.

### Option 3 — Cloud deploy

Deploy the `backend/` folder to any Docker-compatible host:

| Host | Free tier | Notes |
|---|---|---|
| [Render](https://render.com) | ✅ Yes | Sleeps after 15 min, ~30s cold start |
| [Railway](https://railway.app) | $5/mo credits | Always on |
| [Fly.io](https://fly.io) | ✅ Yes | 3 free VMs |

Serve `frontend/` on GitHub Pages, Vercel, or Netlify (it's static HTML).

## 🛠 Tech Stack

- **Frontend**: Vanilla HTML/CSS/JS — no framework, no build step, under 20KB
- **Backend**: Python FastAPI + yt-dlp
- **PWA**: Service Worker + Web App Manifest
- **Download**: Direct YouTube CDN URLs via yt-dlp, WebSocket fallback for server-side processing

## 🤝 Contributing

PRs welcome. Ideas for v2:

- [ ] Playlist support (batch download)
- [ ] Download history (localStorage)
- [ ] Auto-crop to 9:16 for TikTok/Reels
- [ ] Extract frames as PNG at specific timestamps
- [ ] Thumbnail download
- [ ] Dark/light mode toggle

## 📄 License

MIT — do whatever you want with it.

## ⚠️ Disclaimer

This tool is for downloading videos you have the right to download: your own content, Creative Commons, public domain, or with the creator's permission. Respect copyright and YouTube's Terms of Service. The authors are not responsible for misuse.
