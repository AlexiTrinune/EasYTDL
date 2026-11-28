import os
import sys
import subprocess
import tkinter as tk
from tkinter import messagebox
import threading
import yt_dlp
from yt_dlp import YoutubeDL
from pathlib import Path

GUI_VERSION = "0.9.4"
last_percent = ""
download_cancel_event = threading.Event()
download_thread = None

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
root.title("EasYTDL")
root.geometry("650x520") # set the window size to 650x520
root.resizable(False, False)

droppoint = Path.home() / "Downloads" / "Video Downloads" # Video destination (fixed to Downloads folder now)
print(droppoint)



def run_youtube_dl(input_url):
    global download_thread

    if download_thread is not None and download_thread.is_alive():
        return

    download_cancel_event.clear()
    run_button.config(state=tk.DISABLED)
    cancel_button.config(state=tk.NORMAL)
    update_button.config(state=tk.DISABLED)
    download_thread = threading.Thread(
        target=download_video,
        args=(input_url,),
        daemon=True
    )
    download_thread.start()


def cancel_download():
    if download_thread is not None and download_thread.is_alive():
        download_cancel_event.set()
        cancel_button.config(state=tk.DISABLED)
        print("Cancelling download...")


def download_video(input_url):
    global last_percent
    last_percent = ""

    if not os.path.exists(droppoint):
        os.makedirs(droppoint)

    print("Starting download...")

    def progress_hook(d):
        global last_percent

        if download_cancel_event.is_set():
            raise yt_dlp.utils.DownloadCancelled("Download cancelled by user")

        if d["status"] == "downloading":
            percent = d.get("_percent_str", "").strip()
            speed = d.get("_speed_str", "").strip()
            eta = d.get("_eta_str", "").strip()

            if percent != last_percent:
                last_percent = percent
                print(f"Downloading: {percent} | {speed} | ETA: {eta}")

        elif d["status"] == "finished":
            print("Download complete.")
            print("Processing video...")

    ydl_opts = {
        "format": "best",
        "remote_components": ["ejs:github"],
        "outtmpl": os.path.join(droppoint, "%(title)s.%(ext)s"),
        "progress_hooks": [progress_hook],
        "noprogress": False,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([input_url])

        if download_cancel_event.is_set():
            print("Download cancelled.")
            return
        print("Finished!")
        root.after(0, show_finish_window)

    except yt_dlp.utils.DownloadCancelled:
        print("Download cancelled.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        root.after(0, lambda: run_button.config(state=tk.NORMAL))
        root.after(0, lambda: cancel_button.config(state=tk.DISABLED))
        root.after(0, lambda: update_button.config(state=tk.NORMAL))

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
    if getattr(sys, "frozen", False):
        messagebox.showinfo(
            "Update yt-dlp",
            "The standalone executable bundles yt-dlp and cannot update it separately. Download the latest EasYTDL executable instead.",
        )
        return

    if download_thread is not None and download_thread.is_alive():
        return

    run_button.config(state=tk.DISABLED)
    update_button.config(state=tk.DISABLED)
    threading.Thread(target=update_ytdlp_worker, daemon=True).start()


def update_ytdlp_worker():
    print("Checking for yt-dlp updates...")

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"],
            capture_output=True,
            text=True,
            check=False,
        )

        if result.stdout:
            print(result.stdout.rstrip())
        if result.stderr:
            print(result.stderr.rstrip())
        if result.returncode != 0:
            print(f"yt-dlp update failed with exit code {result.returncode}.")
            return

        version_result = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        if version_result.returncode != 0:
            print(f"Unable to verify yt-dlp version: {version_result.stderr.strip()}")
            return

        updated_version = version_result.stdout.strip()
        root.after(
            0,
            lambda: version_label.config(
                text=f"YT-DLP: {updated_version}    |    GUI: v{GUI_VERSION}"
            ),
        )
        print(
            f"yt-dlp is now version {updated_version}. Restart the app to use the updated package."
        )
    except OSError as e:
        print(f"Error running the yt-dlp update: {e}")
    finally:
        root.after(0, lambda: run_button.config(state=tk.NORMAL))
        root.after(0, lambda: update_button.config(state=tk.NORMAL))

def open_folder():
    print("opening download folder")
    if not os.path.exists(droppoint):
        os.makedirs(droppoint)
    os.startfile(droppoint)  # download folder

def get_ytdlp_version():
    return yt_dlp.version.__version__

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

# Create a button to cancel current download
cancel_button = tk.Button(url_frame, text="Cancel", command=cancel_download, state=tk.DISABLED)
cancel_button.pack(side=tk.RIGHT, padx=5)

update_button = tk.Button(root, text="Update", command=update_ytdl)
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
