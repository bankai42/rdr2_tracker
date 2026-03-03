# -*- coding: utf-8 -*-
"""
RDR2 Collectibles Tracker — отслеживание прогресса по коллекциям в Red Dead Redemption 2.
Вкладки: растения, карточки сигарет, кости динозавров и др. (настраиваются через tabs.json).
"""

import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont

# Пути к файлам (относительно папки проекта)
APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(APP_DIR, "config")
DATA_DIR = os.path.join(APP_DIR, "data")

TABS_FILE = os.path.join(CONFIG_DIR, "tabs.json")
PROGRESS_FILE = os.path.join(APP_DIR, "progress.json")


def _item_id(item):
    """Возвращает id элемента (англ. название) для сохранения прогресса."""
    return item["en"] if isinstance(item, dict) else item


def _item_label(item):
    """Возвращает строку для отображения: английское и русское название."""
    if isinstance(item, dict):
        return f"{item['en']} — {item['ru']}"
    return item


def _normalize_categories(data):
    """Преобразует данные в формат {category: [{en, ru}, ...]}."""
    result = {}
    for cat, items in data.get("categories", {}).items():
        result[cat] = [
            p if isinstance(p, dict) else {"en": p, "ru": p}
            for p in items
        ]
    return result


def load_tabs_config():
    """Загружает конфиг вкладок из tabs.json. Если файла нет — одна вкладка «Растения»."""
    default = [{"id": "plants", "title": "Растения и травы", "data_file": "data/plants.json"}]
    try:
        with open(TABS_FILE, "r", encoding="utf-8") as f:
            tabs = json.load(f)
        return tabs if isinstance(tabs, list) and tabs else default
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return default


def load_collectibles_data(data_file):
    """Загружает данные коллекции из JSON (формат как plants.json)."""
    path = os.path.join(APP_DIR, data_file)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return _normalize_categories(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return {}  # пустая вкладка при отсутствии файла


def load_progress_all():
    """
    Загружает прогресс по всем типам коллекций.
    Поддерживает старый формат (просто список) — тогда это прогресс по "plants".
    """
    try:
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, list):
            return {"plants": set(raw)}
        return {k: set(v) for k, v in raw.items()}
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return {}


def save_progress_all(progress_by_tab: dict):
    """Сохраняет прогресс: {tab_id: [id1, id2, ...], ...}."""
    out = {tab_id: sorted(ids) for tab_id, ids in progress_by_tab.items()}
    try:
        with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
    except IOError as e:
        messagebox.showwarning("Внимание", f"Не удалось сохранить прогресс:\n{e}")


class HerbTrackerApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("RDR2 — Коллекции")
        self.root.minsize(420, 400)
        self.root.geometry("500x600")

        self.tabs_config = load_tabs_config()
        self.progress = load_progress_all()
        self.data_by_tab = {}   # tab_id -> {category: [{en, ru}, ...]}
        self.check_vars_by_tab = {}  # tab_id -> {item_id: BooleanVar}
        self.frames_by_tab = {}  # tab_id -> (frame_content, canvas, label_progress)

        self._load_all_data()
        self._build_ui()
        self._load_state_into_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _load_all_data(self):
        for tab in self.tabs_config:
            tab_id = tab["id"]
            data_file = tab.get("data_file", f"{tab_id}.json")
            self.data_by_tab[tab_id] = load_collectibles_data(data_file)
            if tab_id not in self.progress:
                self.progress[tab_id] = set()
            self.check_vars_by_tab[tab_id] = {}

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        title_font = tkfont.Font(size=14, weight="bold")
        ttk.Label(main, text="Red Dead Redemption 2 — Коллекции", font=title_font).pack(anchor=tk.W)

        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        for tab in self.tabs_config:
            tab_id = tab["id"]
            title = tab.get("title", tab_id)
            tab_frame = ttk.Frame(self.notebook, padding=5)
            self.notebook.add(tab_frame, text=title)

            label_progress = ttk.Label(tab_frame, text="Собрано: 0 / 0")
            label_progress.pack(anchor=tk.W, pady=(0, 4))

            canvas = tk.Canvas(tab_frame, highlightthickness=0)
            scrollbar = ttk.Scrollbar(tab_frame)
            frame_content = ttk.Frame(canvas)
            frame_content.bind(
                "<Configure>",
                lambda e, c=canvas: c.configure(scrollregion=c.bbox("all"))
            )
            canvas.create_window((0, 0), window=frame_content, anchor=tk.NW)
            canvas.configure(yscrollcommand=scrollbar.set)
            scrollbar.configure(command=canvas.yview)

            def _on_mousewheel(event, c=canvas):
                c.yview_scroll(int(-1 * (event.delta / 120)), "units")

            canvas.bind("<Enter>", lambda e, c=canvas: c.bind_all("<MouseWheel>", lambda ev: _on_mousewheel(ev)))
            canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

            canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            self.frames_by_tab[tab_id] = (frame_content, canvas, label_progress)
            self._fill_tab(tab_id)

        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(btn_frame, text="Сбросить прогресс (текущая вкладка)", command=self._reset_current_tab).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(btn_frame, text="Сохранить", command=self._save_now).pack(side=tk.LEFT)

    def _fill_tab(self, tab_id: str):
        frame_content, _, label_progress = self.frames_by_tab[tab_id]
        data = self.data_by_tab.get(tab_id, {})
        collected = self.progress.get(tab_id, set())
        check_vars = self.check_vars_by_tab[tab_id]

        for category_name, items in data.items():
            cat_frame = ttk.LabelFrame(frame_content, text=category_name, padding=5)
            cat_frame.pack(fill=tk.X, pady=(0, 8))
            for item in items:
                iid = _item_id(item)
                label = _item_label(item)
                var = tk.BooleanVar(value=iid in collected)
                check_vars[iid] = var
                cb = ttk.Checkbutton(
                    cat_frame,
                    text=label,
                    variable=var,
                    command=lambda pid=iid, tid=tab_id: self._on_toggle(tid, pid)
                )
                cb.pack(anchor=tk.W)

        total = sum(len(p) for p in data.values())
        n = len(collected)
        label_progress.config(text=f"Собрано: {n} / {total}")

    def _load_state_into_ui(self):
        for tab_id in self.check_vars_by_tab:
            collected = self.progress.get(tab_id, set())
            for pid, var in self.check_vars_by_tab[tab_id].items():
                var.set(pid in collected)
            self._update_tab_progress_label(tab_id)

    def _update_tab_progress_label(self, tab_id: str):
        _, _, label_progress = self.frames_by_tab[tab_id]
        data = self.data_by_tab.get(tab_id, {})
        collected = self.progress.get(tab_id, set())
        total = sum(len(p) for p in data.values())
        n = len(collected)
        label_progress.config(text=f"Собрано: {n} / {total}")

    def _on_toggle(self, tab_id: str, item_id: str):
        check_vars = self.check_vars_by_tab[tab_id]
        if check_vars[item_id].get():
            self.progress.setdefault(tab_id, set()).add(item_id)
        else:
            self.progress.setdefault(tab_id, set()).discard(item_id)
        save_progress_all(self._progress_to_save())
        self._update_tab_progress_label(tab_id)

    def _progress_to_save(self):
        return {tid: self.progress.get(tid, set()) for tid in self.data_by_tab}

    def _get_current_tab_id(self):
        idx = self.notebook.index(self.notebook.select())
        tab = self.tabs_config[idx]
        return tab["id"]

    def _save_now(self):
        for tab_id in self.check_vars_by_tab:
            self.progress[tab_id] = {
                pid for pid, var in self.check_vars_by_tab[tab_id].items() if var.get()
            }
        save_progress_all(self._progress_to_save())
        for tab_id in self.frames_by_tab:
            self._update_tab_progress_label(tab_id)
        messagebox.showinfo("Сохранено", "Прогресс сохранён.")

    def _reset_current_tab(self):
        tab_id = self._get_current_tab_id()
        if not messagebox.askyesno("Сброс", f"Сбросить прогресс по вкладке «{tab_id}»? Все галочки в этой вкладке будут сняты."):
            return
        self.progress[tab_id] = set()
        for var in self.check_vars_by_tab[tab_id].values():
            var.set(False)
        save_progress_all(self._progress_to_save())
        self._update_tab_progress_label(tab_id)
        messagebox.showinfo("Готово", "Прогресс по вкладке сброшен.")

    def _on_closing(self):
        for tab_id in self.check_vars_by_tab:
            self.progress[tab_id] = {
                pid for pid, var in self.check_vars_by_tab[tab_id].items() if var.get()
            }
        save_progress_all(self._progress_to_save())
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    HerbTrackerApp().run()
