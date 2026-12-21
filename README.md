<div align="center">
  <img src="assets/vid.png" alt="Video Upscaler Tab" width="49%">
  <img src="assets/img.png" alt="Image / Thumbnail Tab" width="49%">
</div>

# BRIGHT STAR ID — Image & Video Upscaler v0.1

![License: MIT](https://img.shields.io/badge/License-MIT-00f3ff.svg)
![Python: 3.9+](https://img.shields.io/badge/Python-3.9%2B-ff00cc.svg)

A fast, lightweight, cyberpunk-themed desktop **Image & Video Upscaler** built using only the Python standard library (`tkinter`/`ttk`) and powered by `ffmpeg` / `ffprobe`. No heavy external Python packages required.

---

## Key Features

- **Zero External Python Dependencies** — Pure standard library UI (`tkinter` / `ttk`).
- **Two Automatic Video Modes**:
  - **Mode 1 — Direct Upscale**: Scales a single video to 720p, 1080p, 2K, or 4K while copying the original audio stream (`-c:a copy`).
  - **Mode 2 — Upscale + Loop**: When a separate audio track is selected, upscales the short video clip *once* to a temporary MP4, then loops it (`-stream_loop -1 -c:v copy -shortest`) to match the audio duration for dramatic speed savings.
- **Hardware Auto-Detection**: Runs a fast dummy dry-run encode in the background on startup to verify whether `h264_nvenc`, `h264_qsv`, or `h264_amf` actually works on your hardware, automatically falling back to `libx264` (`veryfast`) if none pass.
- **Aspect Ratio Protection**: Preserves landscape (16:9) and portrait (9:16) ratios with even dimensions required by H.264 `yuv420p`, or crops cleanly to fill 16:9 with zero black bars.
- **YouTube-Ready Output**: `.mp4`, H.264, `yuv420p`, and `-movflags +faststart`.
- **Image / Thumbnail Tools**: High-quality `lanczos` scaling, optional sharpening (`Off`, `Light`, `Medium`), and a strict **1.95 MB auto-compress loop** for YouTube Thumbnails (`1280x720` JPG).
- **Safe & Responsive**: Background worker threads, real-time progress bar with ETA, clean Cancel button, collision-safe filenames, and persisted custom output folder via `config.json`.

---

## Requirements

- **Python 3.9+** (with `tkinter` included in standard Windows/macOS installers)
- **FFmpeg & FFprobe** (both binaries are required)

---

## FFmpeg / PATH Setup

1. Download a Windows build of FFmpeg (for example, from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) or [BtbN](https://github.com/BtbN/FFmpeg-Builds/releases)).
2. Extract the archive and locate `ffmpeg.exe` and `ffprobe.exe` inside the `bin` folder.
3. Choose **one** of the following options:
   - **Option A (Portable)**: Copy `ffmpeg.exe` and `ffprobe.exe` (plus any `.dll` files if using a shared build) directly into the same folder as `upscaler.py`.
   - **Option B (System PATH)**: Add the extracted `bin` folder to your Windows Environment Variables (`PATH`), then restart your terminal.

---

## Usage Guide

Double-click `run.bat` (or run `python upscaler.py` from a terminal).

### Tab 1: Video Upscaler
1. Select your **Source Video** (`.mp4`, `.mkv`, `.mov`, `.avi`, `.webm`).
2. *(Optional)* Select a **Separate Audio** file (`.mp3`, `.wav`, `.m4a`, `.aac`, `.flac`, `.ogg`) to automatically activate **Mode 2 — Upscale + Loop**.
3. Choose your **Target Resolution**, **Aspect Ratio**, and **Frame Rate (FPS)**.
4. Review the auto-tuned **Performance / Encoder** settings (manually editable at any time).
5. Optionally pick a custom **Output Folder** (remembered in `config.json`).
6. Click **Start Processing** and monitor progress, ETA, and the **Activity Log**.

### Tab 2: Image / Thumbnail Tools
1. Select your **Source Image** (`.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`).
2. Choose a **Resolution Preset**:
   - Selecting **YouTube Thumbnail (1280x720)** automatically switches Aspect Ratio to **Crop to Fill 16:9**, locks output to **JPG**, and runs an automatic `-q:v` compression loop to stay safely under **1.95 MB**.
3. Choose your **Sharpening** level (`Off`, `Light`, `Medium`) and output format (`JPG` or `PNG` for non-thumbnail presets).
4. Click **Start Processing**.

---

## Troubleshooting

- **"Missing Dependencies" (`Missing required tool(s): ffmpeg / ffprobe`)**: Make sure both `ffmpeg.exe` and `ffprobe.exe` (and `.dll` files for shared builds) are in the same folder as `upscaler.py` or on your system `PATH`.
- **Hardware encoder falls back to `libx264`**: Older GPUs may list `h264_nvenc`/`h264_qsv`/`h264_amf` without supporting them. The startup dry-run probe automatically detects this and safely selects `libx264`.
- **Output folder error**: Verify the selected drive/folder exists and that you have write permission.

---

## Author / Credits

Created by **Zefrov | BRIGHT STAR ID**  
GitHub: [https://github.com/zefrov/video-img-upscaler](https://github.com/zefrov/video-img-upscaler)

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
```[cite: 13, 14, 16]
