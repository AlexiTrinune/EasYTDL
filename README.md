# EasYTDL v0.9.2

A simple Windows GUI for downloading YouTube videos with `yt-dlp`.

## Requirements

- Python 3
- `yt-dlp`

Install dependencies:

```powershell
python -m pip install yt-dlp
```

## Run

```powershell
python EasYTDL.py
```

Downloaded videos are saved to `Downloads/Video Downloads`.

## Build a Windows executable

Install the build dependencies and package the app:

```powershell
python -m pip install yt-dlp pyinstaller
python -m PyInstaller --clean --noconfirm --onefile --windowed --name EasYTDL EasYTDL.py
```

The standalone executable is created at `dist/EasYTDL.exe`.

[Download EasYTDL.exe](dist/EasYTDL.exe)
