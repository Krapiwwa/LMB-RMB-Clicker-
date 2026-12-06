"""
Простой кликер: ЛКМ → ПКМ с настройкой задержек.
Переключение: F6 или кнопка в окне.
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk

from pynput.keyboard import GlobalHotKeys
from pynput.mouse import Button, Controller


class ClickerApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("LCM / PCM Clicker")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)

        self.mouse = Controller()
        self.running = False
        self._stop_event = threading.Event()
        self._click_thread: threading.Thread | None = None
        self._hotkeys: GlobalHotKeys | None = None

        self._build_ui()
        self._start_hotkeys()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 6}
        frame = ttk.Frame(self.root, padding=14)
        frame.grid(row=0, column=0, sticky="nsew")

        ttk.Label(frame, text="Задержка после ЛКМ (мс):").grid(
            row=0, column=0, sticky="w", **pad
        )
        self.lkm_delay = tk.StringVar(value="100")
        ttk.Entry(frame, textvariable=self.lkm_delay, width=10).grid(
            row=0, column=1, sticky="e", **pad
        )

        ttk.Label(frame, text="Задержка после ПКМ (мс):").grid(
            row=1, column=0, sticky="w", **pad
        )
        self.pcm_delay = tk.StringVar(value="100")
        ttk.Entry(frame, textvariable=self.pcm_delay, width=10).grid(
            row=1, column=1, sticky="e", **pad
        )

        self.status_var = tk.StringVar(value="Выключено")
        ttk.Label(
            frame, textvariable=self.status_var, font=("Segoe UI", 11, "bold")
        ).grid(row=2, column=0, columnspan=2, **pad)

        self.toggle_btn = ttk.Button(frame, text="Старт (F6)", command=self.toggle)
        self.toggle_btn.grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 4)
        )

        ttk.Label(frame, text="F6 — вкл/выкл кликер", foreground="#555").grid(
            row=4, column=0, columnspan=2, pady=(0, 8)
        )

    def _parse_delay(self, value: str, name: str) -> int | None:
        try:
            ms = int(value.strip())
            if ms < 0:
                raise ValueError
            return ms
        except ValueError:
            messagebox.showerror("Ошибка", f"{name}: введите целое число ≥ 0")
            return None

    def _click_loop(self, lkm_ms: int, pcm_ms: int) -> None:
        while not self._stop_event.is_set():
            self.mouse.click(Button.left)
            if self._stop_event.wait(lkm_ms / 1000.0):
                break
            self.mouse.click(Button.right)
            if self._stop_event.wait(pcm_ms / 1000.0):
                break

    def toggle(self) -> None:
        if self.running:
            self.stop()
        else:
            self.start()

    def start(self) -> None:
        if self.running:
            return

        lkm = self._parse_delay(self.lkm_delay.get(), "Задержка после ЛКМ")
        pcm = self._parse_delay(self.pcm_delay.get(), "Задержка после ПКМ")
        if lkm is None or pcm is None:
            return

        self._stop_event.clear()
        self.running = True
        self.status_var.set("Включено")
        self.toggle_btn.config(text="Стоп (F6)")
        self._click_thread = threading.Thread(
            target=self._click_loop,
            args=(lkm, pcm),
            daemon=True,
        )
        self._click_thread.start()

    def stop(self) -> None:
        if not self.running:
            return
        self._stop_event.set()
        self.running = False
        self.status_var.set("Выключено")
        self.toggle_btn.config(text="Старт (F6)")

    def _start_hotkeys(self) -> None:
        self._hotkeys = GlobalHotKeys({"<f6>": self._on_f6})
        self._hotkeys.start()

    def _on_f6(self) -> None:
        self.root.after(0, self.toggle)

    def _on_close(self) -> None:
        self.stop()
        if self._hotkeys is not None:
            self._hotkeys.stop()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    ClickerApp().run()
