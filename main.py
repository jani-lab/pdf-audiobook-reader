import threading
import time
import tkinter as tk
from tkinter import filedialog
import pyttsx3
import PyPDF2

root = tk.Tk()
root.withdraw()
book = filedialog.askopenfilename(parent=root, title="Select a PDF file", filetypes=[("PDF files", "*.pdf" )])
if not book:
    raise SystemExit("No PDF file selected.")

reader = PyPDF2.PdfReader(book)
pages_text = [reader.pages[i].extract_text() or "" for i in range(len(reader.pages))]
engine_ref = {"engine": None}
state = {
    "page_index": 0,
}
play_event = threading.Event()
stop_event = threading.Event()
play_event.set()

root.deiconify()
root.title("Audiobook Reader")
root.geometry("300x150")
root.attributes("-topmost", True)
root.lift()
root.focus_force()
root.after(100, lambda: root.attributes("-topmost", False))

status_label = tk.Label(root, text="Ready to play")
status_label.pack(pady=10)

page_label = tk.Label(root, text=f"Page 0 of {len(pages_text)}")
page_label.pack(pady=5)


def update_labels():
    page_label.config(text=f"Page {state['page_index'] + 1} of {len(pages_text)}")
    if stop_event.is_set():
        status_label.config(text="Stopped")
    elif not play_event.is_set():
        status_label.config(text="Paused")
    else:
        status_label.config(text="Playing")


def stop_engine():
    engine = engine_ref.get("engine")
    if engine is not None:
        try:
            engine.stop()
        except Exception:
            pass
    engine_ref["engine"] = None


def speak_pages():
    while state["page_index"] < len(pages_text) and not stop_event.is_set():
        play_event.wait()
        if stop_event.is_set():
            break

        text = pages_text[state["page_index"]]
        if text.strip():
            root.after(0, update_labels)
            engine = pyttsx3.init()
            engine_ref["engine"] = engine
            engine.say(text)
            engine.runAndWait()
            engine_ref["engine"] = None
            if not play_event.is_set() or stop_event.is_set():
                continue
        else:
            print(f"Page {state['page_index'] + 1} has no extractable text.")

        state["page_index"] += 1
        root.after(0, update_labels)

    if state["page_index"] >= len(pages_text):
        root.after(0, lambda: status_label.config(text="Finished"))


player_thread = None


def start_playback():
    global player_thread
    if player_thread is None or not player_thread.is_alive():
        stop_event.clear()
        play_event.set()
        player_thread = threading.Thread(target=speak_pages, daemon=True)
        player_thread.start()
        update_labels()
    else:
        play_event.set()
        update_labels()


def pause():
    if play_event.is_set() and not stop_event.is_set():
        play_event.clear()
        stop_engine()
        update_labels()


def resume():
    if not play_event.is_set() and not stop_event.is_set():
        play_event.set()
        update_labels()


def stop():
    if not stop_event.is_set():
        stop_event.set()
        play_event.set()
        stop_engine()
        update_labels()


button_frame = tk.Frame(root)
button_frame.pack(pady=10)

pause_button = tk.Button(button_frame, text="Pause", width=8, command=pause)
pause_button.grid(row=0, column=0, padx=5)

resume_button = tk.Button(button_frame, text="Resume", width=8, command=resume)
resume_button.grid(row=0, column=1, padx=5)

stop_button = tk.Button(button_frame, text="Stop", width=8, command=stop)
stop_button.grid(row=0, column=2, padx=5)

start_playback()
root.mainloop()