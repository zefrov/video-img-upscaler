"""
BRIGHT STAR ID - Image & Video Upscaler (v0.1)
Author : Zefrov | BRIGHT STAR ID
GitHub : https://github.com/zefrov/video-img-upscaler
License: MIT
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

APP_NAME = "BRIGHT STAR ID — Image & Video Upscaler"
VERSION = "v0.1"
AUTHOR = "Zefrov"
BRAND = "BRIGHT STAR ID"
REPO_URL = "https://github.com/zefrov/video-img-upscaler"

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"

# Cyberpunk Neon palette
BG_MAIN = "#0b0714"
BG_PANEL = "#130b24"
BG_INPUT = "#080410"
CYAN = "#00f3ff"
MAGENTA = "#ff00cc"
FG_TEXT = "#e6e6ff"
FG_MUTED = "#8f88b5"
WARN = "#ffcc00"
ERR = "#ff3366"
OK = "#00ff99"

UI_FONT = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
MONO_FONT = "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

VIDEO_RES = {
    "720p (1280x720)": (1280, 720, "_720p"),
    "1080p (1920x1080)": (1920, 1080, "_1080p"),
    "2K (2560x1440)": (2560, 1440, "_2K"),
    "4K (3840x2160)": (3840, 2160, "_4K"),
}

IMAGE_RES = {
    "YouTube Thumbnail (1280x720)": (1280, 720, "_thumb"),
    "HD (1920x1080)": (1920, 1080, "_1080p"),
    "2K (2560x1440)": (2560, 1440, "_2K"),
    "4K (3840x2160)": (3840, 2160, "_4K"),
}

FPS_LIST = ["Original", "24", "25", "30", "60", "Custom"]
ASPECT_VIDEO = ["Preserve Ratio", "Crop to Fill 16:9 (Uniform)"]
ASPECT_IMAGE = ["Preserve Ratio", "Crop to Fill 16:9"]
ENCODERS = ["libx264", "h264_nvenc", "h264_qsv", "h264_amf"]
PRESETS = ["ultrafast", "veryfast", "medium"]
SHARPEN = {
    "Off": "",
    "Light": "unsharp=3:3:0.5:3:3:0.0",
    "Medium": "unsharp=5:5:0.8:5:5:0.0",
}

YT_THUMB = "YouTube Thumbnail (1280x720)"
YT_LIMIT = int(1.95 * 1024 * 1024)


def fmt_time(sec):
    if sec < 0 or sec != sec:
        return "00:00"
    total = int(round(sec))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


def fmt_size(b):
    if b >= 1024 * 1024:
        return f"{b / (1024 * 1024):.2f} MB"
    return f"{b / 1024:.1f} KB"


def even(n):
    return max(2, int(round(n / 2.0)) * 2)


def safe_out_path(folder, stem, tag, ext):
    if not ext.startswith("."):
        ext = "." + ext
    p = folder / f"{stem}{tag}{ext}"
    i = 1
    while p.exists():
        p = folder / f"{stem}{tag}_{i}{ext}"
        i += 1
    return p


def find_bin(name):
    exe = f"{name}.exe" if sys.platform == "win32" else name
    local = BASE_DIR / exe
    if local.is_file():
        return str(local)
    return shutil.which(name)


def load_cfg():
    if CONFIG_FILE.is_file():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_cfg(data):
    try:
        CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def check_dir(path_str):
    try:
        d = Path(path_str).expanduser().resolve()
        d.mkdir(parents=True, exist_ok=True)
        probe = d / f".write_test_{os.getpid()}"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True, d, ""
    except Exception as e:
        return False, None, str(e)


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} {VERSION}")
        self.root.configure(bg=BG_MAIN)
        self.root.geometry("900x760")
        self.root.minsize(800, 660)

        self.cfg = load_cfg()
        self.ffmpeg = find_bin("ffmpeg")
        self.ffprobe = find_bin("ffprobe")

        self.proc = None
        self.proc_lock = threading.Lock()
        self.running = False
        self.cancelled = False
        self.temps = []

        # Shared vars
        self.out_dir = tk.StringVar(value=self.cfg.get("last_output_dir", ""))
        self.progress = tk.DoubleVar(value=0.0)
        self.status = tk.StringVar(value="Idle — Ready")

        # Video vars
        self.vid_path = tk.StringVar()
        self.aud_path = tk.StringVar()
        self.vid_res = tk.StringVar(value="1080p (1920x1080)")
        self.vid_aspect = tk.StringVar(value=ASPECT_VIDEO[0])
        self.vid_fps = tk.StringVar(value="Original")
        self.vid_custom_fps = tk.StringVar(value="30")
        self.encoder = tk.StringVar(value="libx264")
        self.preset = tk.StringVar(value="veryfast")
        self.threads = tk.StringVar(value=str(self._default_threads()))
        self.mode_hint = tk.StringVar(value="Mode: Waiting for video selection")

        # Image vars
        self.img_path = tk.StringVar()
        self.img_res = tk.StringVar(value=YT_THUMB)
        self.img_aspect = tk.StringVar(value=ASPECT_IMAGE[1])
        self.img_sharp = tk.StringVar(value="Light")
        self.img_fmt = tk.StringVar(value="JPG")

        self._style()
        self._build_ui()
        self._on_img_res_change()

        self.log(f"Image & Video Upscaler {VERSION} by {AUTHOR} | {BRAND}", "cyan")
        self._check_bins()
        if self.ffmpeg:
            threading.Thread(target=self._detect_hw, daemon=True).start()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _default_threads(self):
        c = os.cpu_count() or 2
        if c <= 2:
            return c
        return c - 1 if c <= 4 else c - 2

    def _style(self):
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure(".", background=BG_MAIN, foreground=FG_TEXT, font=(UI_FONT, 9))
        s.configure("TFrame", background=BG_MAIN)
        s.configure("Panel.TFrame", background=BG_PANEL)
        s.configure("TLabel", background=BG_PANEL, foreground=FG_TEXT)
        s.configure("Main.TLabel", background=BG_MAIN, foreground=FG_TEXT)
        s.configure("Muted.TLabel", background=BG_PANEL, foreground=FG_MUTED, font=(UI_FONT, 8))
        s.configure("Footer.TLabel", background=BG_MAIN, foreground=FG_MUTED, font=(UI_FONT, 8))
        s.configure("Warn.TLabel", background=BG_PANEL, foreground=WARN, font=(MONO_FONT, 8, "bold"))
        s.configure("Title.TLabel", background=BG_MAIN, foreground=CYAN, font=(UI_FONT, 15, "bold"))
        s.configure("Ver.TLabel", background=BG_MAIN, foreground=MAGENTA, font=(UI_FONT, 9, "bold"))
        s.configure("Box.TLabelframe", background=BG_PANEL, bordercolor=CYAN, relief="solid", borderwidth=1)
        s.configure("Box.TLabelframe.Label", background=BG_PANEL, foreground=CYAN, font=(UI_FONT, 9, "bold"))

        s.configure("Neon.TNotebook", background=BG_MAIN, borderwidth=0)
        s.configure("Neon.TNotebook.Tab", background=BG_PANEL, foreground=FG_MUTED, padding=[16, 7], font=(UI_FONT, 10, "bold"), borderwidth=0)
        s.map("Neon.TNotebook.Tab", background=[("selected", BG_INPUT)], foreground=[("selected", CYAN)])

        s.configure("Neon.TEntry", fieldbackground=BG_INPUT, foreground=FG_TEXT, insertcolor=CYAN, bordercolor="#2a1f47")
        s.configure("Neon.TCombobox", fieldbackground=BG_INPUT, background="#1e1538", foreground=FG_TEXT, arrowcolor=CYAN, bordercolor="#2a1f47")
        s.map("Neon.TCombobox", fieldbackground=[("readonly", BG_INPUT), ("disabled", "#110c1c")], foreground=[("readonly", FG_TEXT), ("disabled", FG_MUTED)])

        s.configure("Start.TButton", background=CYAN, foreground="#05030a", font=(UI_FONT, 10, "bold"), padding=[14, 7], borderwidth=0)
        s.map("Start.TButton", background=[("active", "#4ef7ff"), ("disabled", "#25303d")], foreground=[("disabled", "#6a7480")])
        s.configure("Stop.TButton", background=ERR, foreground="#ffffff", font=(UI_FONT, 10, "bold"), padding=[14, 7], borderwidth=0)
        s.map("Stop.TButton", background=[("active", "#ff5c85"), ("disabled", "#3a1c28")], foreground=[("disabled", "#7d5b68")])
        s.configure("Btn.TButton", background="#21163b", foreground=FG_TEXT, padding=[10, 5], borderwidth=1, bordercolor="#3c2a66")
        s.map("Btn.TButton", background=[("active", "#2f2054")], foreground=[("active", CYAN)])

        s.configure("Neon.Horizontal.TProgressbar", troughcolor=BG_INPUT, background=CYAN, bordercolor="#2a1f47", thickness=15)

    def _build_ui(self):
        wrap = ttk.Frame(self.root, padding=(14, 10, 14, 6))
        wrap.pack(fill="both", expand=True)

        hdr = ttk.Frame(wrap)
        hdr.pack(fill="x", pady=(0, 8))
        ttk.Label(hdr, text=APP_NAME, style="Title.TLabel").pack(side="left")
        ttk.Label(hdr, text=VERSION, style="Ver.TLabel").pack(side="left", padx=(8, 0), pady=(4, 0))

        self.tabs = ttk.Notebook(wrap, style="Neon.TNotebook")
        self.tabs.pack(fill="x", pady=(0, 8))

        vid_tab = ttk.Frame(self.tabs, style="Panel.TFrame", padding=12)
        img_tab = ttk.Frame(self.tabs, style="Panel.TFrame", padding=12)
        self.tabs.add(vid_tab, text="  Video Upscaler  ")
        self.tabs.add(img_tab, text="  Image / Thumbnail Tools  ")

        self._build_video_tab(vid_tab)
        self._build_image_tab(img_tab)

        out_box = ttk.LabelFrame(wrap, text=" Output Destination ", style="Box.TLabelframe", padding=10)
        out_box.pack(fill="x", pady=(0, 8))
        out_box.columnconfigure(1, weight=1)
        ttk.Label(out_box, text="Output Folder:").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(out_box, textvariable=self.out_dir, style="Neon.TEntry").grid(row=0, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(out_box, text="Browse...", style="Btn.TButton", command=self._pick_out_dir).grid(row=0, column=2, padx=(0, 4))
        ttk.Button(out_box, text="Clear", style="Btn.TButton", command=self._clear_out_dir).grid(row=0, column=3)

        ctrl = ttk.Frame(wrap, padding=(0, 2, 0, 6))
        ctrl.pack(fill="x")
        row = ttk.Frame(ctrl)
        row.pack(fill="x", pady=(0, 6))

        self.btn_start = ttk.Button(row, text="▶  Start Processing", style="Start.TButton", command=self._start)
        self.btn_start.pack(side="left", padx=(0, 8))
        self.btn_cancel = ttk.Button(row, text="■  Cancel", style="Stop.TButton", command=self._cancel, state="disabled")
        self.btn_cancel.pack(side="left", padx=(0, 12))
        ttk.Label(row, textvariable=self.status, style="Main.TLabel").pack(side="left", fill="x", expand=True)

        ttk.Progressbar(ctrl, variable=self.progress, maximum=100.0, style="Neon.Horizontal.TProgressbar").pack(fill="x")

        log_box = ttk.LabelFrame(wrap, text=" Activity Log ", style="Box.TLabelframe", padding=6)
        log_box.pack(fill="both", expand=True, pady=(6, 4))
        self.log_text = ScrolledText(
            log_box, height=10, bg=BG_INPUT, fg=FG_TEXT, insertbackground=CYAN,
            font=(MONO_FONT, 9), relief="flat", borderwidth=0, wrap="word", state="disabled"
        )
        self.log_text.pack(fill="both", expand=True)
        for tag, color in [("info", FG_TEXT), ("muted", FG_MUTED), ("cyan", CYAN), ("magenta", MAGENTA), ("warn", WARN), ("err", ERR), ("ok", OK)]:
            self.log_text.tag_config(tag, foreground=color)

        foot = ttk.Frame(wrap)
        foot.pack(fill="x", pady=(2, 0))
        ttk.Label(foot, text=f"Created by {AUTHOR} | {BRAND}", style="Footer.TLabel").pack(side="right")

    def _build_video_tab(self, parent):
        parent.columnconfigure(0, weight=1)

        src = ttk.LabelFrame(parent, text=" Source Media ", style="Box.TLabelframe", padding=10)
        src.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        src.columnconfigure(1, weight=1)

        ttk.Label(src, text="Source Video:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=3)
        ttk.Entry(src, textvariable=self.vid_path, style="Neon.TEntry").grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=3)
        ttk.Button(src, text="Browse...", style="Btn.TButton", command=self._pick_video).grid(row=0, column=2, columnspan=2, sticky="ew", pady=3)

        ttk.Label(src, text="Separate Audio:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=3)
        ttk.Entry(src, textvariable=self.aud_path, style="Neon.TEntry").grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=3)
        ttk.Button(src, text="Browse...", style="Btn.TButton", command=self._pick_audio).grid(row=1, column=2, padx=(0, 4), pady=3)
        ttk.Button(src, text="Clear", style="Btn.TButton", command=lambda: self.aud_path.set("")).grid(row=1, column=3, pady=3)
        ttk.Label(src, textvariable=self.mode_hint, style="Muted.TLabel").grid(row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))

        opt = ttk.LabelFrame(parent, text=" Video Output Settings ", style="Box.TLabelframe", padding=10)
        opt.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        opt.columnconfigure(1, weight=1)
        opt.columnconfigure(3, weight=1)

        ttk.Label(opt, text="Target Resolution:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(opt, textvariable=self.vid_res, values=list(VIDEO_RES.keys()), state="readonly", style="Neon.TCombobox").grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=4)

        ttk.Label(opt, text="Aspect Ratio:").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(opt, textvariable=self.vid_aspect, values=ASPECT_VIDEO, state="readonly", style="Neon.TCombobox").grid(row=0, column=3, sticky="ew", pady=4)

        ttk.Label(opt, text="Frame Rate (FPS):").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        fps_cb = ttk.Combobox(opt, textvariable=self.vid_fps, values=FPS_LIST, state="readonly", style="Neon.TCombobox")
        fps_cb.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=4)
        fps_cb.bind("<<ComboboxSelected>>", self._on_fps_change)

        ttk.Label(opt, text="Custom FPS:").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=4)
        self.custom_fps_box = ttk.Entry(opt, textvariable=self.vid_custom_fps, style="Neon.TEntry", state="disabled")
        self.custom_fps_box.grid(row=1, column=3, sticky="ew", pady=4)

        ttk.Label(parent, text="[ AUTO-TUNED Preset & encoder ]", style="Warn.TLabel").grid(row=2, column=0, sticky="w", pady=(2, 2))

        perf = ttk.LabelFrame(parent, text=" Performance / Encoder ", style="Box.TLabelframe", padding=10)
        perf.grid(row=3, column=0, sticky="ew")
        perf.columnconfigure(1, weight=1)
        perf.columnconfigure(3, weight=1)
        perf.columnconfigure(5, weight=1)

        ttk.Label(perf, text="Encoder:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        ttk.Combobox(perf, textvariable=self.encoder, values=ENCODERS, style="Neon.TCombobox").grid(row=0, column=1, sticky="ew", padx=(0, 12))

        ttk.Label(perf, text="Speed Preset:").grid(row=0, column=2, sticky="w", padx=(0, 6))
        ttk.Combobox(perf, textvariable=self.preset, values=PRESETS, style="Neon.TCombobox").grid(row=0, column=3, sticky="ew", padx=(0, 12))

        cpus = os.cpu_count() or 2
        ttk.Label(perf, text="Threads:").grid(row=0, column=4, sticky="w", padx=(0, 6))
        ttk.Combobox(perf, textvariable=self.threads, values=["0"] + [str(i) for i in range(1, cpus + 1)], width=6, style="Neon.TCombobox").grid(row=0, column=5, sticky="ew")

        self.vid_path.trace_add("write", lambda *_: self._refresh_mode_hint())
        self.aud_path.trace_add("write", lambda *_: self._refresh_mode_hint())

    def _build_image_tab(self, parent):
        parent.columnconfigure(0, weight=1)

        src = ttk.LabelFrame(parent, text=" Source Image ", style="Box.TLabelframe", padding=10)
        src.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        src.columnconfigure(1, weight=1)
        ttk.Label(src, text="Source Image:").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(src, textvariable=self.img_path, style="Neon.TEntry").grid(row=0, column=1, sticky="ew", padx=(0, 8))
        ttk.Button(src, text="Browse...", style="Btn.TButton", command=self._pick_image).grid(row=0, column=2)

        opt = ttk.LabelFrame(parent, text=" Image / Thumbnail Settings (Lanczos) ", style="Box.TLabelframe", padding=10)
        opt.grid(row=1, column=0, sticky="ew")
        opt.columnconfigure(1, weight=1)
        opt.columnconfigure(3, weight=1)

        ttk.Label(opt, text="Resolution Preset:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        res_cb = ttk.Combobox(opt, textvariable=self.img_res, values=list(IMAGE_RES.keys()), state="readonly", style="Neon.TCombobox")
        res_cb.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=4)
        res_cb.bind("<<ComboboxSelected>>", self._on_img_res_change)

        ttk.Label(opt, text="Aspect Ratio:").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(opt, textvariable=self.img_aspect, values=ASPECT_IMAGE, state="readonly", style="Neon.TCombobox").grid(row=0, column=3, sticky="ew", pady=4)

        ttk.Label(opt, text="Sharpening:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(opt, textvariable=self.img_sharp, values=list(SHARPEN.keys()), state="readonly", style="Neon.TCombobox").grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=4)

        ttk.Label(opt, text="Output Format:").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=4)
        self.img_fmt_cb = ttk.Combobox(opt, textvariable=self.img_fmt, values=["JPG", "PNG"], state="readonly", style="Neon.TCombobox")
        self.img_fmt_cb.grid(row=1, column=3, sticky="ew", pady=4)

        self.thumb_note = ttk.Label(opt, text="", style="Muted.TLabel")
        self.thumb_note.grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))

    # --- Log & UI helpers ---
    def log(self, msg, tag="info"):
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n"

        def write():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", line, tag)
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        self.root.after(0, write)

    def _set_busy(self, busy, text=None):
        self.running = busy
        self.btn_start.configure(state="disabled" if busy else "normal")
        self.btn_cancel.configure(state="normal" if busy else "disabled")
        if text is not None:
            self.status.set(text)

    # --- Startup checks ---
    def _check_bins(self):
        missing = [n for n, p in (("ffmpeg", self.ffmpeg), ("ffprobe", self.ffprobe)) if not p]
        if missing:
            names = " & ".join(missing)
            self.log(f"ERROR: Missing {names}", "err")
            messagebox.showwarning(
                "Missing Dependencies",
                f"Missing required tool(s): {names}.\n\nPut ffmpeg/ffprobe (and .dll files for shared builds) "
                "in the same folder as upscaler.py or add them to PATH."
            )
        else:
            self.log(f"ffmpeg  : {self.ffmpeg}", "muted")
            self.log(f"ffprobe : {self.ffprobe}", "muted")

    def _detect_hw(self):
        cpus = os.cpu_count() or 2
        rec_t = self._default_threads()
        working = []
        for enc in ("h264_nvenc", "h264_qsv", "h264_amf"):
            cmd = [
                self.ffmpeg, "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.5",
                "-c:v", enc, "-pix_fmt", "yuv420p", "-frames:v", "5", "-f", "null", "-"
            ]
            try:
                r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8, creationflags=NO_WINDOW)
                if r.returncode == 0:
                    working.append(enc)
                    self.log(f"HW check OK: {enc}", "ok")
                else:
                    self.log(f"HW check failed: {enc}", "muted")
            except Exception:
                self.log(f"HW check failed: {enc}", "muted")

        picked = working[0] if working else "libx264"
        self.root.after(0, lambda: (self.encoder.set(picked), self.preset.set("veryfast"), self.threads.set(str(rec_t))))
        self.log(f"Auto-tune: {cpus} CPU threads | Encoder: {picked} | Preset: veryfast | Threads: {rec_t}", "warn")

    # --- Dialogs & events ---
    def _pick_video(self):
        p = filedialog.askopenfilename(title="Select Video", filetypes=[("Video", "*.mp4 *.mkv *.mov *.avi *.webm"), ("All", "*.*")])
        if p:
            self.vid_path.set(p)

    def _pick_audio(self):
        p = filedialog.askopenfilename(title="Select Audio", filetypes=[("Audio", "*.mp3 *.wav *.m4a *.aac *.flac *.ogg"), ("All", "*.*")])
        if p:
            self.aud_path.set(p)

    def _pick_image(self):
        p = filedialog.askopenfilename(title="Select Image", filetypes=[("Images", "*.jpg *.jpeg *.png *.webp *.bmp"), ("All", "*.*")])
        if p:
            self.img_path.set(p)

    def _pick_out_dir(self):
        d = filedialog.askdirectory(title="Select Output Folder", initialdir=self.out_dir.get().strip() or str(BASE_DIR))
        if d:
            self.out_dir.set(d)
            self.cfg["last_output_dir"] = d
            save_cfg(self.cfg)

    def _clear_out_dir(self):
        self.out_dir.set("")
        self.cfg["last_output_dir"] = ""
        save_cfg(self.cfg)

    def _on_fps_change(self, _=None):
        self.custom_fps_box.configure(state="normal" if self.vid_fps.get() == "Custom" else "disabled")

    def _on_img_res_change(self, _=None):
        if self.img_res.get() == YT_THUMB:
            self.img_aspect.set(ASPECT_IMAGE[1])
            self.img_fmt.set("JPG")
            self.img_fmt_cb.configure(state="disabled")
            self.thumb_note.configure(text="YouTube Thumbnail locks JPG and keeps file size under 1.95 MB (-q:v 2 → 31).")
        else:
            self.img_fmt_cb.configure(state="readonly")
            self.thumb_note.configure(text="Lanczos scaling. Choose JPG or PNG output.")

    def _refresh_mode_hint(self):
        if not self.vid_path.get().strip():
            self.mode_hint.set("Mode: Waiting for video selection")
        elif self.aud_path.get().strip():
            self.mode_hint.set("Mode 2 — Upscale + Loop: Short clip upscaled once, then looped to match audio.")
        else:
            self.mode_hint.set("Mode 1 — Direct Upscale: Copies original audio stream (-c:a copy).")

    # --- ffprobe ---
    def _probe(self, path):
        cmd = [
            self.ffprobe, "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,width,height",
            "-of", "json", path,
        ]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip() or f"ffprobe failed on {path}")
        return json.loads(r.stdout or "{}")

    def _resolve_out(self, src_path):
        target = self.out_dir.get().strip() or str(src_path.parent)
        ok, d, err = check_dir(target)
        if not ok:
            messagebox.showerror("Output Folder Error", f"Cannot write to:\n{target}\n\n{err}")
            self.log(f"ERROR: Output folder error ({err})", "err")
            return None
        if self.out_dir.get().strip():
            self.cfg["last_output_dir"] = self.out_dir.get().strip()
            save_cfg(self.cfg)
        return d

    # --- Start / Cancel ---
    def _start(self):
        if self.running:
            return
        if not self.ffmpeg or not self.ffprobe:
            messagebox.showerror("Missing Dependencies", "Both ffmpeg and ffprobe are required.")
            return
        self.cancelled = False
        self.progress.set(0.0)
        if self.tabs.index(self.tabs.select()) == 0:
            self._start_video()
        else:
            self._start_image()

    def _cancel(self):
        if not self.running:
            return
        self.cancelled = True
        self.log("Cancelling active process...", "warn")
        self.status.set("Cancelling...")
        with self.proc_lock:
            p = self.proc
        if p and p.poll() is None:
            def _stop_proc():
                try:
                    p.terminate()
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                except Exception as e:
                    self.log(f"Kill error: {e}", "err")

            threading.Thread(target=_stop_proc, daemon=True).start()

    # --- Video ---
    def _start_video(self):
        v = self.vid_path.get().strip()
        a = self.aud_path.get().strip()
        if not v or not Path(v).is_file():
            messagebox.showerror("Invalid Input", "Please select a valid video file.")
            return
        if a and not Path(a).is_file():
            messagebox.showerror("Invalid Input", "Separate audio file not found.")
            return

        fps = None
        if self.vid_fps.get() == "Custom":
            try:
                val = float(self.vid_custom_fps.get().strip())
                if not 1 <= val <= 240:
                    raise ValueError
                fps = f"{val:g}"
            except ValueError:
                messagebox.showerror("Invalid FPS", "Enter a number between 1 and 240.")
                return
        elif self.vid_fps.get() != "Original":
            fps = self.vid_fps.get()

        try:
            threads = int(self.threads.get().strip() or "0")
            if threads < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Threads", "Threads must be 0 (auto) or positive.")
            return

        out_dir = self._resolve_out(Path(v))
        if not out_dir:
            return

        job = {
            "video": Path(v),
            "audio": Path(a) if a else None,
            "out_dir": out_dir,
            "res": self.vid_res.get(),
            "aspect": self.vid_aspect.get(),
            "fps": fps,
            "encoder": self.encoder.get().strip() or "libx264",
            "preset": self.preset.get().strip() or "veryfast",
            "threads": threads,
        }
        self._set_busy(True, "Preparing video...")
        threading.Thread(target=self._run_video, args=(job,), daemon=True).start()

    def _enc_args(self, enc, preset, threads):
        args = ["-c:v", enc, "-pix_fmt", "yuv420p"]
        if enc == "libx264":
            args += ["-preset", preset, "-crf", "23"]
        elif enc == "h264_nvenc":
            nv = {"ultrafast": "p1", "veryfast": "p3", "medium": "p4"}.get(preset, "p3")
            args += ["-preset", nv, "-cq", "23"]
        elif enc == "h264_qsv":
            args += ["-preset", preset, "-global_quality", "23"]
        elif enc == "h264_amf":
            q = {"ultrafast": "speed", "veryfast": "balanced", "medium": "quality"}.get(preset, "balanced")
            args += ["-quality", q, "-rc", "cqp", "-qp_i", "23", "-qp_p", "23"]
        else:
            args += ["-preset", preset, "-crf", "23"]
        if threads > 0:
            args += ["-threads", str(threads)]
        return args

    def _run_ff(self, cmd, total_dur, label, base=0.0, span=100.0):
        t0 = time.monotonic()
        errs = []
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        with self.proc_lock:
            self.proc = p

        t_err = threading.Thread(target=lambda: errs.extend(line.rstrip() for line in p.stderr), daemon=True)
        t_err.start()

        for raw in p.stdout:
            if self.cancelled:
                break
            line = raw.strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k in ("out_time_us", "out_time_ms") and total_dur > 0:
                try:
                    cur = float(v) / 1_000_000.0
                except ValueError:
                    continue
                frac = max(0.0, min(1.0, cur / total_dur))
                pct = base + frac * span
                el = time.monotonic() - t0
                eta = fmt_time(el * (1.0 - frac) / frac) if frac > 0.01 and el > 0.5 else "--:--"
                self.root.after(0, lambda p_=pct, s_=f"{label} — {pct:.1f}% | ETA {eta}": (self.progress.set(p_), self.status.set(s_)))

        p.wait()
        t_err.join(timeout=2)
        with self.proc_lock:
            self.proc = None
        return p.returncode, "\n".join(errs[-20:])

    def _run_video(self, job):
        v_path, a_path, out_dir = job["video"], job["audio"], job["out_dir"]
        tw, th, tag = VIDEO_RES[job["res"]]
        out_path = safe_out_path(out_dir, v_path.stem, tag, ".mp4")
        tmp_clip = None

        try:
            info = self._probe(str(v_path))
            sw, sh, has_audio = 0, 0, False
            for st in info.get("streams", []):
                if st.get("codec_type") == "video" and sw == 0:
                    sw, sh = int(st.get("width") or 0), int(st.get("height") or 0)
                elif st.get("codec_type") == "audio":
                    has_audio = True
            v_dur = float(info.get("format", {}).get("duration") or 0.0)

            self.log(f"Source: {v_path.name} ({sw}x{sh}, {fmt_time(v_dur)}, audio={'yes' if has_audio else 'no'})", "cyan")

            if job["aspect"] == ASPECT_VIDEO[1]:
                vf = f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,crop={tw}:{th},setsar=1"
                size_note = f"{tw}x{th} (crop 16:9)"
            else:
                bw, bh = (th, tw) if (sh > sw > 0) else (tw, th)
                if sw > 0 and sh > 0:
                    f = min(bw / sw, bh / sh)
                    ow, oh = even(sw * f), even(sh * f)
                    vf = f"scale={ow}:{oh}:flags=lanczos,setsar=1"
                    size_note = f"{ow}x{oh}"
                else:
                    vf = f"scale={bw}:{bh}:force_original_aspect_ratio=decrease:flags=lanczos,pad=ceil(iw/2)*2:ceil(ih/2)*2,setsar=1"
                    size_note = f"fit {bw}x{bh}"

            enc_args = self._enc_args(job["encoder"], job["preset"], job["threads"])
            fps_args = ["-r", job["fps"]] if job["fps"] else []

            if not a_path:
                self.log(f"Mode 1 → {size_note} | {job['encoder']} ({job['preset']})", "info")
                cmd = [self.ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-nostats", "-i", str(v_path), "-map", "0:v:0"]
                cmd += (["-map", "0:a:0?", "-c:a", "copy"] if has_audio else ["-an"])
                cmd += ["-vf", vf] + fps_args + enc_args + ["-movflags", "+faststart", str(out_path)]

                rc, err = self._run_ff(cmd, v_dur, "Upscaling", 0, 100)
                if self.cancelled:
                    out_path.unlink(missing_ok=True)
                    self.log("Cancelled.", "warn")
                    self.root.after(0, lambda: self._set_busy(False, "Cancelled"))
                    return
                if rc != 0:
                    raise RuntimeError(err or f"ffmpeg exited {rc}")
            else:
                a_dur = float(self._probe(str(a_path)).get("format", {}).get("duration") or 0.0)
                self.log(f"Mode 2 → {size_note} | Audio: {a_path.name} ({fmt_time(a_dur)})", "magenta")

                fd, tmp_name = tempfile.mkstemp(prefix="bsid_", suffix=".mp4", dir=str(out_dir))
                os.close(fd)
                tmp_clip = Path(tmp_name)
                self.temps.append(tmp_clip)

                cmd1 = [
                    self.ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-nostats",
                    "-i", str(v_path), "-an", "-vf", vf
                ] + fps_args + enc_args + ["-movflags", "+faststart", str(tmp_clip)]
                rc1, err1 = self._run_ff(cmd1, v_dur, "Step 1/2: Upscaling clip", 0, 70)
                if self.cancelled:
                    self.log("Cancelled.", "warn")
                    self.root.after(0, lambda: self._set_busy(False, "Cancelled"))
                    return
                if rc1 != 0:
                    raise RuntimeError(err1 or f"Step 1 failed ({rc1})")

                base_mux = [
                    self.ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-nostats",
                    "-stream_loop", "-1", "-i", str(tmp_clip), "-i", str(a_path),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy"
                ]
                rc2, err2 = self._run_ff(base_mux + ["-c:a", "copy", "-shortest", "-movflags", "+faststart", str(out_path)], a_dur, "Step 2/2: Looping", 70, 30)
                if self.cancelled:
                    out_path.unlink(missing_ok=True)
                    self.log("Cancelled.", "warn")
                    self.root.after(0, lambda: self._set_busy(False, "Cancelled"))
                    return
                if rc2 != 0:
                    self.log("Audio copy failed for MP4, re-encoding audio to AAC 192k...", "warn")
                    rc2, err2 = self._run_ff(base_mux + ["-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_path)], a_dur, "Step 2/2: Muxing AAC", 70, 30)
                    if self.cancelled:
                        out_path.unlink(missing_ok=True)
                        self.log("Cancelled.", "warn")
                        self.root.after(0, lambda: self._set_busy(False, "Cancelled"))
                        return
                    if rc2 != 0:
                        raise RuntimeError(err2 or f"Step 2 failed ({rc2})")

            sz = fmt_size(out_path.stat().st_size)
            self.log(f"Saved: {out_path} ({sz})", "ok")
            self.root.after(0, lambda: (self.progress.set(100.0), self._set_busy(False, f"Done — {sz}")))
        except Exception as e:
            out_path.unlink(missing_ok=True)
            self.log(f"ERROR: {e}", "err")
            self.root.after(0, lambda m=str(e): (self._set_busy(False, "Error — Check log"), messagebox.showerror("Video Error", m)))
        finally:
            if tmp_clip:
                tmp_clip.unlink(missing_ok=True)
                if tmp_clip in self.temps:
                    self.temps.remove(tmp_clip)

    # --- Image ---
    def _start_image(self):
        p = self.img_path.get().strip()
        if not p or not Path(p).is_file():
            messagebox.showerror("Invalid Input", "Please select a valid image file.")
            return
        out_dir = self._resolve_out(Path(p))
        if not out_dir:
            return
        job = {
            "path": Path(p),
            "out_dir": out_dir,
            "res": self.img_res.get(),
            "aspect": self.img_aspect.get(),
            "sharp": self.img_sharp.get(),
            "fmt": self.img_fmt.get(),
        }
        self._set_busy(True, "Processing image...")
        threading.Thread(target=self._run_image, args=(job,), daemon=True).start()

    def _ff_img(self, src, dst, vf, qv):
        cmd = [self.ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vf", vf, "-frames:v", "1"]
        if qv is not None:
            cmd += ["-q:v", str(qv)]
        cmd.append(str(dst))
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        with self.proc_lock:
            self.proc = p
        _, err = p.communicate()
        with self.proc_lock:
            self.proc = None
        return p.returncode, (err or "").strip()

    def _run_image(self, job):
        src, out_dir = job["path"], job["out_dir"]
        tw, th, tag = IMAGE_RES[job["res"]]
        is_yt = job["res"] == YT_THUMB

        parts = (
            [f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos", f"crop={tw}:{th}", "setsar=1"]
            if job["aspect"] == ASPECT_IMAGE[1]
            else [f"scale={tw}:{th}:force_original_aspect_ratio=decrease:flags=lanczos", "setsar=1"]
        )
        if SHARPEN[job["sharp"]]:
            parts.append(SHARPEN[job["sharp"]])
        vf = ",".join(parts)

        ext = ".jpg" if (is_yt or job["fmt"] == "JPG") else ".png"
        out_path = safe_out_path(out_dir, src.stem, tag, ext)

        try:
            self.log(f"Image: {src.name} → {job['res']} | Sharpen: {job['sharp']}", "cyan")
            if is_yt:
                size = 0
                used_q = 2
                for qv in range(2, 32, 2):
                    if self.cancelled:
                        out_path.unlink(missing_ok=True)
                        self.log("Cancelled.", "warn")
                        self.root.after(0, lambda: self._set_busy(False, "Cancelled"))
                        return
                    rc, err = self._ff_img(src, out_path, vf, qv)
                    if rc != 0:
                        raise RuntimeError(err or f"ffmpeg exited {rc}")
                    size = out_path.stat().st_size
                    used_q = qv
                    self.root.after(0, lambda v=min(95.0, (qv / 31.0) * 80 + 15): self.progress.set(v))
                    if size <= YT_LIMIT:
                        break
                    self.log(f"-q:v {qv} = {fmt_size(size)} (> 1.95 MB), retrying...", "muted")

                if size > YT_LIMIT:
                    rc, err = self._ff_img(src, out_path, vf, 31)
                    if rc != 0:
                        raise RuntimeError(err or f"ffmpeg exited {rc}")
                    used_q = 31
                    size = out_path.stat().st_size

                self.log(f"Saved: {out_path.name} ({tw}x{th}, -q:v {used_q}, {fmt_size(size)})", "ok")
            else:
                qv = 2 if ext == ".jpg" else None
                rc, err = self._ff_img(src, out_path, vf, qv)
                if self.cancelled:
                    out_path.unlink(missing_ok=True)
                    self.log("Cancelled.", "warn")
                    self.root.after(0, lambda: self._set_busy(False, "Cancelled"))
                    return
                if rc != 0:
                    raise RuntimeError(err or f"ffmpeg exited {rc}")
                size = out_path.stat().st_size
                q_str = f", -q:v {qv}" if qv is not None else ""
                self.log(f"Saved: {out_path.name} ({tw}x{th}{q_str}, {fmt_size(size)})", "ok")

            self.root.after(0, lambda s=fmt_size(out_path.stat().st_size): (self.progress.set(100.0), self._set_busy(False, f"Done — {s}")))
        except Exception as e:
            out_path.unlink(missing_ok=True)
            self.log(f"ERROR: {e}", "err")
            self.root.after(0, lambda m=str(e): (self._set_busy(False, "Error — Check log"), messagebox.showerror("Image Error", m)))

    def _on_close(self):
        if self.running:
            if not messagebox.askyesno("Running", "Cancel active job and exit?"):
                return
            self._cancel()
        for t in list(self.temps):
            t.unlink(missing_ok=True)
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
