# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v0.1.0] - 2025-05-29

### Added
- **Initial release** of YouTube Media Downloader
- **GUI Application** built with Tkinter for user-friendly YouTube media downloading
- **Multi-format support**: Download YouTube content as MP4 video, MP3 audio, or WAV audio
- **Automatic incognito cookie extraction** using Chrome browser (no manual cookie management required)
- **Progress tracking** with real-time download progress bars and status updates
- **Rate limiting** to prevent YouTube restrictions (30-second minimum interval between downloads)
- **Automatic filename sanitization** to handle special characters and long titles
- **Playlist URL handling** - automatically extracts individual video URLs from playlist links
- **Error handling** with user-friendly error messages for common YouTube restrictions
- **Cross-platform support** (Windows, Linux, macOS)
- **Standalone executable** build support using PyInstaller (Windows)
- **FFmpeg integration** for audio conversion and video processing
- **Threaded downloads** to keep GUI responsive during downloads
- **Output directory selection** with browse functionality

### Technical Features
- **Core library** (`youtube_downloader.py`) with YouTubeMediaDownloader class
- **Privacy-focused workflow** using incognito browser sessions
- **Robust error handling** for unavailable videos, region restrictions, and copyright issues
- **Format availability detection** before download attempts
- **MP3 to WAV conversion** capability using pydub
- **Unicode filename support** with proper sanitization

### Dependencies
- Python 3.8+
- yt-dlp for YouTube downloading
- pydub for audio processing
- audioop-lts for audio operations (Python 3.13+ compatibility)
- FFmpeg for media conversion
- Chrome browser for cookie extraction

### Build System
- PyInstaller configuration for creating standalone Windows executables
- Virtual environment setup for development
- Requirements.txt for dependency management

[v0.1.0]: https://github.com/yourusername/youtube-media-downloader/releases/tag/v0.1.0

