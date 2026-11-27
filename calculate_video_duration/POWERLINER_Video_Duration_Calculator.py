
import os
import cv2
import tkinter as tk
from PIL import Image, ImageTk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from threading import Thread
from queue import Queue


# =========================================================
# CONFIGURATION
# =========================================================

APP_TITLE = "POWERLINER | Video Duration Calculator | v1.0.0"

BG_COLOR = "#000000"
PANEL_COLOR = "#062255"
CARD_COLOR = "#111827"
WHITE = "#FFFFFF"
LIGHT_GRAY = "#E4E4E4"
BLUE_GRAY = "#61687D"
ACCENT_COLOR = "#4A90E2"

DEFAULT_PATH = r""


# =========================================================
# MAIN WINDOW
# =========================================================

window = tk.Tk()

window.title(APP_TITLE)
window.geometry("1100x900")
window.minsize(1200, 900)
window.configure(bg=BG_COLOR)
# =========================================================
# APPLICATION ICON
# =========================================================

icon_path = (
    Path(__file__).resolve().parent
    / "assets"
    / "powerliner_icon.png"
)

icon_image = tk.PhotoImage(file=str(icon_path))
window.iconphoto(True, icon_image)

# =========================================================
# STYLE
# =========================================================

style = ttk.Style()

style.theme_use("clam")

style.configure(
    "Treeview",
    background=CARD_COLOR,
    foreground=WHITE,
    fieldbackground=CARD_COLOR,
    rowheight=32,
    borderwidth=0,
    font=("Segoe UI", 10)
)

style.configure(
    "Treeview.Heading",
    background=PANEL_COLOR,
    foreground=WHITE,
    font=("Segoe UI", 10, "bold"),
    padding=10
)

style.map(
    "Treeview",
    background=[("selected", ACCENT_COLOR)],
    foreground=[("selected", WHITE)]
)

style.configure(
    "Vertical.TScrollbar",
    background=BLUE_GRAY,
    troughcolor=BG_COLOR,
    bordercolor=BG_COLOR,
    arrowcolor=WHITE
)


# =========================================================
# VARIABLES
# =========================================================

selected_path = tk.StringVar(value=DEFAULT_PATH)

video_count_var = tk.StringVar(value="0")
total_duration_var = tk.StringVar(value="00:00:00")
total_hours_var = tk.StringVar(value="0.00 hours")
average_duration_var = tk.StringVar(value="00:00:00")

status_var = tk.StringVar(value="Ready")

result_queue = Queue()


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def format_duration(seconds):
    """Convert seconds to HH:MM:SS."""

    seconds = max(0, int(seconds))

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60

    return f"{hours:02}:{minutes:02}:{remaining_seconds:02}"


def get_video_duration(file_path):
    """Return video duration in seconds."""

    cap = cv2.VideoCapture(str(file_path))

    try:
        if not cap.isOpened():
            return None

        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)

        if fps <= 0 or frame_count < 0:
            return None

        duration = frame_count / fps

        if duration < 0:
            return None

        return duration

    except Exception:
        return None

    finally:
        cap.release()


# =========================================================
# FOLDER SELECTION
# =========================================================

def choose_folder():

    folder = filedialog.askdirectory(
        title="Select Video Folder",
        initialdir=selected_path.get()
        if os.path.isdir(selected_path.get())
        else str(Path.home())
    )

    if folder:
        selected_path.set(folder)


# =========================================================
# CLEAR TABLE
# =========================================================

def clear_table():

    for item in video_table.get_children():
        video_table.delete(item)


# =========================================================
# SCAN VIDEOS
# =========================================================

def scan_videos_worker(folder):

    videos = []
    total_seconds = 0.0
    failed_count = 0

    try:

        for root, dirs, files in os.walk(folder):

            dirs.sort()

            for filename in sorted(files):

                if not filename.lower().endswith(".mp4"):
                    continue

                file_path = os.path.join(root, filename)

                duration = get_video_duration(file_path)

                if duration is None:
                    failed_count += 1

                    videos.append({
                        "name": filename,
                        "path": file_path,
                        "duration": None
                    })

                    continue

                total_seconds += duration

                videos.append({
                    "name": filename,
                    "path": file_path,
                    "duration": duration
                })

        result_queue.put({
            "success": True,
            "videos": videos,
            "total_seconds": total_seconds,
            "failed_count": failed_count
        })

    except Exception as error:

        result_queue.put({
            "success": False,
            "error": str(error)
        })


def start_scan():

    folder = selected_path.get().strip()

    if not folder:
        messagebox.showwarning(
            "Warning",
            "Please select a folder."
        )
        return

    if not os.path.isdir(folder):
        messagebox.showerror(
            "Error",
            "The selected folder does not exist."
        )
        return

    scan_button.config(state="disabled")
    browse_button.config(state="disabled")

    clear_table()

    video_count_var.set("...")
    total_duration_var.set("Calculating...")
    total_hours_var.set("Calculating...")
    average_duration_var.set("Calculating...")

    status_var.set("Scanning videos...")

    Thread(
        target=scan_videos_worker,
        args=(folder,),
        daemon=True
    ).start()

    window.after(100, check_scan_result)


def check_scan_result():

    try:
        result = result_queue.get_nowait()

    except Exception:
        window.after(100, check_scan_result)
        return

    scan_button.config(state="normal")
    browse_button.config(state="normal")

    if not result["success"]:

        status_var.set("Scan failed")

        messagebox.showerror(
            "Error",
            result["error"]
        )

        return

    videos = result["videos"]
    total_seconds = result["total_seconds"]
    failed_count = result["failed_count"]

    # Update statistics

    video_count_var.set(str(len(videos)))

    total_duration_var.set(
        format_duration(total_seconds)
    )

    total_hours_var.set(
        f"{total_seconds / 3600:.2f} hours"
    )

    valid_count = len(videos) - failed_count

    average_seconds = (
        total_seconds / valid_count
        if valid_count > 0
        else 0
    )

    average_duration_var.set(
        format_duration(average_seconds)
    )

    # Populate table

    for video in videos:

        if video["duration"] is None:

            duration_text = "Unreadable"

        else:

            duration_text = format_duration(
                video["duration"]
            )

        video_table.insert(
            "",
            "end",
            values=(
                video["name"],
                duration_text,
                video["path"]
            )
        )

    # Update status

    if failed_count > 0:

        status_var.set(
            f"Completed | {failed_count} video(s) could not be read"
        )

    else:

        status_var.set(
            f"Completed | {len(videos)} MP4 video(s) found"
        )


# =========================================================
# EXPORT RESULTS
# =========================================================

def export_results():

    rows = video_table.get_children()

    if not rows:
        messagebox.showwarning(
            "Warning",
            "There are no results to export."
        )
        return

    output_file = filedialog.asksaveasfilename(
        title="Save Results",
        defaultextension=".csv",
        filetypes=[
            ("CSV Files", "*.csv"),
            ("Text Files", "*.txt")
        ],
        initialfile="video_durations.csv"
    )

    if not output_file:
        return

    try:

        import csv

        with open(
            output_file,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Video Name",
                "Duration",
                "File Path"
            ])

            for row in rows:
                writer.writerow(
                    video_table.item(row, "values")
                )

            writer.writerow([])
            writer.writerow([
                "Total Videos",
                video_count_var.get()
            ])

            writer.writerow([
                "Total Duration",
                total_duration_var.get()
            ])

            writer.writerow([
                "Total Hours",
                total_hours_var.get()
            ])

            writer.writerow([
                "Average Duration",
                average_duration_var.get()
            ])

        messagebox.showinfo(
            "Success",
            "Results exported successfully."
        )

    except Exception as error:

        messagebox.showerror(
            "Export Error",
            str(error)
        )


# =========================================================
# HEADER
# =========================================================

header = tk.Frame(
    window,
    bg=PANEL_COLOR,
    height=90
)

header.pack(fill="x")
header.pack_propagate(False)
# =========================================================
# POWERLINER LOGO
# =========================================================

logo_path = Path(__file__).resolve().parent / "assets" / "powerliner_icon.png"

logo_image = Image.open(logo_path).convert("RGBA")
logo_image.thumbnail((55, 55), Image.Resampling.LANCZOS)

logo_photo = ImageTk.PhotoImage(logo_image)

logo_label = tk.Label(
    header,
    image=logo_photo,
    bg=PANEL_COLOR
)

logo_label.pack(
    side="left",
    padx=(20, 10),
    pady=10
)
title_label = tk.Label(
    header,
    text="VIDEO DURATION CALCULATOR",
    bg=PANEL_COLOR,
    fg=WHITE,
    font=("Segoe UI", 19, "bold")
)

title_label.pack(
    side="left",
    padx=25,
    pady=20
)

brand_label = tk.Label(
    header,
    text="POWERLINER",
    bg=PANEL_COLOR,
    fg=LIGHT_GRAY,
    font=("Segoe UI", 20, "bold")
)

brand_label.pack(
    side="right",
    padx=25
)


# =========================================================
# FOLDER SECTION
# =========================================================

folder_frame = tk.Frame(
    window,
    bg=CARD_COLOR,
    padx=18,
    pady=16
)

folder_frame.pack(
    fill="x",
    padx=20,
    pady=(20, 12)
)

folder_label = tk.Label(
    folder_frame,
    text="VIDEO FOLDER",
    bg=CARD_COLOR,
    fg=WHITE,
    font=("Segoe UI", 10, "bold")
)

folder_label.pack(
    anchor="w",
    pady=(0, 8)
)

folder_row = tk.Frame(
    folder_frame,
    bg=CARD_COLOR
)

folder_row.pack(fill="x")

folder_entry = tk.Entry(
    folder_row,
    textvariable=selected_path,
    bg=BG_COLOR,
    fg=WHITE,
    insertbackground=WHITE,
    relief="flat",
    font=("Segoe UI", 10)
)

folder_entry.pack(
    side="left",
    fill="x",
    expand=True,
    ipady=9,
    padx=(0, 10)
)

browse_button = tk.Button(
    folder_row,
    text="Browse Folder",
    command=choose_folder,
    bg=BLUE_GRAY,
    fg=WHITE,
    activebackground=ACCENT_COLOR,
    activeforeground=WHITE,
    relief="flat",
    cursor="hand2",
    font=("Segoe UI", 10, "bold"),
    padx=15,
    pady=8
)

browse_button.pack(side="right")


# =========================================================
# STATISTICS CARDS
# =========================================================

stats_frame = tk.Frame(
    window,
    bg=BG_COLOR
)

stats_frame.pack(
    fill="x",
    padx=20,
    pady=8
)


def create_stat_card(parent, title, variable):

    card = tk.Frame(
        parent,
        bg=CARD_COLOR,
        padx=15,
        pady=15
    )

    card.pack(
        side="left",
        fill="both",
        expand=True,
        padx=5
    )

    tk.Label(
        card,
        text=title,
        bg=CARD_COLOR,
        fg=BLUE_GRAY,
        font=("Segoe UI", 10, "bold")
    ).pack(anchor="w")

    tk.Label(
        card,
        textvariable=variable,
        bg=CARD_COLOR,
        fg=WHITE,
        font=("Segoe UI", 17, "bold")
    ).pack(
        anchor="w",
        pady=(10, 0)
    )

    return card


create_stat_card(
    stats_frame,
    "TOTAL VIDEOS",
    video_count_var
)

create_stat_card(
    stats_frame,
    "TOTAL DURATION",
    total_duration_var
)

create_stat_card(
    stats_frame,
    "TOTAL HOURS",
    total_hours_var
)

create_stat_card(
    stats_frame,
    "AVERAGE DURATION",
    average_duration_var
)


# =========================================================
# RESULTS TABLE
# =========================================================

table_frame = tk.Frame(
    window,
    bg=CARD_COLOR
)

table_frame.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=(12, 10)
)

table_title = tk.Label(
    table_frame,
    text="VIDEO DETAILS",
    bg=CARD_COLOR,
    fg=WHITE,
    font=("Segoe UI", 11, "bold")
)

table_title.pack(
    anchor="w",
    padx=15,
    pady=12
)

columns = (
    "name",
    "duration",
    "path"
)

video_table = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings"
)

video_table.heading(
    "name",
    text="Video Name"
)

video_table.heading(
    "duration",
    text="Duration"
)

video_table.heading(
    "path",
    text="File Path"
)

video_table.column(
    "name",
    width=250,
    minwidth=150
)

video_table.column(
    "duration",
    width=120,
    minwidth=100,
    anchor="center"
)

video_table.column(
    "path",
    width=450,
    minwidth=200
)

scrollbar = ttk.Scrollbar(
    table_frame,
    orient="vertical",
    command=video_table.yview
)

video_table.configure(
    yscrollcommand=scrollbar.set
)

scrollbar.pack(
    side="right",
    fill="y",
    padx=(0, 8),
    pady=(0, 10)
)

video_table.pack(
    fill="both",
    expand=True,
    padx=(12, 0),
    pady=(0, 10)
)


# =========================================================
# BOTTOM BUTTONS - FIXED FOOTER
# =========================================================

bottom_frame = tk.Frame(
    window,
    bg=BG_COLOR,
    height=75
)

bottom_frame.pack(
    side="bottom",
    fill="x",
    padx=20,
    pady=(5, 10)
)

bottom_frame.pack_propagate(False)

scan_button = tk.Button(
    bottom_frame,
    text="SCAN VIDEOS",
    command=start_scan,
    bg=ACCENT_COLOR,
    fg=WHITE,
    activebackground=PANEL_COLOR,
    activeforeground=WHITE,
    relief="flat",
    cursor="hand2",
    font=("Tahoma", 16, "bold"),
    padx=20,
    pady=10
)

scan_button.pack(
    side="left",
    padx=(0, 10),
    pady=10
)


export_button = tk.Button(
    bottom_frame,
    text="EXPORT RESULTS",
    command=export_results,
    bg=BLUE_GRAY,
    fg=WHITE,
    activebackground=PANEL_COLOR,
    activeforeground=WHITE,
    relief="flat",
    cursor="hand2",
    font=("Tahoma", 16, "bold"),
    padx=20,
    pady=10
)

export_button.pack(
    side="left",
    padx=(0, 10),
    pady=10
)


status_label = tk.Label(
    bottom_frame,
    textvariable=status_var,
    bg=BG_COLOR,
    fg=LIGHT_GRAY,
    font=("Tahoma", 9)
)

status_label.pack(
    side="right",
    padx=5
)
# EXIT BUTTON

exit_button = tk.Button(
    bottom_frame,
    text="EXIT",
    command=window.destroy,
    bg="#aa0404",
    fg="#FFFFFF",
    activebackground="#61687D",
    activeforeground="#FFFFFF",
    relief="flat",
    cursor="hand2",
    font=("Segoe UI", 16, "bold"),
    padx=25,
    pady=10
)

exit_button.pack(
    side="left",
    padx=(0, 10),
    pady=10
)
# =========================================================
# START APPLICATION
# =========================================================

window.mainloop()