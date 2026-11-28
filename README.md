# EasYTDL v0.9.5

A simple Windows GUI for downloading YouTube videos with `yt-dlp`.

## Version notes

- **v0.9.5**: Added quality presets, playlist item selection, and a refreshed interface.
- **v0.9.4**: Restored yt-dlp updates for Python installs; standalone executables explain the update limitation.
- **v0.9.3**: Added the ability to cancel an active download.

## Requirements

- Python 3
- `yt-dlp`
- A supported JavaScript runtime (such as Deno) for YouTube challenge solving
- FFmpeg for merging separate video and audio streams when using resolution presets

Install dependencies:

```powershell
python -m pip install yt-dlp
```

The app enables yt-dlp's `ejs:github` remote component to solve YouTube's JavaScript challenges. Make sure Deno is installed and available on `PATH`.
Install FFmpeg and make it available on `PATH` to use resolution presets that require merging separate streams.

## Run

```powershell
python EasYTDL.py
```

Downloaded videos are saved to `Downloads/Video Downloads`.
Playlist and radio links open a selection window showing up to the first 20 items.
Use **Cancel** to stop an active download.
Use **Update yt-dlp** when running from Python to update the current Python environment. The standalone EXE bundles yt-dlp and must be replaced with a newer EXE to update it.

## Build a Windows executable

Install the build dependencies and package the app:

```powershell
python -m pip install yt-dlp pyinstaller
python -m PyInstaller --clean --noconfirm --onefile --windowed --name EasYTDL EasYTDL.py
```

The standalone executable is created at `dist/EasYTDL.exe`.

[Download EasYTDL.exe](https://raw.githubusercontent.com/AlexiTrinune/EasYTDL/master/dist/EasYTDL.exe)
