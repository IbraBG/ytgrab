"""
YTGrab Backend — FastAPI + yt-dlp
Downloads YouTube videos and serves them to the frontend.
"""

import asyncio
import json
import os
import re
import shutil
import tempfile
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

app = FastAPI(title="YTGrab API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Storage ──────────────────────────────────────────────────────
DOWNLOAD_DIR = Path(tempfile.gettempdir()) / "ytgrab_downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Track active downloads: job_id -> info
jobs: dict[str, dict] = {}

# Clean files older than 30 min
def cleanup_old_files():
    now = time.time()
    for f in DOWNLOAD_DIR.iterdir():
        if f.is_file() and now - f.stat().st_mtime > 1800:
            f.unlink(missing_ok=True)


# ── Routes ───────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"status": "ok", "service": "YTGrab API"}


@app.get("/api/info")
async def get_video_info(url: str = Query(..., description="YouTube URL")):
    """Fetch video metadata without downloading."""
    cleanup_old_files()

    cmd = [
        "yt-dlp",
        "--dump-json",
        "--no-download",
        "--no-warnings",
        url,
    ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        return JSONResponse(
            status_code=400,
            content={"error": stderr.decode().strip() or "Failed to fetch video info"},
        )

    data = json.loads(stdout.decode())

    # Collect available qualities
    formats = []
    seen = set()
    for f in data.get("formats", []):
        h = f.get("height")
        if h and h not in seen and h >= 360:
            seen.add(h)
            formats.append(h)
    formats.sort(reverse=True)

    return {
        "id": data.get("id"),
        "title": data.get("title", "video"),
        "thumbnail": data.get("thumbnail"),
        "duration": data.get("duration"),
        "channel": data.get("channel") or data.get("uploader"),
        "view_count": data.get("view_count"),
        "formats": formats,
    }


@app.get("/api/direct")
async def get_direct_url(
    url: str = Query(...),
    quality: str = Query("best"),
    format: str = Query("mp4"),
    audio_only: bool = Query(False),
):
    """
    Return direct YouTube CDN download URLs.
    The browser downloads directly from Google — no server bandwidth used.
    For video+audio (best quality), returns separate streams that need merging.
    For 720p and below, returns a single progressive stream when available.
    """
    cmd = ["yt-dlp", "--no-warnings", "-g", "--print", "filename"]

    if audio_only or format == "mp3":
        cmd += ["-f", "ba/b"]
    else:
        if quality == "best":
            # Try progressive (single file, v+a) first, fallback to best separate
            cmd += ["-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/best"]
        else:
            h = int(quality)
            if h <= 720:
                # Progressive streams exist up to 720p
                cmd += ["-f", f"best[height<={h}][ext=mp4]/bv*[height<={h}][ext=mp4]+ba[ext=m4a]/b[height<={h}]"]
            else:
                cmd += ["-f", f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/b[height<={h}][ext=mp4]"]

    cmd += [url]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        return JSONResponse(
            status_code=400,
            content={"error": stderr.decode().strip() or "Failed to get download URL"},
        )

    lines = stdout.decode().strip().split("\n")
    # yt-dlp -g prints URLs (1 or 2), then --print filename prints the filename
    urls = [l for l in lines if l.startswith("http")]
    filename = lines[-1] if not lines[-1].startswith("http") else "video.mp4"

    if len(urls) == 1:
        # Single progressive stream — browser can download directly
        return {
            "mode": "direct",
            "url": urls[0],
            "filename": filename,
        }
    elif len(urls) >= 2:
        # Separate video + audio — need server-side merge for best quality
        # Fall back to server download via WebSocket
        return {
            "mode": "merge_needed",
            "video_url": urls[0],
            "audio_url": urls[1],
            "filename": filename,
            "message": "Best quality requires merging video + audio on the server",
        }

    return JSONResponse(status_code=400, content={"error": "No download URL found"})


@app.websocket("/ws/download")
async def websocket_download(ws: WebSocket):
    """
    WebSocket endpoint for downloading with real-time progress.

    Client sends JSON:
    {
        "url": "https://...",
        "quality": "best" | "1080" | "720" | "480" | "360",
        "format": "mp4" | "mp3" | "webm",
        "audio_only": false,
        "filename": "optional custom name",
        "start_time": "1:23",   // optional trim start
        "end_time": "2:45"      // optional trim end
    }
    """
    await ws.accept()

    try:
        msg = await ws.receive_text()
        data = json.loads(msg)
    except (WebSocketDisconnect, json.JSONDecodeError):
        return

    url = data.get("url", "")
    quality = data.get("quality", "best")
    fmt = data.get("format", "mp4")
    audio_only = data.get("audio_only", False)
    custom_name = data.get("filename", "").strip()
    start_time = data.get("start_time", "").strip()
    end_time = data.get("end_time", "").strip()

    if not url:
        await ws.send_json({"type": "error", "message": "No URL provided"})
        await ws.close()
        return

    job_id = str(uuid.uuid4())[:8]
    out_template = str(DOWNLOAD_DIR / f"{job_id}_%(title)s.%(ext)s")

    # Build yt-dlp command
    cmd = ["yt-dlp", "--newline", "--no-mtime"]

    if audio_only or fmt == "mp3":
        cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0"]
        cmd += ["-f", "ba/b"]
    else:
        if quality == "best":
            if fmt == "webm":
                cmd += ["-f", "bv*+ba/b"]
            else:
                cmd += ["-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]"]
        else:
            h = int(quality)
            if fmt == "webm":
                cmd += ["-f", f"bv*[height<={h}]+ba/b[height<={h}]"]
            else:
                cmd += ["-f", f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/b[height<={h}][ext=mp4]"]

        if fmt in ("mp4", "webm"):
            cmd += ["--merge-output-format", fmt]

    # Trim timestamps
    postprocessor_args = []
    if start_time or end_time:
        ff_args = []
        if start_time:
            ff_args.append(f"-ss {start_time}")
        if end_time:
            ff_args.append(f"-to {end_time}")
        cmd += ["--postprocessor-args", f"ffmpeg:{' '.join(ff_args)}"]

    # No audio flag (video without sound)
    if data.get("no_audio", False) and not audio_only:
        cmd += ["-f", f"bv*[height<={quality if quality != 'best' else '4320'}][ext=mp4]/bv*[ext=mp4]"]

    cmd += ["-o", out_template, url]

    await ws.send_json({"type": "start", "job_id": job_id})

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )

    # Stream progress
    try:
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            text = line.decode("utf-8", errors="replace").strip()

            # Parse progress: [download]  45.2% of  120.00MiB at  5.00MiB/s ETA 00:12
            progress_match = re.search(
                r"\[download\]\s+([\d.]+)%\s+of\s+~?([\d.]+\w+)\s+at\s+([\d.]+\w+/s)\s+ETA\s+(\S+)",
                text,
            )
            if progress_match:
                await ws.send_json({
                    "type": "progress",
                    "percent": float(progress_match.group(1)),
                    "size": progress_match.group(2),
                    "speed": progress_match.group(3),
                    "eta": progress_match.group(4),
                })
            elif "[download] 100%" in text:
                await ws.send_json({"type": "progress", "percent": 100})
            elif "[Merger]" in text or "[ExtractAudio]" in text:
                await ws.send_json({"type": "status", "message": "Finalisation..."})
            elif "ERROR" in text:
                await ws.send_json({"type": "error", "message": text})

    except WebSocketDisconnect:
        proc.kill()
        return

    await proc.wait()

    if proc.returncode != 0:
        await ws.send_json({"type": "error", "message": "Download failed"})
        await ws.close()
        return

    # Find the downloaded file
    downloaded = None
    for f in DOWNLOAD_DIR.iterdir():
        if f.name.startswith(job_id):
            downloaded = f
            break

    if not downloaded:
        await ws.send_json({"type": "error", "message": "File not found after download"})
        await ws.close()
        return

    # Rename if custom name provided
    if custom_name:
        safe_name = re.sub(r'[^\w\s\-.]', '', custom_name)
        ext = downloaded.suffix
        if not safe_name.endswith(ext):
            safe_name += ext
        new_path = downloaded.parent / f"{job_id}_{safe_name}"
        downloaded.rename(new_path)
        downloaded = new_path

    # Store job info
    final_name = downloaded.name[len(job_id) + 1:]  # Remove job_id prefix
    jobs[job_id] = {
        "path": str(downloaded),
        "filename": final_name,
        "size": downloaded.stat().st_size,
    }

    await ws.send_json({
        "type": "done",
        "job_id": job_id,
        "filename": final_name,
        "size": downloaded.stat().st_size,
        "download_url": f"/api/file/{job_id}",
    })
    await ws.close()


@app.get("/api/file/{job_id}")
async def download_file(job_id: str):
    """Serve the downloaded file."""
    job = jobs.get(job_id)
    if not job or not Path(job["path"]).exists():
        return JSONResponse(status_code=404, content={"error": "File not found or expired"})

    return FileResponse(
        path=job["path"],
        filename=job["filename"],
        media_type="application/octet-stream",
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
