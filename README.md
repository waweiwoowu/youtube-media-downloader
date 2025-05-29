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
- Downloads are rate-limited to avoid triggering YouTube's anti-bot protections.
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

## Building a Standalone Windows Executable

You can create a single `.exe` file that includes all dependencies (except Chrome, which must be installed on the user's system):

### Steps

1. **Download `ffmpeg.exe`**  
   - Download the Windows binary from [ffmpeg.org](https://ffmpeg.org/download.html) or [gyan.dev/ffmpeg/builds](https://www.gyan.dev/ffmpeg/builds/).
   - Place `ffmpeg.exe` in the same directory as `youtube_gui.py`.

2. **Install PyInstaller**  
   ```
   pip install pyinstaller
   ```

3. **Build the executable (no console window):**  
   ```
   pyinstaller --onefile --windowed --add-binary "ffmpeg.exe;." --add-data "youtube_style_icon.ico;." --icon=youtube_style_icon.ico --name "YouTubeMediaDownloader" youtube_gui.py
   ```
   - The `--windowed` flag ensures no console window appears when running the app.

4. **Distribute**  
   - The output `.exe` will be in the `dist/` directory.
   - You can send this single `.exe` file to your friend. No Python or ffmpeg installation is required.

### Notes

- The app will automatically find and use the bundled `ffmpeg.exe` for all audio/video processing.
- Chrome must be installed on the user's system for incognito cookie extraction.