"""
Мастер установки LCM / PCM Clicker.
Шаги: приветствие → выбор папки → установка → готово (ярлык на рабочий стол).
"""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


APP_NAME = "LCM / PCM Clicker"
# Имя для папок/ярлыков: "/" в Windows — разделитель пути
SAFE_NAME = "LCM PCM Clicker"
APP_EXE = "LCM_PCM_Clicker.exe"
DEFAULT_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "LCM_PCM_Clicker"
CREATE_NO_WINDOW = 0x08000000


def resource_path(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def get_desktop_dir() -> Path:
    buf = ctypes.create_unicode_buffer(260)
    # CSIDL_DESKTOPDIRECTORY = 0x10
    hr = ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)
    if hr == 0 and buf.value:
        return Path(buf.value)
    return Path.home() / "Desktop"


def _ps_quote(value: str) -> str:
    """Экранирование строки для одинарных кавычек PowerShell."""
    return "'" + value.replace("'", "''") + "'"


def create_shortcut(target: Path, shortcut_path: Path, working_dir: Path) -> None:
    """Создаёт .lnk через PowerShell (без доп. зависимостей)."""
    shortcut_path.parent.mkdir(parents=True, exist_ok=True)
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut({_ps_quote(str(shortcut_path))}); "
        f"$s.TargetPath = {_ps_quote(str(target))}; "
        f"$s.WorkingDirectory = {_ps_quote(str(working_dir))}; "
        f"$s.Description = {_ps_quote(APP_NAME)}; "
        "$s.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
        check=True,
        creationflags=CREATE_NO_WINDOW,
    )


class InstallerApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(f"Установка — {APP_NAME}")
        self.root.resizable(False, False)
        self.root.geometry("520x360")

        self.install_dir = tk.StringVar(value=str(DEFAULT_DIR))
        self.desktop_shortcut = tk.BooleanVar(value=True)
        self.step = 0
        self._installed_exe: Path | None = None

        self._build_chrome()
        self._show_step(0)

    def _build_chrome(self) -> None:
        header = ttk.Frame(self.root, padding=(16, 12))
        header.pack(fill="x")
        ttk.Label(header, text=APP_NAME, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        self.subtitle = ttk.Label(header, text="", foreground="#555")
        self.subtitle.pack(anchor="w", pady=(2, 0))

        ttk.Separator(self.root).pack(fill="x")

        self.body = ttk.Frame(self.root, padding=16)
        self.body.pack(fill="both", expand=True)

        ttk.Separator(self.root).pack(fill="x")

        nav = ttk.Frame(self.root, padding=(16, 10))
        nav.pack(fill="x")
        self.back_btn = ttk.Button(nav, text="< Назад", command=self._back, width=12)
        self.back_btn.pack(side="left")
        self.next_btn = ttk.Button(nav, text="Далее >", command=self._next, width=12)
        self.next_btn.pack(side="right")
        self.cancel_btn = ttk.Button(nav, text="Отмена", command=self._cancel, width=12)
        self.cancel_btn.pack(side="right", padx=(0, 8))

    def _clear_body(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()

    def _show_step(self, step: int) -> None:
        self.step = step
        self._clear_body()
        pages = (
            self._page_welcome,
            self._page_directory,
            self._page_installing,
            self._page_finish,
        )
        pages[step]()
        self.back_btn.config(state="normal" if step in (1,) else "disabled")
        if step == 0:
            self.next_btn.config(text="Далее >", state="normal")
            self.cancel_btn.config(state="normal")
        elif step == 1:
            self.next_btn.config(text="Установить", state="normal")
            self.cancel_btn.config(state="normal")
        elif step == 2:
            self.next_btn.config(text="Установить", state="disabled")
            self.cancel_btn.config(state="disabled")
        else:
            self.next_btn.config(text="Готово", state="normal")
            self.cancel_btn.config(state="disabled")
            self.back_btn.config(state="disabled")

    def _page_welcome(self) -> None:
        self.subtitle.config(text="Мастер установки")
        ttk.Label(
            self.body,
            text=(
                f"Добро пожаловать в мастер установки {APP_NAME}.\n\n"
                "Программа будет скопирована в выбранную папку.\n"
                "В конце можно добавить ярлык на рабочий стол.\n\n"
                "Нажмите «Далее», чтобы продолжить."
            ),
            wraplength=470,
            justify="left",
        ).pack(anchor="nw")

    def _page_directory(self) -> None:
        self.subtitle.config(text="Выбор папки установки")
        ttk.Label(
            self.body,
            text="Укажите папку, куда установить программу:",
        ).pack(anchor="w")

        row = ttk.Frame(self.body)
        row.pack(fill="x", pady=(12, 8))
        entry = ttk.Entry(row, textvariable=self.install_dir)
        entry.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Обзор...", command=self._browse, width=10).pack(
            side="left", padx=(8, 0)
        )

        ttk.Label(
            self.body,
            text=f"Будет установлен файл: {APP_EXE}",
            foreground="#555",
        ).pack(anchor="w", pady=(8, 0))

    def _page_installing(self) -> None:
        self.subtitle.config(text="Установка")
        ttk.Label(self.body, text="Идёт установка, подождите…").pack(anchor="w")
        self.progress = ttk.Progressbar(self.body, mode="indeterminate", length=470)
        self.progress.pack(pady=24)
        self.status_label = ttk.Label(self.body, text="")
        self.status_label.pack(anchor="w")
        self.progress.start(12)
        self.root.after(100, self._do_install)

    def _page_finish(self) -> None:
        self.subtitle.config(text="Установка завершена")
        ttk.Label(
            self.body,
            text=(
                f"{APP_NAME} успешно установлен.\n\n"
                f"Папка: {self.install_dir.get()}"
            ),
            wraplength=470,
            justify="left",
        ).pack(anchor="nw")

        ttk.Checkbutton(
            self.body,
            text="Добавить ярлык на рабочий стол",
            variable=self.desktop_shortcut,
        ).pack(anchor="w", pady=(20, 0))

        ttk.Label(
            self.body,
            text="Нажмите «Готово», чтобы закрыть мастер.",
            foreground="#555",
        ).pack(anchor="w", pady=(16, 0))

    def _browse(self) -> None:
        chosen = filedialog.askdirectory(
            title="Папка установки",
            initialdir=self.install_dir.get() or str(Path.home()),
        )
        if chosen:
            self.install_dir.set(chosen)

    def _do_install(self) -> None:
        try:
            src = resource_path(APP_EXE)
            if not src.is_file():
                raise FileNotFoundError(
                    f"Не найден {APP_EXE}. Положите его рядом с установщиком "
                    "или пересоберите Setup."
                )

            dest_dir = Path(self.install_dir.get().strip())
            if not dest_dir.parts:
                raise ValueError("Укажите папку установки.")

            self.status_label.config(text="Создание папки…")
            self.root.update_idletasks()
            dest_dir.mkdir(parents=True, exist_ok=True)

            dest_exe = dest_dir / APP_EXE
            self.status_label.config(text="Копирование файлов…")
            self.root.update_idletasks()
            shutil.copy2(src, dest_exe)
            self._installed_exe = dest_exe

            # Ярлык в меню Пуск (имя без "/" — иначе WinError 3)
            self.status_label.config(text="Создание ярлыков…")
            self.root.update_idletasks()
            try:
                start_menu = (
                    Path(os.environ["APPDATA"])
                    / "Microsoft"
                    / "Windows"
                    / "Start Menu"
                    / "Programs"
                    / SAFE_NAME
                )
                create_shortcut(
                    dest_exe,
                    start_menu / f"{SAFE_NAME}.lnk",
                    dest_dir,
                )
            except Exception:
                # Программа уже скопирована — ярлык не должен ломать установку
                pass

            self.progress.stop()
            self._show_step(3)
        except Exception as exc:
            self.progress.stop()
            messagebox.showerror("Ошибка установки", str(exc))
            self._show_step(1)

    def _back(self) -> None:
        if self.step == 1:
            self._show_step(0)

    def _next(self) -> None:
        if self.step == 0:
            self._show_step(1)
            return
        if self.step == 1:
            path = self.install_dir.get().strip()
            if not path:
                messagebox.showwarning("Папка", "Укажите папку установки.")
                return
            self._show_step(2)
            return
        if self.step == 3:
            self._finish()

    def _finish(self) -> None:
        if self.desktop_shortcut.get() and self._installed_exe is not None:
            try:
                desktop = get_desktop_dir()
                create_shortcut(
                    self._installed_exe,
                    desktop / f"{SAFE_NAME}.lnk",
                    self._installed_exe.parent,
                )
            except Exception as exc:
                messagebox.showwarning(
                    "Ярлык",
                    f"Программа установлена, но ярлык не создан:\n{exc}",
                )
        self.root.destroy()

    def _cancel(self) -> None:
        if messagebox.askyesno("Отмена", "Прервать установку?"):
            self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    InstallerApp().run()
