# EasYTDL v0.9.5

A simple Windows GUI for downloading YouTube videos with `yt-dlp`.

## Version notes

- **v0.9.5**: Added quality presets, playlist item selection, and a refreshed interface.
- **v0.9.4**: Restored yt-dlp updates for Python installs; standalone executables explain the update limitation.
- **v0.9.3**: Added the ability to cancel an active download.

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
