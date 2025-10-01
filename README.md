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
- [audioop-lts](https://pypi.org/project/audioop-lts/) (required for Python 3.13+)
- [ffmpeg](https://ffmpeg.org/) (must be installed and in your PATH)
- Chrome browser (for incognito cookie extraction)

## Installation

1. **Clone the repository:**
    ```bash
    git clone https://github.com/waweiwoowu/youtube-media-downloader
    cd youtube-media-downloader
    ```

2. **Set up virtual environment:**
    ```bash
    python -m venv .venv
    ```

3. **Activate the virtual environment:**
    - **Windows:**
      ```bash
      .venv\Scripts\activate
      ```
    - **Linux/macOS:**
      ```bash
      source .venv/bin/activate
      ```

4. **Install Python dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

5. **Install ffmpeg:**
    - Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to your system PATH.

6. **Ensure Chrome is installed** (used for incognito cookie extraction).

## Usage

### Quick Start (Windows)

1. **Install dependencies:**
    ```batch
    install.bat
    ```

2. **Run the GUI:**
    ```batch
    run_gui.bat
    ```

3. **Paste a YouTube URL**, choose your output folder and formats, then click **Download**.

### Manual Usage

1. **Activate virtual environment:**
    ```batch
    .venv\Scripts\activate
    ```

2. **Run the GUI:**
    ```bash
    python youtube_gui.py
    ```

3. Paste a YouTube URL, choose your output folder and formats, then click **Download**.

The app will automatically use Chrome incognito mode to fetch fresh cookies for each download.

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

You can create a single `.exe` file that includes all dependencies (except Chrome, which must be installed on the user's system).

### Quick Build (Windows)

1. **Ensure ffmpeg.exe is in the project directory** (download from [ffmpeg.org](https://ffmpeg.org/download.html) or [gyan.dev/ffmpeg/builds](https://www.gyan.dev/ffmpeg/builds/))

2. **Run the build script:**
    ```batch
    build.bat
    ```

3. **Find your executable** in the `dist/` directory.

### Manual Build Steps

1. **Download `ffmpeg.exe`** and place it in the project directory.

2. **Install PyInstaller:**
   ```batch
   pip install pyinstaller
   ```

3. **Build the executable:**
   ```batch
   pyinstaller --onefile --windowed --add-binary "ffmpeg.exe;." --add-data "youtube_style_icon.ico;." --icon=youtube_style_icon.ico --name "YouTubeMediaDownloader" youtube_gui.py
   ```

### Distribution

- The output `.exe` will be in the `dist/` directory.
- Distribute this single file - no Python or ffmpeg installation required for end users.
- Chrome must be installed on the user's system for incognito cookie extraction.