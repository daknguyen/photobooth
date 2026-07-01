from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from booth.camera import CameraError, DigiCamControl
from booth.config import Config, load
from booth.printer import print_image
from booth.process import prepare_for_print, save_preview


class BoothApp:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.camera = DigiCamControl(cfg.camera)
        self.busy = False

        self.root = tk.Tk()
        self.root.title("Photobooth")
        self.root.configure(bg="#111")
        if cfg.booth.fullscreen:
            self.root.attributes("-fullscreen", True)
        else:
            self.root.geometry("900x700")

        self.status = tk.Label(self.root, text="Ready", fg="#eee", bg="#111", font=("Segoe UI", 16))
        self.status.pack(pady=12)

        self.preview = tk.Label(self.root, bg="#222")
        self.preview.pack(expand=True, fill="both", padx=20, pady=10)

        btn_frame = tk.Frame(self.root, bg="#111")
        btn_frame.pack(pady=16)
        self.shoot_btn = tk.Button(
            btn_frame,
            text="TAKE PHOTO",
            font=("Segoe UI", 20, "bold"),
            width=14,
            command=self.start_session,
        )
        self.shoot_btn.pack(side="left", padx=8)
        tk.Button(btn_frame, text="Quit", font=("Segoe UI", 12), command=self.root.destroy).pack(side="left")

        self.root.bind("<space>", lambda _e: self.start_session())
        self.root.bind("<Escape>", lambda _e: self.root.destroy())

        if not self.camera.ping():
            self.status.config(
                text="digiCamControl not reachable — install it, plug in D750, enable web server"
            )

    def _set_preview(self, path: Path) -> None:
        from PIL import Image, ImageTk

        img = Image.open(path)
        max_w, max_h = 800, 520
        ratio = min(max_w / img.width, max_h / img.height, 1.0)
        if ratio < 1.0:
            img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.Resampling.NEAREST)
        self._tk_img = ImageTk.PhotoImage(img)
        self.preview.config(image=self._tk_img)

    def start_session(self) -> None:
        if self.busy:
            return
        threading.Thread(target=self._run_session, daemon=True).start()

    def _run_session(self) -> None:
        self.busy = True
        self.shoot_btn.config(state="disabled")
        try:
            for n in range(self.cfg.booth.countdown_seconds, 0, -1):
                self._set_status(f"{n}…")
                self.root.after(0, lambda t=str(n): self.status.config(text=t))
                threading.Event().wait(1)

            self._set_status("Capturing…")
            try:
                raw = self.camera.capture()
            except (CameraError, OSError) as e:
                self._fail(f"Camera: {e}")
                return

            self._set_status("Processing…")
            bitmap = prepare_for_print(
                raw,
                width_px=self.cfg.print.width_px,
                dither=self.cfg.print.dither,
                gamma=self.cfg.print.gamma,
                contrast=self.cfg.print.contrast,
            )
            from booth.config import ROOT

            preview_path = save_preview(bitmap, ROOT / "output" / "last_preview.png")
            self.root.after(0, lambda: self._set_preview(preview_path))

            self._set_status("Printing…")
            saved = print_image(bitmap, self.cfg.print, self.cfg.printer)
            if saved:
                self._set_status(f"Saved (dry run): {saved.name}")
            else:
                self._set_status("Done!")
        finally:
            self.busy = False
            self.root.after(0, lambda: self.shoot_btn.config(state="normal"))

    def _set_status(self, text: str) -> None:
        self.root.after(0, lambda: self.status.config(text=text))

    def _fail(self, text: str) -> None:
        self.root.after(0, lambda: messagebox.showerror("Photobooth", text))
        self._set_status(text)

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    BoothApp(load()).run()


if __name__ == "__main__":
    main()
