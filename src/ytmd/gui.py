import os
import sys
import logging

from ytmd.postprocess.ffmpeg import locate_ffmpeg

# Ensure ffmpeg is found by pydub and yt-dlp (both shell out to it). Resolve the
# binary once and prepend its directory to PATH *before* importing pydub.
ffmpeg_path = locate_ffmpeg()
_ffmpeg_dir = os.path.dirname(ffmpeg_path)
if _ffmpeg_dir:
    os.environ["PATH"] = _ffmpeg_dir + os.pathsep + os.environ["PATH"]

from pydub import AudioSegment
AudioSegment.converter = ffmpeg_path

import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from ytmd.downloader import YouTubeMediaDownloader

class YouTubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Media Downloader")

        # Set window and taskbar icon
        try:
            # Handle PyInstaller bundle path
            if getattr(sys, 'frozen', False):
                icon_path = os.path.join(sys._MEIPASS, 'youtube_style_icon.ico')
            else:
                icon_path = "youtube_style_icon.ico"
            self.root.iconbitmap(icon_path)
        except Exception:
            pass  # Ignore if icon file not found

        self.downloader = None
        self.downloaded_mp3 = None
        self.output_dir = os.path.abspath(".")
        self.last_url = ""  # Track last processed URL
        self.proxy = None  # Proxy setting
        os.makedirs(self.output_dir, exist_ok=True)

        # --- Menu bar: the #1 fix for YouTube 403s is updating yt-dlp ---
        menubar = tk.Menu(root)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Update download engine", command=self._update_engine)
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
        self.var_wav = tk.BooleanVar(value=True)
        self.var_mp3 = tk.BooleanVar()
        self.var_mp4 = tk.BooleanVar()
        format_frame = tk.Frame(root)
        format_frame.grid(row=2, column=1, sticky="w", padx=5, pady=5)
        self.wav_cb = tk.Checkbutton(format_frame, text="WAV", variable=self.var_wav, state="disabled")
        self.mp3_cb = tk.Checkbutton(format_frame, text="MP3", variable=self.var_mp3, state="disabled")
        self.mp4_cb = tk.Checkbutton(format_frame, text="MP4", variable=self.var_mp4, state="disabled")
        self.wav_cb.pack(side="left")
        self.mp3_cb.pack(side="left")
        self.mp4_cb.pack(side="left")

        # --- Output Folder Chooser ---
        tk.Label(root, text="Output Folder:").grid(row=3, column=0, sticky="e")
        self.output_entry = tk.Entry(root, width=45)
        self.output_entry.insert(0, self.output_dir)
        self.output_entry.grid(row=3, column=1, sticky="w", padx=(5, 0), pady=5)
        self.browse_btn = tk.Button(root, text="Browse", command=self.choose_output_folder)
        self.browse_btn.grid(row=3, column=1, sticky="e", padx=5)

        # --- Proxy Settings ---
        tk.Label(root, text="Proxy (optional):").grid(row=4, column=0, sticky="e")
        self.proxy_entry = tk.Entry(root, width=60)
        self.proxy_entry.grid(row=4, column=1, padx=5, pady=5)
        tk.Label(root, text="(e.g., http://proxy.example.com:8080 or socks5://127.0.0.1:1080)", font=('Arial', 8)).grid(row=5, column=1, sticky="w", padx=5)

        # --- Download Button ---
        self.convert_btn = tk.Button(root, text="Download", state="disabled", command=self.convert)
        self.convert_btn.grid(row=6, column=0, columnspan=2, pady=10)
        self.convert_btn.config(font=('Arial', 11, 'bold'), width=20)

        # --- Progress Bar ---
        self.progress = ttk.Progressbar(root, orient="horizontal", length=400, mode="determinate", style="Horizontal.TProgressbar")
        self.progress.grid(row=7, column=0, columnspan=3, pady=(5, 10), sticky="ew")
        self.progress_label = tk.Label(root, text="")
        self.progress_label.grid(row=8, column=0, columnspan=3, pady=(0, 5))

        # Configure progress bar style
        style = ttk.Style()
        style.configure("Horizontal.TProgressbar", troughcolor='#E0E0E0', background='#4CAF50', thickness=20)

        self.set_ui_state(False)
        self._url_change_timer = None

    def _on_url_change(self, event=None):
        """Handle URL changes with debouncing."""
        if self._url_change_timer:
            self.root.after_cancel(self._url_change_timer)
        self._url_change_timer = self.root.after(1000, self._fetch_video_info)  # Wait 1 second after typing stops

    def _fetch_video_info(self):
        """Fetch video information when URL changes."""
        url = self.url_entry.get().strip()
        if not url:
            self.set_ui_state(False)
            return

        # Skip if URL hasn't changed
        if url == self.last_url:
            return

        self.progress["value"] = 0
        self.progress.config(mode="determinate")
        self.progress_label.config(text="Fetching video information...")
        self.set_ui_state(False)
        threading.Thread(target=self._fetch_info_thread, args=(url,), daemon=True).start()

    def _fetch_info_thread(self, url):
        """Thread to fetch video information."""
        try:
            proxy = self.proxy_entry.get().strip() or None
            self.downloader = YouTubeMediaDownloader(
                url,
                cookies_from_browser=None,  # Don't use cookies by default to avoid Chrome database issues
                progress_hook=self.download_progress_hook,
                proxy=proxy
            )
            # Extraction is lazy now; fetch explicitly so a failure surfaces here
            # (and leaves last_url unchanged so the same URL can be retried).
            self.downloader.probe()
            self.last_url = url  # Update last processed URL
            title = self.downloader.safe_title
            self.filename_entry.config(state="normal")
            self.filename_entry.delete(0, tk.END)
            self.filename_entry.insert(0, title)
            self.filename_entry.config(state="normal")
            self.set_ui_state(True)
            self.root.after(0, self.progress.config, {'value': 100})
            self.root.after(0, self.progress_label.config, {'text': 'Ready to download. Select format(s) and click Download.'})
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.set_ui_state(False)
            self.progress_label.config(text="")
            self.progress['value'] = 0

    def set_ui_state(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self.filename_entry.config(state=state)
        self.output_entry.config(state=state)
        self.proxy_entry.config(state=state)
        self.browse_btn.config(state=state)
        self.wav_cb.config(state=state)
        self.mp3_cb.config(state=state)
        self.mp4_cb.config(state=state)
        filename_not_empty = self.filename_entry.get().strip() != ""
        self.convert_btn.config(state=state if enabled and filename_not_empty else "disabled")

    def choose_output_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_dir = os.path.abspath(folder)
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, self.output_dir)

    def convert(self):
        self.output_dir = self.output_entry.get().strip() or self.output_dir
        filename = self.filename_entry.get().strip()
        if not filename:
            messagebox.showerror("Error", "Filename is missing.")
            return

        selected_formats = []
        if self.var_wav.get():
            selected_formats.append("wav")
        if self.var_mp3.get():
            selected_formats.append("mp3")
        if self.var_mp4.get():
            selected_formats.append("mp4")

        if not selected_formats:
            messagebox.showwarning("No Format Selected", "Please select at least one format to download.")
            return

        self.set_ui_state(False)
        self.progress.config(mode="indeterminate")
        self.progress.start()
        self.progress_label.config(text="Downloading...")
        threading.Thread(target=self._convert_thread, args=(filename, selected_formats), daemon=True).start()

    def _convert_thread(self, filename, formats):
        try:
            results = []
            mp3_selected = "mp3" in formats
            wav_selected = "wav" in formats
            mp4_selected = "mp4" in formats

            mp3_path = None
            wav_path = None

            if mp3_selected and wav_selected:
                mp3_path = self.downloader.download_audio_mp3(self.output_dir, filename)
                wav_path = self.downloader.convert_mp3_to_wav(mp3_path)
                results.append(f"MP3 saved at: {mp3_path}")
                results.append(f"WAV saved at: {wav_path}")
            elif mp3_selected:
                mp3_path = self.downloader.download_audio_mp3(self.output_dir, filename)
                results.append(f"MP3 saved at: {mp3_path}")
            elif wav_selected:
                wav_path = self.downloader.download_audio_wav(self.output_dir, filename)
                results.append(f"WAV saved at: {wav_path}")

            if mp4_selected:
                mp4_path = self.downloader.download_video_mp4(self.output_dir, filename)
                results.append(f"MP4 saved at: {mp4_path}")

            if mp3_path:
                self.downloaded_mp3 = mp3_path

            messagebox.showinfo("Download Complete", "\n".join(results))

            # Reset UI state after successful conversion
            self.root.after(0, self._reset_ui_after_conversion)
        except Exception as e:
            messagebox.showerror("Download Error", str(e))
        finally:
            self.progress.stop()
            self.progress['value'] = 0
            self.progress_label.config(text="Done.")
            self.progress.state(['disabled'])
            self.progress.config(mode="determinate")

    def _reset_ui_after_conversion(self):
        """Reset UI components to their initial state after successful conversion."""
        self.filename_entry.delete(0, tk.END)
        self.filename_entry.config(state="disabled")
        self.proxy_entry.delete(0, tk.END)
        self.var_wav.set(True)
        self.var_mp3.set(False)
        self.var_mp4.set(False)
        self.wav_cb.config(state="disabled")
        self.mp3_cb.config(state="disabled")
        self.mp4_cb.config(state="disabled")
        self.convert_btn.config(state="disabled")
        self.url_entry.delete(0, tk.END)
        self.last_url = ""  # Reset last URL
        self.progress_label.config(text="")
        self.progress['value'] = 0

    def download_progress_hook(self, d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            downloaded = d.get('downloaded_bytes', 0)
            speed = d.get('speed', 0)
            if total:
                percent = downloaded / total * 100
                speed_str = f"{speed/1024/1024:.1f} MB/s" if speed else ""
                self.root.after(0, self.progress.config, {
                    'value': percent
                })
                self.root.after(0, self.progress_label.config, {
                    'text': f"Downloading: {percent:.1f}% {speed_str}"
                })
        elif d['status'] == 'finished':
            self.root.after(0, self.progress.config, {'value': 100})
            self.root.after(0, self.progress_label.config, {'text': 'Processing...'})

    def _update_engine(self):
        """Update yt-dlp (the most effective fix when YouTube starts 403ing)."""
        self.progress_label.config(text="Updating download engine (yt-dlp)...")
        threading.Thread(target=self._update_engine_thread, daemon=True).start()

    def _update_engine_thread(self):
        from ytmd.resilience.engine import update_engine

        ok, message = update_engine()

        def report():
            self.progress_label.config(text="")
            if ok:
                messagebox.showinfo("Update download engine", message)
            else:
                messagebox.showerror("Update download engine", message)

        self.root.after(0, report)


def main():
    """Entry point for the ``ytmd-gui`` console script and ``python -m ytmd.gui``."""
    # Configure logging at the application entry point — the library no longer
    # calls basicConfig(). Set YTMD_LOG_LEVEL=DEBUG for verbose 403 diagnostics
    # (format listings, per-strategy retry attempts).
    logging.basicConfig(
        level=os.environ.get("YTMD_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    root = tk.Tk()
    # The app instance stays alive via Tk's callback registry (bound methods are
    # registered as widget commands), so no local reference is needed.
    YouTubeDownloaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
