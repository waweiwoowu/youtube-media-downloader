import os
import sys

# Ensure ffmpeg.exe is found by pydub and yt-dlp
if getattr(sys, 'frozen', False):  # Running as bundled exe
    ffmpeg_path = os.path.join(sys._MEIPASS, 'ffmpeg.exe')
    if not os.path.exists(ffmpeg_path):
        ffmpeg_path = os.path.join(os.path.dirname(sys.executable), 'ffmpeg.exe')
else:
    ffmpeg_path = os.path.join(os.path.dirname(__file__), 'ffmpeg.exe')

os.environ["PATH"] = os.path.dirname(ffmpeg_path) + os.pathsep + os.environ["PATH"]

from pydub import AudioSegment
AudioSegment.converter = ffmpeg_path

import glob
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from youtube_downloader import YouTubeMediaDownloader

class YouTubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Media Downloader")

        self.downloader = None
        self.downloaded_mp3 = None
        self.output_dir = os.path.abspath(".")
        os.makedirs(self.output_dir, exist_ok=True)

        # --- YouTube URL Entry ---
        tk.Label(root, text="YouTube URL:").grid(row=0, column=0, sticky="e")
        self.url_entry = tk.Entry(root, width=60)
        self.url_entry.grid(row=0, column=1, padx=5, pady=5)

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

        # --- Download Button ---
        self.download_btn = tk.Button(root, text="Download", command=self.download)
        self.download_btn.grid(row=4, column=0, padx=5, pady=10)

        # --- Convert Button ---
        self.convert_btn = tk.Button(root, text="Convert", state="disabled", command=self.convert)
        self.convert_btn.grid(row=4, column=1, sticky="w", padx=5)

        # --- Progress Bar ---
        self.progress = ttk.Progressbar(root, orient="horizontal", length=400, mode="determinate", style="Horizontal.TProgressbar")
        self.progress.grid(row=5, column=0, columnspan=3, pady=(5, 10), sticky="ew")
        self.progress_label = tk.Label(root, text="")
        self.progress_label.grid(row=6, column=0, columnspan=3, pady=(0, 5))

        # Configure progress bar style
        style = ttk.Style()
        style.configure("Horizontal.TProgressbar", troughcolor='#E0E0E0', background='#4CAF50', thickness=20)

        self.set_ui_state(False)

    def set_ui_state(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self.filename_entry.config(state=state)
        self.output_entry.config(state=state)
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

    def download(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a YouTube URL.")
            return

        self.progress["value"] = 0
        self.progress.config(mode="determinate")
        self.progress_label.config(text="")
        self.download_btn.config(state="disabled")
        self.set_ui_state(False)
        threading.Thread(target=self._download_thread, args=(url,), daemon=True).start()

    def _download_thread(self, url):
        try:
            self.downloader = YouTubeMediaDownloader(
                url, 
                cookies_from_browser="chrome",
                use_incognito=True,
                progress_hook=self.download_progress_hook
            )
            title = self.downloader.safe_title
            self.filename_entry.config(state="normal")
            self.filename_entry.delete(0, tk.END)
            self.filename_entry.insert(0, title)
            self.filename_entry.config(state="normal")
            self.set_ui_state(True)
            self.root.after(0, self.progress.config, {'value': 100})
            self.root.after(0, self.progress_label.config, {'text': 'Download complete. Select format(s) to convert.'})
        except Exception as e:
            messagebox.showerror("Download Error", str(e))
        finally:
            self.root.after(0, self.download_btn.config, {"state": "normal"})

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
            messagebox.showwarning("No Format Selected", "Please select at least one format to convert.")
            return

        self.set_ui_state(False)
        self.download_btn.config(state="disabled")
        self.progress.config(mode="indeterminate")
        self.progress.start()
        self.progress_label.config(text="Converting...")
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

            messagebox.showinfo("Conversion Complete", "\n".join(results))
        except Exception as e:
            messagebox.showerror("Conversion Error", str(e))
        finally:
            self.progress.stop()
            self.progress['value'] = 0
            self.progress_label.config(text="Done.")
            self.progress.state(['disabled'])
            self.set_ui_state(True)
            self.download_btn.config(state="normal")
            self.progress.config(mode="determinate")


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloaderApp(root)
    root.mainloop()
