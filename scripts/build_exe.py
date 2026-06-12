"""Build the standalone Windows .exe with PyInstaller (replaces build.bat logic).

Run from the repo root, inside the venv:

    python scripts/build_exe.py

Requires ffmpeg.exe at the repo root (get it with: python scripts/fetch_ffmpeg.py).
Output: dist/YouTubeMediaDownloader.exe
"""

import os
import shutil
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ensure_pyinstaller():
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller not found; installing the build extra...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-e", ".[build]"])


def main():
    os.chdir(REPO_ROOT)

    if not os.path.exists("ffmpeg.exe"):
        print(
            "ffmpeg.exe not found at the repo root.\n"
            "  Fetch it with:  python scripts/fetch_ffmpeg.py",
            file=sys.stderr,
        )
        return 1

    _ensure_pyinstaller()

    # Clean previous build artifacts.
    for d in ("build", "dist"):
        shutil.rmtree(d, ignore_errors=True)
    if os.path.exists("YouTubeMediaDownloader.spec"):
        os.remove("YouTubeMediaDownloader.spec")

    sep = ";" if os.name == "nt" else ":"
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile", "--windowed",
        "--paths", "src",
        "--collect-submodules", "ytmd",                      # gui/resilience/... submodules
        "--add-binary", f"ffmpeg.exe{sep}.",
        "--add-data", f"youtube_style_icon.ico{sep}.",
        # Package data the app reads at runtime via importlib.resources.
        "--add-data", f"src{os.sep}ytmd{os.sep}resilience{os.sep}clients.yaml{sep}ytmd{sep}resilience",
        "--icon=youtube_style_icon.ico",
        "--name", "YouTubeMediaDownloader",
        f"scripts{os.sep}launch_gui.py",
    ]
    print("Running:", " ".join(cmd))
    result = subprocess.call(cmd)
    if result == 0:
        print("\nBuilt dist/YouTubeMediaDownloader.exe")
    return result


if __name__ == "__main__":
    sys.exit(main())
