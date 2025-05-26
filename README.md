# YouTube Media Downloader

A simple, user-friendly desktop application to download and convert YouTube videos and audio.  
Built with Python, Tkinter, and yt-dlp, this tool allows you to fetch YouTube content as WAV, MP3, or MP4 files with a modern, privacy-friendly workflow.

## Features

- **Download YouTube videos and audio** as MP4, MP3, or WAV
- **Automatic incognito cookie extraction** (Chrome incognito mode, no manual cookie files needed)
- **Modern, clean GUI** with progress feedback
- **Automatic filename sanitization**
- **Rate limiting** to avoid YouTube restrictions
- **Robust error handling** with user-friendly messages
- **Cross-platform** (Windows, Linux, macOS)

## Requirements

- Python 3.8+
- [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- [pydub](https://github.com/jiaaro/pydub)
- [ffmpeg](https://ffmpeg.org/) (must be installed and in your PATH)
- Chrome browser (for incognito cookie extraction)

## Installation

1. **Clone the repository:**
    ```bash
    git clone https://github.com/yourusername/youtube-media-downloader.git
    cd youtube-media-downloader
    ```

2. **Install Python dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3. **Install ffmpeg:**
    - Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to your system PATH.

4. **Ensure Chrome is installed** (used for incognito cookie extraction).

## Usage

1. Run the GUI:
    ```bash
    python youtube_gui.py
    ```

2. Paste a YouTube URL, choose your output folder and formats, then click **Download** and **Convert**.

3. The app will automatically use Chrome incognito mode to fetch fresh cookies for each download.

## Notes

- This tool does **not** require you to manually export or manage cookies.
- Downloads are rate-limited to avoid triggering YouTube’s anti-bot protections.
- All files are saved to your chosen output directory.

## License

MIT License

---

## requirements.txt

```txt
yt-dlp>=2023.7.6
pydub>=0.25.1
```

> **Note:**  
> You must have `ffmpeg` installed and available in your system PATH for audio conversion to work.

---

## First git commit message

```text
Initial commit: YouTube Media Downloader

- GUI app for downloading/converting YouTube videos and audio (MP4, MP3, WAV)
- Uses yt-dlp and Chrome incognito for automatic cookie handling
- Modern Tkinter interface with progress feedback and error handling
- Includes rate limiting, filename sanitization, and robust output management
```

---

Let me know if you want to customize any part of these files or need further instructions!