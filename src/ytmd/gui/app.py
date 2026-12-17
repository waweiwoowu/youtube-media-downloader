"""The Tkinter view. Widgets + UI state only; all orchestration, threading, and
core calls go through :class:`ytmd.controller.DownloadController`."""

import logging
import os
import sys
import threading
import tkinter as tk
from datetime import datetime, timezone
from tkinter import filedialog, messagebox, ttk

from ytmd.controller import DownloadController
from ytmd.core.formats import MP3_DEFAULT_KBPS
from ytmd.core.quality import QualitySelection, format_duration, human_size
from ytmd.errors import ForbiddenError, NetworkError
from ytmd.launcher import EXIT_UPDATE_REQUESTED
from ytmd.postprocess.ffmpeg import configure_ffmpeg
from ytmd.resilience import engine_state
from ytmd.resilience.engine import current_version, update_engine

# The window icon, at the root of the checkout: src/ytmd/gui/app.py -> the root. Not the
# working folder, which is System32 when a .bat file runs as administrator.
_ICON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    "youtube_style_icon.ico",
)


class YouTubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Media Downloader")

        # Set window and taskbar icon
        try:
            self.root.iconbitmap(_ICON_PATH)
        except Exception:
            pass  # Ignore if icon file not found

        # One controller for the session; each fetch swaps in a fresh downloader.
        self.controller = DownloadController(progress_hook=self.download_progress_hook)
        self.downloaded_mp3 = None
        self.output_dir = os.path.abspath("downloads")  # same default as the CLI's ./downloads
        self.last_url = ""  # Track last processed URL
        self.exit_code = 0  # main() returns this; EXIT_UPDATE_REQUESTED asks for an update+relaunch
        self._download_active = False  # guards engine updates while a download runs
        # Quality: the fetched video's options (None until a fetch succeeds), plus the user's
        # last picks, which carry over to the next video like the format toggles do.
        self._quality = None
        self._video_pref = None  # resolution cap; None = best available
        self._audio_kbps = MP3_DEFAULT_KBPS
        self.var_h264 = tk.BooleanVar(value=False)  # the compatible MP4 (H.264); off by default
        os.makedirs(self.output_dir, exist_ok=True)

        # --- Menu bar: the #1 fix for YouTube 403s is updating yt-dlp ---
        menubar = tk.Menu(root)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Update download engine", command=self._request_engine_update)
        # Update channel (stable / nightly) — persisted to the out-of-repo engine state.
        self._channel_var = tk.StringVar(value=engine_state.load_state().channel)
        channel_menu = tk.Menu(help_menu, tearoff=0)
        channel_menu.add_radiobutton(
            label="Stable (default)", value="stable",
            variable=self._channel_var, command=self._set_channel,
        )
        channel_menu.add_radiobutton(
            label="Nightly (latest fixes)", value="nightly",
            variable=self._channel_var, command=self._set_channel,
        )
        help_menu.add_cascade(label="Update channel", menu=channel_menu)
        menubar.add_cascade(label="Help", menu=help_menu)
        root.config(menu=menubar)

        # --- YouTube URL Entry ---
        tk.Label(root, text="YouTube URL:").grid(row=0, column=0, sticky="e")
        self.url_entry = tk.Entry(root, width=60)
        self.url_entry.grid(row=0, column=1, padx=5, pady=5)
        self.url_entry.bind('<KeyRelease>', self._on_url_change)

        # --- Filename Entry ---
        tk.Label(root, text="Filename:").grid(row=1, column=0, sticky="e")
        self.filename_entry = tk.Entry(root, width=60, state="disabled")
        self.filename_entry.grid(row=1, column=1, padx=5, pady=5)

        # --- Format Toggles ---
        tk.Label(root, text="Format(s):").grid(row=2, column=0, sticky="e")
        self.var_wav = tk.BooleanVar()
        self.var_mp3 = tk.BooleanVar(value=True)  # MP3 is ticked by default
        self.var_mp4 = tk.BooleanVar()
        # Tags and cover art for MP3/MP4: on by default; like the other picks, the choice
        # carries over to the next video.
        self.var_tags = tk.BooleanVar(value=True)
        format_frame = tk.Frame(root)
        format_frame.grid(row=2, column=1, sticky="w", padx=5, pady=5)
        toggles = tk.Frame(format_frame)
        toggles.pack(anchor="w")
        self.wav_cb = tk.Checkbutton(toggles, text="WAV", variable=self.var_wav, state="disabled", command=self._on_format_toggled)
        self.mp3_cb = tk.Checkbutton(toggles, text="MP3", variable=self.var_mp3, state="disabled", command=self._on_format_toggled)
        self.mp4_cb = tk.Checkbutton(toggles, text="MP4", variable=self.var_mp4, state="disabled", command=self._on_format_toggled)
        self.wav_cb.pack(side="left")
        self.mp3_cb.pack(side="left")
        self.mp4_cb.pack(side="left")
        tags_row = tk.Frame(format_frame)  # a second line, so the window keeps its width
        tags_row.pack(anchor="w")
        self.tags_cb = tk.Checkbutton(tags_row, text="Add tags and cover art", variable=self.var_tags, state="disabled")
        self.tags_cb.pack(side="left")
        tk.Label(tags_row, text="(MP3, MP4: title, artist, thumbnail)", fg="gray", font=('Arial', 8)).pack(side="left", padx=5)

        # --- Quality pickers (rows 3-5) ---
        # Filled from the fetched video's streams — the same fetch that sets the filename, so
        # no extra network call — each choice labelled with its estimated file size.
        tk.Label(root, text="Video quality:").grid(row=3, column=0, sticky="e")
        video_frame = tk.Frame(root)
        video_frame.grid(row=3, column=1, sticky="w", padx=5, pady=2)
        picker_row = tk.Frame(video_frame)
        picker_row.pack(anchor="w")
        self.video_quality_cb = ttk.Combobox(picker_row, state="disabled", width=32)
        self.video_quality_cb.pack(side="left")
        self.video_quality_cb.bind("<<ComboboxSelected>>", self._on_video_quality_selected)
        tk.Label(picker_row, text="(MP4)", fg="gray", font=('Arial', 8)).pack(side="left", padx=5)
        # AV1, often the best stream, doesn't play on older phones, TVs and editors; H.264 does.
        # On a second line, so the window keeps its width.
        self.h264_cb = tk.Checkbutton(video_frame, text="Compatible (H.264, up to 1080p)", variable=self.var_h264, state="disabled", command=self._on_h264_toggled)
        self.h264_cb.pack(anchor="w")

        tk.Label(root, text="Audio quality:").grid(row=4, column=0, sticky="e")
        audio_frame = tk.Frame(root)
        audio_frame.grid(row=4, column=1, sticky="w", padx=5, pady=2)
        self.audio_quality_cb = ttk.Combobox(audio_frame, state="disabled", width=32)
        self.audio_quality_cb.pack(side="left")
        self.audio_quality_cb.bind("<<ComboboxSelected>>", self._on_audio_quality_selected)
        tk.Label(audio_frame, text="(MP3; WAV is always lossless)", fg="gray", font=('Arial', 8)).pack(side="left", padx=5)

        # Two lines, always reserved, and wrapped at the URL box's width (set below, once laid out),
        # so what is ticked never changes the window's size.
        self.quality_summary = tk.Label(root, text="", fg="gray", font=('Arial', 8), height=2, justify="left", anchor="w")
        self.quality_summary.grid(row=5, column=1, sticky="w", padx=5)

        # --- Output Folder Chooser ---
        tk.Label(root, text="Output Folder:").grid(row=6, column=0, sticky="e")
        self.output_entry = tk.Entry(root, width=45)
        self.output_entry.insert(0, self.output_dir)
        self.output_entry.grid(row=6, column=1, sticky="w", padx=(5, 0), pady=5)
        self.browse_btn = tk.Button(root, text="Browse", command=self.choose_output_folder)
        self.browse_btn.grid(row=6, column=1, sticky="e", padx=5)

        # --- Proxy Settings ---
        tk.Label(root, text="Proxy (optional):").grid(row=7, column=0, sticky="e")
        self.proxy_entry = tk.Entry(root, width=60)
        self.proxy_entry.grid(row=7, column=1, padx=5, pady=5)
        tk.Label(root, text="(e.g., http://proxy.example.com:8080 or socks5://127.0.0.1:1080)", font=('Arial', 8)).grid(row=8, column=1, sticky="w", padx=5)

        # --- Download Button ---
        self.convert_btn = tk.Button(root, text="Download", state="disabled", command=self.convert)
        self.convert_btn.grid(row=9, column=0, columnspan=2, pady=10)
        self.convert_btn.config(font=('Arial', 11, 'bold'), width=20)

        # --- Progress Bar ---
        self.progress = ttk.Progressbar(root, orient="horizontal", length=400, mode="determinate", style="Horizontal.TProgressbar")
        self.progress.grid(row=10, column=0, columnspan=3, pady=(5, 10), sticky="ew")
        self.progress_label = tk.Label(root, text="")
        self.progress_label.grid(row=11, column=0, columnspan=3, pady=(0, 5))

        # --- Proactive engine-update nudge (row 12) ---
        # Filled off the UI thread by a throttled startup check; hidden until an update
        # is recommended. Clicking it runs the same update as Help -> Update engine, which
        # shows the "needs a newer Python" notice instead when that is what the check found.
        self.engine_nudge = tk.Label(
            root, text="", fg="#8a6d3b", cursor="hand2", font=('Arial', 9), wraplength=560
        )
        self.engine_nudge.grid(row=12, column=0, columnspan=3, pady=(0, 6))
        self.engine_nudge.grid_remove()  # shown only when an update is recommended
        self.engine_nudge.bind("<Button-1>", lambda _e: self._request_engine_update())

        # Configure progress bar style
        style = ttk.Style()
        style.configure("Horizontal.TProgressbar", troughcolor='#E0E0E0', background='#4CAF50', thickness=20)

        self.set_ui_state(False)
        self._url_change_timer = None
        root.update_idletasks()
        self.quality_summary.config(wraplength=self.url_entry.winfo_reqwidth())

        # Proactive, non-blocking: nudge if the engine looks stale. Never blocks launch.
        self._check_engine_on_startup()
        # If we were relaunched by the supervisor after an update, report the outcome once.
        self.root.after(300, self._show_last_update_result)

    # --- fetch info ------------------------------------------------------

    def _on_url_change(self, event=None):
        """Handle URL changes with debouncing."""
        if self._url_change_timer:
            self.root.after_cancel(self._url_change_timer)
        self._url_change_timer = self.root.after(1000, self._fetch_video_info)  # 1s after typing stops

    def _fetch_video_info(self):
        """Fetch video information when the URL changes (off the UI thread)."""
        url = self.url_entry.get().strip()
        if not url:
            self.set_ui_state(False)
            return
        if url == self.last_url:  # Skip if URL hasn't changed
            return

        proxy = self.proxy_entry.get().strip() or None
        self.progress["value"] = 0
        self.progress.config(mode="determinate")
        self.progress_label.config(text="Fetching video information...")
        self._show_quality_options(None)  # the previous video's qualities no longer apply
        self.set_ui_state(False)
        self.controller.fetch_info_async(
            url,
            proxy,
            on_success=lambda title: self.root.after(0, self._on_fetch_success, url, title),
            on_error=lambda error: self.root.after(0, self._on_fetch_error, error),
        )

    def _on_fetch_success(self, url, title):
        self.last_url = url  # only mark seen after a successful fetch
        self.filename_entry.config(state="normal")
        self.filename_entry.delete(0, tk.END)
        self.filename_entry.insert(0, title)
        self._show_quality_options(self.controller.quality_options)
        self.set_ui_state(True)
        self.progress.config(value=100)
        self.progress_label.config(
            text="Ready to download. Select format(s) and quality, then click Download."
        )

    def _on_fetch_error(self, error):
        self._show_quality_options(None)
        self.set_ui_state(False)
        self.progress_label.config(text="")
        self.progress['value'] = 0
        if isinstance(error, ForbiddenError):
            self._offer_engine_update(error)
            return
        title = "Network Error" if isinstance(error, NetworkError) else "Error"
        messagebox.showerror(title, str(error))

    def set_ui_state(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self.filename_entry.config(state=state)
        self.output_entry.config(state=state)
        self.proxy_entry.config(state=state)
        self.browse_btn.config(state=state)
        self.wav_cb.config(state=state)
        self.mp3_cb.config(state=state)
        self.mp4_cb.config(state=state)
        self.tags_cb.config(state=state)
        self._sync_quality_widgets(enabled)
        filename_not_empty = self.filename_entry.get().strip() != ""
        self.convert_btn.config(state=state if enabled and filename_not_empty else "disabled")

    def choose_output_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_dir = os.path.abspath(folder)
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, self.output_dir)

    # --- quality ---------------------------------------------------------

    def _show_quality_options(self, options):
        """Fill the quality pickers from a fetch's ``QualityOptions`` (``None`` clears them),
        re-selecting the user's last choice where this video offers it."""
        self._quality = options
        h264 = self.var_h264.get()
        video = options.videos(h264) if options else []
        audio = options.audio if options else []
        self.video_quality_cb["values"] = [
            f"{v.label}{' (best)' if i == 0 else ''}  ·  ~{human_size(v.size)}"
            for i, v in enumerate(video)
        ]
        self.audio_quality_cb["values"] = [f"{a.label}  ·  ~{human_size(a.size)}" for a in audio]
        if video:
            self.video_quality_cb.current(video.index(options.video_for(self._video_pref, h264)))
        else:
            self.video_quality_cb.set("")
        bitrates = [a.kbps for a in audio]
        if self._audio_kbps in bitrates:
            self.audio_quality_cb.current(bitrates.index(self._audio_kbps))
        else:
            self.audio_quality_cb.set("")
        self._refresh_quality_summary()

    def _selected_formats(self):
        pairs = (("wav", self.var_wav), ("mp3", self.var_mp3), ("mp4", self.var_mp4))
        return [fmt for fmt, var in pairs if var.get()]

    def _selected_quality(self):
        """The pickers' current values as a QualitySelection (the top video entry = no cap)."""
        h264 = self.var_h264.get()
        if self._quality is None:
            return QualitySelection(audio_kbps=self._audio_kbps, tags=self.var_tags.get(), h264=h264)
        v = self.video_quality_cb.current()
        a = self.audio_quality_cb.current()
        return QualitySelection(
            max_height=self._quality.videos(h264)[v].height if v > 0 else None,
            audio_kbps=self._quality.audio[a].kbps if a >= 0 else None,
            tags=self.var_tags.get(),
            h264=h264,
        )

    def _sync_quality_widgets(self, enabled):
        """A picker is usable only when its format is ticked and the video offers choices."""
        options = self._quality
        video_on = enabled and options is not None and bool(options.video) and self.var_mp4.get()
        audio_on = enabled and options is not None and bool(options.audio) and self.var_mp3.get()
        self.video_quality_cb.config(state="readonly" if video_on else "disabled")
        self.h264_cb.config(state="normal" if video_on else "disabled")
        self.audio_quality_cb.config(state="readonly" if audio_on else "disabled")

    def _refresh_quality_summary(self):
        """Show each format's estimated size on its toggle, plus the estimated total."""
        options = self._quality
        selection = self._selected_quality()
        for fmt, cb in (("wav", self.wav_cb), ("mp3", self.mp3_cb), ("mp4", self.mp4_cb)):
            size = options.size_of(fmt, selection) if options else None
            cb.config(text=f"{fmt.upper()} (~{human_size(size)})" if size else fmt.upper())
        if options is None:
            self.quality_summary.config(text="")
            return
        about = []  # line 1: the video itself
        if options.duration:
            about.append(f"Length {format_duration(options.duration)}")
        if options.source_audio:
            about.append(f"Source audio: {options.source_audio}")
        result = []  # line 2: what the ticked formats make
        video = options.video_for(selection.max_height, selection.h264)
        if self.var_mp4.get() and video and video.codec:
            result.append(f"MP4 video: {video.codec}")
        total = options.total(self._selected_formats(), selection)
        if total is not None:
            result.append(f"Estimated total: ~{human_size(total)}")
        self.quality_summary.config(text="\n".join("   ·   ".join(line) for line in (about, result)))

    def _on_format_toggled(self):
        self._sync_quality_widgets(True)  # a toggle is clickable only while the UI is enabled
        self._refresh_quality_summary()

    def _on_video_quality_selected(self, _event=None):
        v = self.video_quality_cb.current()
        videos = self._quality.videos(self.var_h264.get()) if self._quality else []
        self._video_pref = videos[v].height if v > 0 else None
        self._refresh_quality_summary()

    def _on_h264_toggled(self):
        """The compatible choice changes which resolutions there are: refill the video picker,
        keeping the user's resolution where the new list offers it."""
        self._show_quality_options(self._quality)

    def _on_audio_quality_selected(self, _event=None):
        a = self.audio_quality_cb.current()
        if self._quality and a >= 0:
            self._audio_kbps = self._quality.audio[a].kbps
        self._refresh_quality_summary()

    # --- download --------------------------------------------------------

    def convert(self):
        self.output_dir = self.output_entry.get().strip() or self.output_dir
        filename = self.filename_entry.get().strip()
        if not filename:
            messagebox.showerror("Error", "Filename is missing.")
            return

        selected_formats = self._selected_formats()
        if not selected_formats:
            messagebox.showwarning("No Format Selected", "Please select at least one format to download.")
            return
        existing = self.controller.existing_outputs(self.output_dir, filename, selected_formats)
        if existing and not self._confirm_replace(existing):
            return

        self.set_ui_state(False)
        self._download_active = True
        self.progress.config(mode="indeterminate")
        self.progress.start()
        self.progress_label.config(text="Downloading...")
        self.controller.download_async(
            self.output_dir,
            filename,
            selected_formats,
            on_success=lambda results, mp3: self.root.after(0, self._on_download_success, results, mp3),
            on_error=lambda error: self.root.after(0, self._on_download_error, error),
            quality=self._selected_quality(),
        )

    def _confirm_replace(self, paths):
        """Ask before a download replaces files of the same name; the default answer is No."""
        names = "\n".join(f"  {os.path.basename(path)}" for path in paths)
        one = len(paths) == 1
        return messagebox.askyesno(
            "Replace existing file?" if one else "Replace existing files?",
            f"{'This file already exists' if one else 'These files already exist'} in "
            f"{os.path.dirname(paths[0])}:\n\n{names}\n\n"
            f"Replace {'it' if one else 'them'} with this download? The current "
            f"{'file' if one else 'files'} can't be recovered.\n\n"
            "To keep both, choose No and change the filename.",
            icon="warning",
            default="no",
        )

    def _on_download_success(self, results, mp3_path):
        if mp3_path:
            self.downloaded_mp3 = mp3_path
        messagebox.showinfo("Download Complete", "\n".join(results))
        self._finalize_progress()
        self._reset_ui_after_conversion()

    def _on_download_error(self, error):
        self._finalize_progress()
        self.progress_label.config(text="Download failed.")
        # The fetched video is still valid: re-enable the form so Download can simply be
        # clicked again (e.g. once the network is back). Re-entering the same URL would
        # not help — _fetch_video_info skips a URL it has already fetched.
        self.set_ui_state(True)
        if isinstance(error, ForbiddenError):
            self._offer_engine_update(error)
            return
        title = "Network Error" if isinstance(error, NetworkError) else "Download Error"
        messagebox.showerror(title, str(error))

    def _finalize_progress(self):
        self._download_active = False
        self.progress.stop()
        self.progress['value'] = 0
        self.progress_label.config(text="Done.")
        self.progress.state(['disabled'])
        self.progress.config(mode="determinate")

    def _reset_ui_after_conversion(self):
        """Reset UI components to their initial state after a successful download.

        The format toggles and quality picks are intentionally left as-is so the user's
        last selection carries over to the next download (only re-enabled, not reset).
        """
        self.filename_entry.delete(0, tk.END)
        self.filename_entry.config(state="disabled")
        self.proxy_entry.delete(0, tk.END)
        self.wav_cb.config(state="disabled")
        self.mp3_cb.config(state="disabled")
        self.mp4_cb.config(state="disabled")
        self.tags_cb.config(state="disabled")
        self._show_quality_options(None)
        self._sync_quality_widgets(False)
        self.convert_btn.config(state="disabled")
        self.url_entry.delete(0, tk.END)
        self.last_url = ""  # Reset last URL
        self.progress_label.config(text="")
        self.progress['value'] = 0

    def download_progress_hook(self, d):
        """yt-dlp progress hook — called from the download thread; marshals to UI."""
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            downloaded = d.get('downloaded_bytes', 0)
            speed = d.get('speed', 0)
            if total:
                percent = downloaded / total * 100
                speed_str = f"{speed/1024/1024:.1f} MB/s" if speed else ""
                self.root.after(0, self.progress.config, {'value': percent})
                self.root.after(0, self.progress_label.config, {'text': f"Downloading: {percent:.1f}% {speed_str}"})
        elif d['status'] == 'finished':
            self.root.after(0, self.progress.config, {'value': 100})
            self.root.after(0, self.progress_label.config, {'text': 'Processing...'})

    # --- engine update ---------------------------------------------------

    def _check_engine_on_startup(self):
        """Off-thread, throttled check that surfaces a nudge if an update is
        recommended. Fail-silent and non-blocking — it must never delay or break the
        launch (the controller swallows any error)."""
        proxy = self.proxy_entry.get().strip() or None
        self.controller.check_engine_async(
            on_result=lambda status: self.root.after(0, self._on_engine_status, status),
            proxy=proxy,
        )

    def _on_engine_status(self, status):
        """Show the nudge iff an update is recommended, or the "needs a newer Python"
        notice once per engine release (runs on the Tk thread)."""
        if getattr(status, "python_notice", False):
            self.engine_nudge.config(text=f"⚠ {status.reason}")
            self.engine_nudge.grid()
            return
        if not getattr(status, "recommended", False):
            return
        self.engine_nudge.config(text=f"⚠ {status.reason}  (click to update)")
        self.engine_nudge.grid()

    def _set_channel(self):
        """Persist the chosen update channel to the out-of-repo engine state."""
        state = engine_state.load_state()
        state.channel = self._channel_var.get()
        engine_state.save_state(state)

    def _request_engine_update(self):
        """Request an engine update. Under the supervisor (``start.bat`` -> launcher),
        exit with ``EXIT_UPDATE_REQUESTED`` so it updates with the GUI closed and
        relaunches; run directly (``python -m ytmd.gui``), fall back to an in-process
        update + restart hint. Refused while a download is in flight, and replaced by
        the "needs a newer Python" notice when the last check found newer engines this
        Python can't install."""
        if self._download_active:
            messagebox.showinfo(
                "Update download engine",
                "Please finish or cancel the current download first, then try again.",
            )
            return
        python_notice = self.controller.python_update_notice()
        if python_notice:  # pip would find nothing this Python can install
            messagebox.showinfo("Update download engine", python_notice)
            return
        if os.environ.get("YTMD_LAUNCHER") == "1":
            # Without this, the window would just vanish for up to a minute (no console says
            # "Updating..." any more), and a second start could race pip.
            messagebox.showinfo(
                "Update download engine",
                "The app will close, update its download engine and reopen by itself, "
                "usually within a minute.",
            )
            self.exit_code = EXIT_UPDATE_REQUESTED
            self.root.destroy()  # ends mainloop; main() returns the code -> launcher updates
            return
        self._update_engine()  # not supervised: in-process update + "restart to apply"

    def _show_last_update_result(self):
        """After a supervisor relaunch, report the update outcome once, then clear it."""
        state = engine_state.load_state()
        result = state.last_update_result
        if not result:
            return
        state.last_update_result = None  # show only once
        engine_state.save_state(state)
        if result.get("ok"):  # may be a no-op ("already up to date"), so a neutral title
            messagebox.showinfo("Update download engine", result.get("message", "Updated."))
        else:
            messagebox.showerror("Engine update failed", result.get("message", "Update failed."))

    def _offer_engine_update(self, error):
        """A 403 slipped past the whole resilience ladder — almost always a stale
        yt-dlp. Offer to update it (the #1 fix) straight from the error, instead of
        making the user find Help -> Update download engine themselves."""
        if messagebox.askyesno(
            "Download blocked (HTTP 403)",
            f"{error}\n\nUpdate the download engine (yt-dlp) now?",
            icon="warning",
        ):
            self._request_engine_update()

    def _update_engine(self):
        """Update yt-dlp (the most effective fix when YouTube starts 403ing)."""
        self.progress_label.config(text="Updating download engine (yt-dlp)...")
        threading.Thread(target=self._update_engine_thread, daemon=True).start()

    def _update_engine_thread(self):
        state = engine_state.load_state()
        ok, message = update_engine(channel=state.channel)
        if ok:  # even "already up to date" means the newest engine: quiet the startup nudge
            state.last_update_utc = datetime.now(timezone.utc).isoformat()
            engine_state.save_state(state)

        def report():
            self.progress_label.config(text="")
            if ok:
                self.engine_nudge.grid_remove()
                # pip updated the files on disk, but this process already imported
                # the old yt-dlp — a restart is required for the update to take effect.
                messagebox.showinfo(
                    "Update download engine",
                    f"{message}\n\nRestart the app for the update to take effect, "
                    "then try again.",
                )
            else:
                messagebox.showerror("Update download engine", message)

        self.root.after(0, report)


def main():
    """Run the GUI (the launcher runs this as a child via ``python -m ytmd.gui``).

    Returns a process exit code: ``0`` normally, or ``EXIT_UPDATE_REQUESTED`` (42) to
    ask the supervising launcher to update the engine and relaunch.
    """
    logging.basicConfig(
        level=os.environ.get("YTMD_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    logging.getLogger(__name__).info(
        "ytmd GUI starting: interpreter=%s, yt-dlp=%s", sys.executable, current_version()
    )
    configure_ffmpeg()
    root = tk.Tk()
    app = YouTubeDownloaderApp(root)
    root.mainloop()
    return app.exit_code


if __name__ == "__main__":
    sys.exit(main())
