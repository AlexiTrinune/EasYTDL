import os
import sys
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk
import threading
import yt_dlp
from yt_dlp import YoutubeDL
from pathlib import Path
from urllib.parse import parse_qs, urlparse

GUI_VERSION = "0.9.5"
PLAYLIST_ITEM_LIMIT = 20
QUALITY_FORMATS = {
    "Best available": "best",
    "2160p or lower": "bestvideo[height<=2160]+bestaudio/best[height<=2160]",
    "1440p or lower": "bestvideo[height<=1440]+bestaudio/best[height<=1440]",
    "1080p or lower": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
    "720p or lower": "bestvideo[height<=720]+bestaudio/best[height<=720]",
    "480p or lower": "bestvideo[height<=480]+bestaudio/best[height<=480]",
    "360p or lower": "bestvideo[height<=360]+bestaudio/best[height<=360]",
}
last_percent = ""
download_cancel_event = threading.Event()
download_thread = None

#Text updates in GUI
class ConsoleRedirector:
    # Initialize the output widget used for redirected console messages.
    def __init__(self, text_widget):
        self.text_widget = text_widget

    # Append console output to the text widget.
    def write(self, message):
        self.text_widget.insert(tk.END, message)
        self.text_widget.see(tk.END) # Auto-scroll to the end

    # Provide the no-op flush method required by stdout.
    def flush(self):
        pass # Required for file-like objects

root = tk.Tk()
root.title("EasYTDL")
root.geometry("600x350")
root.minsize(600, 350)
root.resizable(True, True)

droppoint = Path.home() / "Downloads" / "Video Downloads" # Video destination (fixed to Downloads folder now)
print(droppoint)



# Start a video download or load playlist items for selection.
def run_youtube_dl(input_url):
    global download_thread

    if download_thread is not None and download_thread.is_alive():
        return

    selected_quality = quality_var.get()
    download_cancel_event.clear()
    run_button.config(state=tk.DISABLED)
    cancel_button.config(state=tk.NORMAL)
    update_button.config(state=tk.DISABLED)

    if has_playlist_link(input_url):
        print("Loading playlist items...")
        download_thread = threading.Thread(
            target=load_playlist_items,
            args=(input_url, selected_quality),
            daemon=True
        )
        download_thread.start()
        return

    start_download(input_url, selected_quality)


# Detect playlist and radio links from their query parameters.
def has_playlist_link(input_url):
    query = parse_qs(urlparse(input_url).query)
    return bool(query.get("list") or query.get("start_radio"))


# Launch a worker thread for the requested download.
def start_download(input_url, selected_quality, selected_urls=None):
    global download_thread

    download_thread = threading.Thread(
        target=download_video,
        args=(input_url, selected_quality, selected_urls),
        daemon=True
    )
    download_thread.start()


# Get a direct YouTube video URL from a flat playlist entry.
def get_playlist_entry_url(entry):
    webpage_url = entry.get("webpage_url")
    if webpage_url:
        return webpage_url

    entry_url = entry.get("url")
    if entry_url and entry_url.startswith(("http://", "https://")):
        return entry_url

    video_id = entry.get("id")
    if video_id:
        return f"https://www.youtube.com/watch?v={video_id}"

    return None


# Load up to the configured number of playlist items.
def load_playlist_items(input_url, selected_quality):
    try:
        with YoutubeDL({
            "extract_flat": "in_playlist",
            "playliststart": 1,
            "playlistend": PLAYLIST_ITEM_LIMIT,
            "quiet": True,
            "remote_components": ["ejs:github"],
        }) as ydl:
            playlist_info = ydl.extract_info(input_url, download=False)

        raw_entries = playlist_info.get("entries") if playlist_info else None
        entries = []
        for position, entry in enumerate(raw_entries or [], start=1):
            if not entry:
                continue

            entry_url = get_playlist_entry_url(entry)
            if not entry_url:
                continue

            title = entry.get("title") or entry.get("id") or f"Item {position}"
            playlist_index = entry.get("playlist_index") or position
            entries.append((playlist_index, title, entry_url))
            if len(entries) == PLAYLIST_ITEM_LIMIT:
                break

        if not entries:
            raise ValueError("No playlist items were found in this link.")

        if download_cancel_event.is_set():
            root.after(0, reset_download_controls)
            print("Playlist loading cancelled.")
            return

        root.after(
            0,
            lambda: show_playlist_selection(input_url, selected_quality, entries),
        )
    except Exception as e:
        error_message = str(e)
        root.after(0, lambda: show_playlist_error(error_message))


# Display an error raised while loading playlist items.
def show_playlist_error(error_message):
    print(f"Error loading playlist: {error_message}")
    messagebox.showerror("Playlist error", error_message)
    reset_download_controls()


# Show the checkbox dialog for selecting playlist items.
def show_playlist_selection(input_url, selected_quality, entries):
    if download_cancel_event.is_set():
        reset_download_controls()
        print("Playlist selection cancelled.")
        return

    selection_window = tk.Toplevel(root)
    selection_window.title("Select playlist items")
    selection_window.geometry("560x440")
    selection_window.transient(root)

    tk.Label(
        selection_window,
        text=(
            f"Showing up to the first {PLAYLIST_ITEM_LIMIT} items.\n"
            "Check one or more items; double-click also checks an item."
        ),
    ).pack(anchor=tk.W, padx=10, pady=(10, 5))

    list_frame = tk.Frame(selection_window)
    list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    checklist_canvas = tk.Canvas(list_frame, highlightthickness=0)
    checklist_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    list_scrollbar = tk.Scrollbar(
        list_frame,
        orient=tk.VERTICAL,
        command=checklist_canvas.yview,
    )
    list_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    checklist_canvas.config(yscrollcommand=list_scrollbar.set)

    checkbox_frame = tk.Frame(checklist_canvas)
    checkbox_window = checklist_canvas.create_window(
        (0, 0),
        window=checkbox_frame,
        anchor=tk.NW,
    )
    checkbox_frame.bind(
        "<Configure>",
        lambda event: checklist_canvas.configure(
            scrollregion=checklist_canvas.bbox("all")
        ),
    )
    checklist_canvas.bind(
        "<Configure>",
        lambda event: checklist_canvas.itemconfigure(
            checkbox_window,
            width=event.width,
        ),
    )

    selection_vars = []
    for position, title, _entry_url in entries:
        selection_var = tk.BooleanVar(master=selection_window, value=False)
        checkbox = tk.Checkbutton(
            checkbox_frame,
            text=f"{position}. {title}",
            variable=selection_var,
            anchor=tk.W,
            justify=tk.LEFT,
            wraplength=500,
        )
        checkbox.pack(fill=tk.X, anchor=tk.W)

        # Keep a double-clicked item checked.
        def select_checkbox_on_double_click(event, selected=selection_var):
            selected.set(True)
            return "break"

        checkbox.bind("<Double-Button-1>", select_checkbox_on_double_click)
        selection_vars.append(selection_var)

    # Check every item currently shown in the dialog.
    def select_all():
        for selection_var in selection_vars:
            selection_var.set(True)

    # Close the selection dialog and restore the main controls.
    def cancel_selection():
        selection_window.destroy()
        reset_download_controls()
        print("Playlist selection cancelled.")

    # Download the URLs of the playlist items whose checkboxes are checked.
    def download_selected():
        selected_urls = [
            entries[index][2]
            for index, selection_var in enumerate(selection_vars)
            if selection_var.get()
        ]
        if not selected_urls:
            messagebox.showwarning(
                "No items selected",
                "Select at least one playlist item to download.",
                parent=selection_window,
            )
            return

        selection_window.destroy()
        start_download(input_url, selected_quality, selected_urls)

    button_frame = tk.Frame(selection_window)
    button_frame.pack(fill=tk.X, padx=10, pady=(5, 10))

    tk.Button(button_frame, text="Select All", command=select_all).pack(side=tk.LEFT)
    tk.Button(button_frame, text="Cancel", command=cancel_selection).pack(side=tk.RIGHT)
    tk.Button(
        button_frame,
        text="Download Selected",
        command=download_selected,
    ).pack(side=tk.RIGHT, padx=5)

    selection_window.protocol("WM_DELETE_WINDOW", cancel_selection)
    selection_window.grab_set()
    checklist_canvas.focus_set()


# Restore the main controls after a worker finishes or is cancelled.
def reset_download_controls():
    run_button.config(state=tk.NORMAL)
    cancel_button.config(state=tk.DISABLED)
    update_button.config(state=tk.NORMAL)


# Request cancellation of the active download or playlist load.
def cancel_download():
    if download_thread is not None and download_thread.is_alive():
        download_cancel_event.set()
        cancel_button.config(state=tk.DISABLED)
        print("Cancelling download...")


# Download a video or the selected playlist URLs with the chosen quality.
def download_video(input_url, selected_quality, selected_urls=None):
    global last_percent
    last_percent = ""

    if not os.path.exists(droppoint):
        os.makedirs(droppoint)

    print("Starting download...")

    # Update progress output and stop when cancellation is requested.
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
        "format": QUALITY_FORMATS[selected_quality],
        "remote_components": ["ejs:github"],
        "outtmpl": os.path.join(droppoint, "%(title)s.%(ext)s"),
        "progress_hooks": [progress_hook],
        "noprogress": False,
    }
    try:
        with YoutubeDL(ydl_opts) as ydl:
            download_urls = selected_urls if selected_urls is not None else [input_url]
            ydl.download(download_urls)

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
        root.after(0, reset_download_controls)

# Show a confirmation window after a successful download.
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

# Start the yt-dlp update unless running from the standalone executable.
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


# Upgrade yt-dlp and update the version shown in the GUI.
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

# Open the folder where downloaded videos are saved.
def open_folder():
    print("opening download folder")
    if not os.path.exists(droppoint):
        os.makedirs(droppoint)
    os.startfile(droppoint)  # download folder

# Return the version of the installed yt-dlp package.
def get_ytdlp_version():
    return yt_dlp.version.__version__

# Create a label and text box for the input URL, and move the download button beside it
url_frame = tk.Frame(root)
url_frame.pack()

url_label = tk.Label(url_frame, text="Enter YouTube URL:")
url_label.pack(side=tk.LEFT)

url_entry = tk.Entry(url_frame)
url_entry.pack(side=tk.LEFT, padx=5)

quality_frame = tk.Frame(url_frame)
quality_frame.pack(side=tk.LEFT, padx=5)

quality_label = tk.Label(quality_frame, text="Download quality:")
quality_label.pack(side=tk.LEFT)

quality_var = tk.StringVar(value="Best available")
quality_dropdown = ttk.Combobox(
    quality_frame,
    textvariable=quality_var,
    values=list(QUALITY_FORMATS),
    state="readonly",
    width=18,
)
quality_dropdown.pack(side=tk.LEFT, padx=5)

# Place the download and cancel buttons below the URL and quality controls.
download_frame = tk.Frame(root)
download_frame.pack(pady=4)

# Create a button to trigger the download
run_button = tk.Button(
    download_frame,
    text="Download",
    command=lambda: run_youtube_dl(url_entry.get()),
)
run_button.pack(side=tk.LEFT, padx=(0, 5))

# Create a button to cancel current download
cancel_button = tk.Button(
    download_frame,
    text="Cancel",
    command=cancel_download,
    state=tk.DISABLED,
)
cancel_button.pack(side=tk.LEFT, padx=(5, 0))

# Place the update and folder actions together.
action_frame = tk.Frame(root)
action_frame.pack(pady=5)

update_button = tk.Button(action_frame, text="Update", command=update_ytdl)
update_button.pack(side=tk.LEFT, padx=(0, 5))

open_button = tk.Button(action_frame, text="Open Folder", command=open_folder)
open_button.pack(side=tk.LEFT, padx=(5, 0))

# Frame to hold the output
output_frame = tk.Frame(root)
output_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# Create a Text widget for displaying output
output_text = tk.Text(output_frame, wrap="word", height=10)
output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

# Create a scrollbar for the Text widget
scrollbar = tk.Scrollbar(output_frame, command=output_text.yview)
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
