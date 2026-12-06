"""
Кликер: режим ЛКМ→ПКМ или обычный кликер (ЛКМ/ПКМ).
Настраиваемые задержки и горячая клавиша вкл/выкл.
"""

from __future__ import annotations

import json
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from pynput import keyboard
from pynput.keyboard import GlobalHotKeys, Key, KeyCode
from pynput.mouse import Button, Controller


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


CONFIG_PATH = app_dir() / "clicker_config.json"

SPECIAL_KEYS = {
    Key.f1: ("F1", "<f1>"),
    Key.f2: ("F2", "<f2>"),
    Key.f3: ("F3", "<f3>"),
    Key.f4: ("F4", "<f4>"),
    Key.f5: ("F5", "<f5>"),
    Key.f6: ("F6", "<f6>"),
    Key.f7: ("F7", "<f7>"),
    Key.f8: ("F8", "<f8>"),
    Key.f9: ("F9", "<f9>"),
    Key.f10: ("F10", "<f10>"),
    Key.f11: ("F11", "<f11>"),
    Key.f12: ("F12", "<f12>"),
    Key.insert: ("Insert", "<insert>"),
    Key.delete: ("Delete", "<delete>"),
    Key.home: ("Home", "<home>"),
    Key.end: ("End", "<end>"),
    Key.page_up: ("Page Up", "<page_up>"),
    Key.page_down: ("Page Down", "<page_down>"),
    Key.pause: ("Pause", "<pause>"),
    Key.scroll_lock: ("Scroll Lock", "<scroll_lock>"),
    Key.print_screen: ("Print Screen", "<print_screen>"),
}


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
        self._recording = False
        self._record_listener: keyboard.Listener | None = None
        self._pressed_mods: set[str] = set()

        # dual = ЛКМ→ПКМ, single = обычный кликер
        self.mode = tk.StringVar(value="dual")
        self.lkm_delay = tk.StringVar(value="100")
        self.pcm_delay = tk.StringVar(value="100")
        self.both_delay = tk.StringVar(value="100")
        self.single_button = tk.StringVar(value="left")
        self.single_delay = tk.StringVar(value="100")
        self.status_var = tk.StringVar(value="Выключено")
        self.hotkey_display = tk.StringVar(value="F6")
        self.hotkey_pynput = "<f6>"
        self._pending_display = "F6"
        self._pending_pynput = "<f6>"
        self.hotkey_hint = tk.StringVar(value="F6 — вкл/выкл кликер")
        self.record_status = tk.StringVar(value="Нажмите «Записать», затем клавишу")

        self._load_config()
        self._pending_display = self.hotkey_display.get()
        self._pending_pynput = self.hotkey_pynput
        self._build_ui()
        self._apply_mode_ui()
        self._start_hotkeys()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _load_config(self) -> None:
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if data.get("mode") in ("dual", "single"):
            self.mode.set(data["mode"])
        if "lkm_delay" in data:
            self.lkm_delay.set(str(data["lkm_delay"]))
        if "pcm_delay" in data:
            self.pcm_delay.set(str(data["pcm_delay"]))
        if self.lkm_delay.get() == self.pcm_delay.get():
            self.both_delay.set(self.lkm_delay.get())
        if data.get("single_button") in ("left", "right"):
            self.single_button.set(data["single_button"])
        if "single_delay" in data:
            self.single_delay.set(str(data["single_delay"]))
        if data.get("hotkey_display") and data.get("hotkey_pynput"):
            self.hotkey_display.set(data["hotkey_display"])
            self.hotkey_pynput = data["hotkey_pynput"]
            self.hotkey_hint.set(f"{self.hotkey_display.get()} — вкл/выкл кликер")

    def _save_config(self) -> None:
        data = {
            "mode": self.mode.get(),
            "lkm_delay": self.lkm_delay.get(),
            "pcm_delay": self.pcm_delay.get(),
            "single_button": self.single_button.get(),
            "single_delay": self.single_delay.get(),
            "hotkey_display": self.hotkey_display.get(),
            "hotkey_pynput": self.hotkey_pynput,
        }
        try:
            CONFIG_PATH.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _build_ui(self) -> None:
        notebook = ttk.Notebook(self.root)
        notebook.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        main_tab = ttk.Frame(notebook, padding=12)
        hotkey_tab = ttk.Frame(notebook, padding=12)
        notebook.add(main_tab, text="Основное")
        notebook.add(hotkey_tab, text="Горячие клавиши")

        self._build_main_tab(main_tab)
        self._build_hotkey_tab(hotkey_tab)

    def _build_main_tab(self, frame: ttk.Frame) -> None:
        pad = {"padx": 8, "pady": 5}

        mode_box = ttk.LabelFrame(frame, text="Режим", padding=8)
        mode_box.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Radiobutton(
            mode_box,
            text="ЛКМ → ПКМ",
            value="dual",
            variable=self.mode,
            command=self._on_mode_change,
        ).pack(side="left", padx=(0, 16))
        ttk.Radiobutton(
            mode_box,
            text="Обычный кликер",
            value="single",
            variable=self.mode,
            command=self._on_mode_change,
        ).pack(side="left")

        self.dual_frame = ttk.Frame(frame)
        self.dual_frame.grid(row=1, column=0, columnspan=2, sticky="ew")

        ttk.Label(self.dual_frame, text="Задержка после ЛКМ (мс):").grid(
            row=0, column=0, sticky="w", **pad
        )
        ttk.Entry(self.dual_frame, textvariable=self.lkm_delay, width=10).grid(
            row=0, column=1, sticky="e", **pad
        )

        ttk.Label(self.dual_frame, text="Задержка после ПКМ (мс):").grid(
            row=1, column=0, sticky="w", **pad
        )
        ttk.Entry(self.dual_frame, textvariable=self.pcm_delay, width=10).grid(
            row=1, column=1, sticky="e", **pad
        )

        ttk.Separator(self.dual_frame).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=8
        )

        ttk.Label(self.dual_frame, text="Общая задержка ЛКМ+ПКМ (мс):").grid(
            row=3, column=0, sticky="w", **pad
        )
        both_row = ttk.Frame(self.dual_frame)
        both_row.grid(row=3, column=1, sticky="e", **pad)
        ttk.Entry(both_row, textvariable=self.both_delay, width=10).pack(side="left")
        ttk.Button(
            both_row, text="Применить", command=self._apply_both_delay, width=10
        ).pack(side="left", padx=(6, 0))

        ttk.Label(
            self.dual_frame,
            text="«Применить» задаёт одинаковую скорость для обеих клавиш",
            foreground="#555",
        ).grid(row=4, column=0, columnspan=2, sticky="w", padx=8, pady=(0, 6))

        self.single_frame = ttk.Frame(frame)
        self.single_frame.grid(row=1, column=0, columnspan=2, sticky="ew")

        ttk.Label(self.single_frame, text="Кнопка мыши:").grid(
            row=0, column=0, sticky="w", **pad
        )
        btn_row = ttk.Frame(self.single_frame)
        btn_row.grid(row=0, column=1, sticky="e", **pad)
        ttk.Radiobutton(
            btn_row, text="ЛКМ", value="left", variable=self.single_button
        ).pack(side="left", padx=(0, 12))
        ttk.Radiobutton(
            btn_row, text="ПКМ", value="right", variable=self.single_button
        ).pack(side="left")

        ttk.Label(self.single_frame, text="Скорость клика (мс):").grid(
            row=1, column=0, sticky="w", **pad
        )
        ttk.Entry(self.single_frame, textvariable=self.single_delay, width=10).grid(
            row=1, column=1, sticky="e", **pad
        )

        ttk.Label(
            self.single_frame,
            text="Интервал между повторными нажатиями выбранной кнопки",
            foreground="#555",
        ).grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=(0, 6))

        controls = ttk.Frame(frame)
        controls.grid(row=2, column=0, columnspan=2, sticky="ew")

        ttk.Label(
            controls, textvariable=self.status_var, font=("Segoe UI", 11, "bold")
        ).grid(row=0, column=0, columnspan=2, **pad)

        self.toggle_btn = ttk.Button(controls, text="Старт", command=self.toggle)
        self.toggle_btn.grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(8, 4)
        )
        self._update_toggle_label()

        ttk.Label(controls, textvariable=self.hotkey_hint, foreground="#555").grid(
            row=2, column=0, columnspan=2, pady=(0, 4)
        )

    def _build_hotkey_tab(self, frame: ttk.Frame) -> None:
        pad = {"padx": 8, "pady": 6}

        ttk.Label(frame, text="Текущая клавиша вкл/выкл:").grid(
            row=0, column=0, sticky="w", **pad
        )
        ttk.Label(
            frame,
            textvariable=self.hotkey_display,
            font=("Segoe UI", 12, "bold"),
        ).grid(row=0, column=1, sticky="e", **pad)

        ttk.Label(frame, textvariable=self.record_status, foreground="#555").grid(
            row=1, column=0, columnspan=2, sticky="w", padx=8, pady=(4, 10)
        )

        btn_row = ttk.Frame(frame)
        btn_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=4)
        self.record_btn = ttk.Button(
            btn_row, text="Записать клавишу", command=self._start_record
        )
        self.record_btn.pack(side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(btn_row, text="Сбросить (F6)", command=self._reset_hotkey).pack(
            side="left", expand=True, fill="x", padx=(4, 0)
        )

        ttk.Button(frame, text="Применить", command=self._apply_hotkey).grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=8, pady=(12, 4)
        )

        ttk.Label(
            frame,
            text="Можно использовать F1–F12 или сочетания с Ctrl / Alt / Shift.\n"
            "После записи нажмите «Применить».\n"
            "Хоткей одинаковый для обоих режимов кликера.",
            foreground="#555",
            justify="left",
        ).grid(row=4, column=0, columnspan=2, sticky="w", padx=8, pady=(8, 4))

    def _on_mode_change(self) -> None:
        if self.running:
            self.stop()
        self._apply_mode_ui()
        self._save_config()

    def _apply_mode_ui(self) -> None:
        if self.mode.get() == "single":
            self.dual_frame.grid_remove()
            self.single_frame.grid()
        else:
            self.single_frame.grid_remove()
            self.dual_frame.grid()

    def _apply_both_delay(self) -> None:
        value = self._parse_delay(self.both_delay.get(), "Общая задержка")
        if value is None:
            return
        text = str(value)
        self.lkm_delay.set(text)
        self.pcm_delay.set(text)
        self.both_delay.set(text)
        self._save_config()

    def _update_toggle_label(self) -> None:
        key = self.hotkey_display.get()
        if self.running:
            self.toggle_btn.config(text=f"Стоп ({key})")
        else:
            self.toggle_btn.config(text=f"Старт ({key})")

    def _parse_delay(self, value: str, name: str) -> int | None:
        try:
            ms = int(value.strip())
            if ms < 0:
                raise ValueError
            return ms
        except ValueError:
            messagebox.showerror("Ошибка", f"{name}: введите целое число ≥ 0")
            return None

    def _dual_click_loop(self, lkm_ms: int, pcm_ms: int) -> None:
        while not self._stop_event.is_set():
            self.mouse.click(Button.left)
            if self._stop_event.wait(lkm_ms / 1000.0):
                break
            self.mouse.click(Button.right)
            if self._stop_event.wait(pcm_ms / 1000.0):
                break

    def _single_click_loop(self, button: Button, delay_ms: int) -> None:
        while not self._stop_event.is_set():
            self.mouse.click(button)
            if self._stop_event.wait(delay_ms / 1000.0):
                break

    def toggle(self) -> None:
        if self.running:
            self.stop()
        else:
            self.start()

    def start(self) -> None:
        if self.running:
            return

        if self.mode.get() == "single":
            delay = self._parse_delay(self.single_delay.get(), "Скорость клика")
            if delay is None:
                return
            button = (
                Button.left if self.single_button.get() == "left" else Button.right
            )
            target = self._single_click_loop
            args: tuple = (button, delay)
        else:
            lkm = self._parse_delay(self.lkm_delay.get(), "Задержка после ЛКМ")
            pcm = self._parse_delay(self.pcm_delay.get(), "Задержка после ПКМ")
            if lkm is None or pcm is None:
                return
            target = self._dual_click_loop
            args = (lkm, pcm)

        self._stop_event.clear()
        self.running = True
        self.status_var.set("Включено")
        self._update_toggle_label()
        self._click_thread = threading.Thread(target=target, args=args, daemon=True)
        self._click_thread.start()
        self._save_config()

    def stop(self) -> None:
        if not self.running:
            return
        self._stop_event.set()
        self.running = False
        self.status_var.set("Выключено")
        self._update_toggle_label()

    def _stop_hotkeys(self) -> None:
        if self._hotkeys is not None:
            try:
                self._hotkeys.stop()
            except Exception:
                pass
            self._hotkeys = None

    def _start_hotkeys(self) -> None:
        self._stop_hotkeys()
        mapping = {self.hotkey_pynput: self._on_hotkey}
        try:
            self._hotkeys = GlobalHotKeys(mapping)
            self._hotkeys.start()
        except Exception as exc:
            messagebox.showerror(
                "Горячая клавиша",
                f"Не удалось назначить «{self.hotkey_display.get()}»:\n{exc}\n"
                "Сброшено на F6.",
            )
            self.hotkey_display.set("F6")
            self.hotkey_pynput = "<f6>"
            self.hotkey_hint.set("F6 — вкл/выкл кликер")
            self._hotkeys = GlobalHotKeys({"<f6>": self._on_hotkey})
            self._hotkeys.start()
        self._update_toggle_label()

    def _on_hotkey(self) -> None:
        if self._recording:
            return
        self.root.after(0, self.toggle)

    def _mod_name(self, key: Key | KeyCode) -> str | None:
        if key in (Key.ctrl, Key.ctrl_l, Key.ctrl_r):
            return "ctrl"
        if key in (Key.alt, Key.alt_l, Key.alt_r, Key.alt_gr):
            return "alt"
        if key in (Key.shift, Key.shift_l, Key.shift_r):
            return "shift"
        return None

    def _format_combo(self, mods: set[str], key: Key | KeyCode) -> tuple[str, str] | None:
        ordered = [m for m in ("ctrl", "alt", "shift") if m in mods]
        display_mods = [m.capitalize() for m in ordered]
        pynput_mods = [f"<{m}>" for m in ordered]

        if isinstance(key, Key) and key in SPECIAL_KEYS:
            label, code = SPECIAL_KEYS[key]
            display = "+".join([*display_mods, label])
            hotkey = "+".join([*pynput_mods, code])
            return display, hotkey

        if isinstance(key, KeyCode) and key.char:
            ch = key.char.lower()
            if ch.isprintable() and not ch.isspace():
                display = "+".join([*display_mods, ch.upper()])
                hotkey = "+".join([*pynput_mods, ch])
                return display, hotkey
        return None

    def _start_record(self) -> None:
        if self._recording:
            return
        if self.running:
            self.stop()
        self._stop_hotkeys()
        self._recording = True
        self._pressed_mods.clear()
        self.record_status.set("Ожидание клавиши…")
        self.record_btn.config(state="disabled")

        def on_press(key: Key | KeyCode):
            mod = self._mod_name(key)
            if mod:
                self._pressed_mods.add(mod)
                return None
            combo = self._format_combo(set(self._pressed_mods), key)
            if combo is None:
                self.root.after(
                    0,
                    lambda: self.record_status.set(
                        "Эта клавиша не поддерживается, попробуйте другую"
                    ),
                )
                return None
            display, hotkey = combo
            self.root.after(0, lambda: self._finish_record(display, hotkey))
            return False

        def on_release(key: Key | KeyCode) -> None:
            mod = self._mod_name(key)
            if mod:
                self._pressed_mods.discard(mod)

        self._record_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        self._record_listener.start()

    def _finish_record(self, display: str, hotkey: str) -> None:
        self._recording = False
        if self._record_listener is not None:
            try:
                self._record_listener.stop()
            except Exception:
                pass
            self._record_listener = None
        self._pending_display = display
        self._pending_pynput = hotkey
        self.record_status.set(
            f"Записано: {display} (сейчас активно: {self.hotkey_display.get()}). "
            "Нажмите «Применить»."
        )
        self.record_btn.config(state="normal")
        self._start_hotkeys()

    def _apply_hotkey(self) -> None:
        if self._recording:
            messagebox.showinfo("Запись", "Сначала завершите запись клавиши.")
            return
        self.hotkey_pynput = self._pending_pynput
        self.hotkey_display.set(self._pending_display)
        self.hotkey_hint.set(f"{self.hotkey_display.get()} — вкл/выкл кликер")
        self._start_hotkeys()
        self._save_config()
        self.record_status.set(f"Активно: {self.hotkey_display.get()}")
        messagebox.showinfo("Готово", f"Горячая клавиша: {self.hotkey_display.get()}")

    def _reset_hotkey(self) -> None:
        if self._recording:
            self._recording = False
            if self._record_listener is not None:
                try:
                    self._record_listener.stop()
                except Exception:
                    pass
                self._record_listener = None
            self.record_btn.config(state="normal")
            self._start_hotkeys()
        self._pending_display = "F6"
        self._pending_pynput = "<f6>"
        self.record_status.set(
            f"Будет сброшено на F6 (сейчас активно: {self.hotkey_display.get()}). "
            "Нажмите «Применить»."
        )

    def _on_close(self) -> None:
        self.stop()
        self._recording = False
        if self._record_listener is not None:
            try:
                self._record_listener.stop()
            except Exception:
                pass
        self._stop_hotkeys()
        self._save_config()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    ClickerApp().run()
