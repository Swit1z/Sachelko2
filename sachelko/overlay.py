import os
import json
import time
import tkinter as tk

STATE_FILE = "overlay_msg.json"

class RustHudOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.90)
        self.root.configure(bg="#11161b")
        self.root.geometry("+24+140")

        frame = tk.Frame(self.root, bg="#11161b", highlightbackground="#cd412b", highlightthickness=2, padx=14, pady=10)
        frame.pack()

        self.title_lbl = tk.Label(frame, text="☢️ RUST HUB HUD", font=("Segoe UI", 9, "bold"), fg="#ff785a", bg="#11161b", anchor="w")
        self.title_lbl.pack(fill="x")

        self.msg_lbl = tk.Label(frame, text="", font=("Segoe UI", 11, "bold"), fg="#ffffff", bg="#11161b", justify="left", wraplength=440)
        self.msg_lbl.pack(fill="x", pady=(4, 0))
        self.last_ts = 0
        self.hide_at = 0
        self.root.withdraw()
        try:
            import keyboard, threading
            from screen_scanner import (
                scan_rust_loot_box, scan_rust_genes, reset_rust_genes,
                show_events_now, cycle_crate_timer, start_crate_timer,
                screen_event_watcher_loop
            )
            keyboard.add_hotkey("alt+1", lambda: threading.Thread(target=scan_rust_loot_box, daemon=True).start())
            keyboard.add_hotkey("alt+2", lambda: threading.Thread(target=scan_rust_genes, daemon=True).start())
            keyboard.add_hotkey("alt+3", lambda: threading.Thread(target=reset_rust_genes, daemon=True).start())
            keyboard.add_hotkey("alt+4", lambda: threading.Thread(target=show_events_now, daemon=True).start())
            keyboard.add_hotkey("g+4", lambda: threading.Thread(target=show_events_now, daemon=True).start())
            keyboard.add_hotkey("alt+5", cycle_crate_timer)
            keyboard.add_hotkey("alt+6", lambda: start_crate_timer(10))
            threading.Thread(target=screen_event_watcher_loop, daemon=True).start()
        except Exception:
            pass








        self.poll()


    def poll(self):
        try:
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                ts = float(data.get("ts", 0))
                txt = str(data.get("text", "")).strip()
                if ts > self.last_ts and txt:
                    self.last_ts = ts
                    self.msg_lbl.config(text=txt)
                    self.root.deiconify()
                    self.root.lift()
                    self.hide_at = time.time() + 7.5
        except Exception:
            pass

        if self.hide_at and time.time() > self.hide_at:
            self.root.withdraw()
            self.hide_at = 0

        self.root.after(400, self.poll)

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    RustHudOverlay().run()
