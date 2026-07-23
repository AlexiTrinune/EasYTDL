import os
import subprocess
import sys
import re
import tkinter as tk
from pathlib import Path

GUI_VERSION = "0.0.8"

#Text updates in GUI
class ConsoleRedirector:
    def __init__(self, text_widget):
        self.text_widget = text_widget

    def write(self, message):
        self.text_widget.insert(tk.END, message)
        self.text_widget.see(tk.END) # Auto-scroll to the end

    def flush(self):
        pass # Required for file-like objects

root = tk.Tk()
root.title("YTD")
root.geometry("650x520") # set the window size to 650x520
root.resizable(False, False)

droppoint = Path.home() / "Downloads" / "Video Downloads" # Video destination (fixed to Downloads folder now)
print(droppoint)

import threading
from yt_dlp import YoutubeDL

def run_youtube_dl(input_url):
    threading.Thread(
        target=download_video,
        args=(input_url,),
        daemon=True
    ).start()


def download_video(input_url):
    if not os.path.exists(droppoint):
        os.makedirs(droppoint)

    print("Starting download...")

    def progress_hook(d):
        if d["status"] == "downloading":
            percent = d.get("_percent_str", "").strip()
            speed = d.get("_speed_str", "").strip()
            eta = d.get("_eta_str", "").strip()

            print(f"\rDownloading: {percent} | {speed} | ETA: {eta}", end="")

        elif d["status"] == "finished":
            print("\nDownload complete. Processing video...")

    ydl_opts = {
        "format": "best",
        "outtmpl": os.path.join(droppoint, "%(title)s.%(ext)s"),
        "progress_hooks": [progress_hook],
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([input_url])

        print("Finished!")
        root.after(0, show_finish_window)

    except Exception as e:
        print(f"Error: {e}")

def show_finish_window():
    # Show the finish window
    finish = tk.Toplevel(root)
    finish.geometry("200x160")
    finish.title("Done")

    finish_label = tk.Label(finish, text="Done")
    finish_label.pack()

    # Create an "OK" button to close the finish window
    ok_button = tk.Button(finish, text="OK", command=finish.destroy)
    ok_button.pack()

def update_ytdl():
    print("Starting Update")

    cmd = ["yt-dlp.exe", "-U", "-vU", "--no-check-certificate"]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True
        )

        print("Return code:", result.returncode)
        print(result.stdout)

        if result.stderr:
            print(result.stderr)

    except Exception as e:
        print(f"Error: {e}")

def open_folder():
    print("opening download folder")
    if not os.path.exists(droppoint):
        os.makedirs(droppoint)
    os.startfile(droppoint)  # download folder

def get_ytdlp_version():
    try:
        result = subprocess.run(
            ["yt-dlp.exe", "--version"],
            capture_output=True,
            text=True
        )
        return result.stdout.strip()
    except Exception:
        return "Unknown"

# Create a label and text box for the input URL, and move the download button beside it
url_frame = tk.Frame(root)
url_frame.pack()

url_label = tk.Label(url_frame, text="Enter YouTube URL:")
url_label.pack(side=tk.LEFT)

url_entry = tk.Entry(url_frame)
url_entry.pack(side=tk.LEFT, padx=5)

# Create a button to trigger the download
run_button = tk.Button(url_frame, text="Download", command=lambda: run_youtube_dl(url_entry.get()))
run_button.pack(side=tk.RIGHT)

# Create a button to update yt-dlp
update_button = tk.Button(root, text="Update YTDL", command=update_ytdl)
update_button.pack(pady=5)

# Create a button to open the destination folder
open_button = tk.Button(root, text="Open Folder", command=open_folder)
open_button.pack(pady=5)

# Frame to hold the output
output_frame = tk.Frame(root)
output_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# Create a Text widget for displaying output
output_text = tk.Text(output_frame, wrap="word")
output_text.pack(fill=tk.BOTH, expand=True)

# Create a scrollbar for the Text widget
scrollbar = tk.Scrollbar(root, command=output_text.yview)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
output_text.config(yscrollcommand=scrollbar.set)

# Redirect sys.stdout to the custom ConsoleRedirector
sys.stdout = ConsoleRedirector(output_text)

# Version information
version_label = tk.Label(
    root,
    text=f"YT-DLP: {get_ytdlp_version()}    |    GUI: v{GUI_VERSION}",
    font=("Segoe UI", 8),
    fg="gray"
)
version_label.pack(side=tk.BOTTOM, pady=(0, 5))

root.mainloop()
