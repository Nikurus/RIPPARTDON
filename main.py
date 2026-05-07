"""
Movie Library — личная кинотека.
Итоговый проект по курсу Python.
Автор: Донцов Артур Романович.

Решил завернуть всё в класс, чтобы не было кучи глобальных переменных.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime


# Решил сделать тёмную тему с бордовыми кнопками — надоели стандартные серо-белые окна
COLORS = {
    "bg":         "#0A0A0A",   # чёрный фон
    "frame":      "#1A1A1A",   # фон рамок
    "accent":     "#CE7688",   # розовый — главные кнопки
    "wine":       "#804654",   # бордо — обычные кнопки
    "wine_dark":  "#6F3D49",   # тёмное бордо для hover
    "text":       "#C1B48E",   # кремовый — основной текст
    "text_dim":   "#8B7E5C",   # приглушённый

    # Цвета для подсветки строк по рейтингу
    "high": "#3A5A3A",   # >= 7 — зелёноватый
    "mid":  "#5A4A2A",   # 5-7 — желтоватый
    "low":  "#5A2A2A",   # < 5 — красноватый
}

# Список жанров (поменял, добавил Аниме, Артхаус, Биографию, Мюзикл)
GENRES = [
    "Драма", "Комедия", "Боевик", "Триллер",
    "Фантастика", "Аниме", "Артхаус", "Мелодрама",
    "Детектив", "Биография", "Мюзикл",
]

# Свои диапазоны фильтра по году
YEAR_RANGES = [
    "Все",
    "Классика (до 1970)",
    "Золотой век (1970-2000)",
    "Современные (2001-2015)",
    "Новинки (2016+)",
]

DATA_FILE = "movies_data.json"


class MovieLibrary:
    """Главный класс приложения. Тут собрана вся логика и интерфейс."""

    def __init__(self, master):
        self.master = master
        self.movies = []  # тут лежат все фильмы пока программа открыта

        # Собираем интерфейс по частям
        self._setup_window()
        self._build_form()
        self._build_controls()
        self._build_search_and_filters()
        self._build_table()
        self._build_footer()

        # При запуске пробуем подтянуть сохранёнку
        self._try_autoload()

    # ===== Сборка интерфейса =====

    def _setup_window(self):
        """Настраиваем главное окно — размер, цвет, заголовок."""
        self.master.title("Movie Library")
        self.master.geometry("880x720")
        self.master.configure(bg=COLORS["bg"])
        self.master.resizable(False, False)

        tk.Label(
            self.master, text="🎬  МОЯ КИНОТЕКА",
            font=("Georgia", 20, "bold"),
            bg=COLORS["bg"], fg=COLORS["accent"],
        ).pack(pady=(15, 2))

        tk.Label(
            self.master, text="личный архив фильмов",
            font=("Georgia", 10, "italic"),
            bg=COLORS["bg"], fg=COLORS["text_dim"],
        ).pack(pady=(0, 10))

    def _build_form(self):
        """Форма для ввода нового фильма (4 поля и кнопка)."""
        frame = tk.LabelFrame(
            self.master, text=" Новый фильм ",
            bg=COLORS["frame"], fg=COLORS["text"],
            font=("Georgia", 11, "bold"),
            padx=12, pady=12, bd=1,
        )
        frame.pack(fill="x", padx=15, pady=8)

        lbl_kw = dict(bg=COLORS["frame"], fg=COLORS["text"], font=("Georgia", 10))
        ent_kw = dict(
            bg=COLORS["bg"], fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            relief="flat", bd=2, font=("Georgia", 10), width=42,
        )

        tk.Label(frame, text="Название:", **lbl_kw).grid(row=0, column=0, sticky="w", pady=3)
        self.title_entry = tk.Entry(frame, **ent_kw)
        self.title_entry.grid(row=0, column=1, padx=6, pady=3)

        tk.Label(frame, text="Жанр:", **lbl_kw).grid(row=1, column=0, sticky="w", pady=3)
        self.genre_box = ttk.Combobox(frame, values=GENRES, width=40, state="readonly")
        self.genre_box.grid(row=1, column=1, padx=6, pady=3)

        tk.Label(frame, text="Год выпуска:", **lbl_kw).grid(row=2, column=0, sticky="w", pady=3)
        self.year_entry = tk.Entry(frame, **ent_kw)
        self.year_entry.grid(row=2, column=1, padx=6, pady=3)

        tk.Label(frame, text="Рейтинг (0-10):", **lbl_kw).grid(row=3, column=0, sticky="w", pady=3)
        self.rating_entry = tk.Entry(frame, **ent_kw)
        self.rating_entry.grid(row=3, column=1, padx=6, pady=3)

        tk.Button(
            frame, text="➕  Добавить в кинотеку",
            command=self.add_movie,
            bg=COLORS["accent"], fg=COLORS["bg"],
            activebackground=COLORS["wine"], activeforeground=COLORS["text"],
            font=("Georgia", 11, "bold"),
            relief="flat", bd=0, padx=12, pady=6, cursor="hand2",
        ).grid(row=4, column=0, columnspan=2, pady=(10, 4))

    def _build_controls(self):
        """Ряд управляющих кнопок: сохранить, загрузить, удалить, очистить."""
        frame = tk.Frame(self.master, bg=COLORS["bg"])
        frame.pack(fill="x", padx=15, pady=4)

        btn_kw = dict(
            bg=COLORS["wine"], fg=COLORS["text"],
            activebackground=COLORS["wine_dark"], activeforeground=COLORS["text"],
            font=("Georgia", 10), relief="flat", bd=0,
            padx=10, pady=4, cursor="hand2",
        )

        tk.Button(frame, text="💾  Сохранить",         command=self.save_to_json,    **btn_kw).pack(side="left", padx=2)
        tk.Button(frame, text="📂  Загрузить",         command=self.load_from_json,  **btn_kw).pack(side="left", padx=2)
        tk.Button(frame, text="🗑  Удалить выбранный", command=self.delete_selected, **btn_kw).pack(side="left", padx=2)
        tk.Button(frame, text="✖  Очистить всё",       command=self.clear_all,       **btn_kw).pack(side="left", padx=2)

    def _build_search_and_filters(self):
        """Блок поиска по названию + фильтры по жанру и периоду."""
        frame = tk.LabelFrame(
            self.master, text=" Поиск и фильтры ",
            bg=COLORS["frame"], fg=COLORS["text"],
            font=("Georgia", 11, "bold"),
            padx=12, pady=10, bd=1,
        )
        frame.pack(fill="x", padx=15, pady=8)

        lbl_kw = dict(bg=COLORS["frame"], fg=COLORS["text"], font=("Georgia", 10))

        # ФИШКА 1 — поиск по названию (работает на лету пока печатаешь)
        tk.Label(frame, text="🔍 Поиск:", **lbl_kw).grid(row=0, column=0, sticky="w")
        self.search_entry = tk.Entry(
            frame, width=20,
            bg=COLORS["bg"], fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            relief="flat", bd=2, font=("Georgia", 10),
        )
        self.search_entry.grid(row=0, column=1, padx=4)
        # Ловим каждое нажатие — таблица обновится сразу
        self.search_entry.bind("<KeyRelease>", lambda e: self.search_movies())

        tk.Label(frame, text="Жанр:", **lbl_kw).grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.filter_genre = ttk.Combobox(
            frame, values=["Все"] + GENRES, width=14, state="readonly",
        )
        self.filter_genre.set("Все")
        self.filter_genre.grid(row=0, column=3, padx=4)

        tk.Label(frame, text="Период:", **lbl_kw).grid(row=0, column=4, sticky="w", padx=(8, 0))
        self.filter_year = ttk.Combobox(
            frame, values=YEAR_RANGES, width=22, state="readonly",
        )
        self.filter_year.set("Все")
        self.filter_year.grid(row=0, column=5, padx=4)

        btn_kw = dict(
            bg=COLORS["wine"], fg=COLORS["text"],
            activebackground=COLORS["wine_dark"], activeforeground=COLORS["text"],
            font=("Georgia", 10), relief="flat", bd=0,
            padx=8, pady=2, cursor="hand2",
        )
        tk.Button(frame, text="Показать", command=self.apply_filter, **btn_kw).grid(row=0, column=6, padx=(8, 2))
        tk.Button(frame, text="Сброс",    command=self.reset_filter, **btn_kw).grid(row=0, column=7, padx=2)

    def _build_table(self):
        """Таблица фильмов. Строки красятся по рейтингу — это фишка 2."""
        wrap = tk.Frame(self.master, bg=COLORS["bg"])
        wrap.pack(fill="both", expand=True, padx=15, pady=8)

        # Стилизация ttk-таблицы под тёмную тему
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Movies.Treeview",
            background=COLORS["frame"],
            fieldbackground=COLORS["frame"],
            foreground=COLORS["text"],
            rowheight=26,
            font=("Georgia", 10), borderwidth=0,
        )
        style.configure(
            "Movies.Treeview.Heading",
            background=COLORS["wine_dark"],
            foreground=COLORS["text"],
            font=("Georgia", 10, "bold"), relief="flat",
        )
        style.map(
            "Movies.Treeview",
            background=[("selected", COLORS["accent"])],
            foreground=[("selected", COLORS["bg"])],
        )

        cols = ("Название", "Жанр", "Год", "Рейтинг")
        self.tree = ttk.Treeview(
            wrap, columns=cols, show="headings", height=12,
            style="Movies.Treeview",
        )
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=200, anchor="center")
        self.tree.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # Цветовые теги — навешиваются в _refresh_table
        self.tree.tag_configure("high", background=COLORS["high"], foreground=COLORS["text"])
        self.tree.tag_configure("mid",  background=COLORS["mid"],  foreground=COLORS["text"])
        self.tree.tag_configure("low",  background=COLORS["low"],  foreground=COLORS["text"])

    def _build_footer(self):
        """Внизу крутится счётчик — это фишка 3."""
        self.counter_label = tk.Label(
            self.master, text="Всего фильмов: 0",
            bg=COLORS["bg"], fg=COLORS["text_dim"],
            font=("Georgia", 11, "italic"),
        )
        self.counter_label.pack(pady=(0, 10))

    # ===== Работа с JSON =====

    def save_to_json(self):
        """Записываем все фильмы в файл."""
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.movies, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Готово", f"Сохранил {len(self.movies)} фильмов 📁")
        except Exception as err:
            messagebox.showerror("Что-то не так", f"Не удалось сохранить:\n{err}")

    def load_from_json(self):
        """Подгружаем фильмы из файла."""
        if not os.path.exists(DATA_FILE):
            messagebox.showinfo("Хм", "Файла пока нет — сначала сохрани что-нибудь")
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                self.movies = json.load(f)
            self._refresh_table(self.movies)
            messagebox.showinfo("Готово", f"Подгрузил {len(self.movies)} фильмов 🎬")
        except Exception as err:
            messagebox.showerror("Что-то не так", f"Файл не читается:\n{err}")

    def _try_autoload(self):
        """При старте смотрим, есть ли уже сохранёнка. Если есть — тихо подгружаем."""
        if not os.path.exists(DATA_FILE):
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                self.movies = json.load(f)
            self._refresh_table(self.movies)
        except Exception:
            # если файл сломан — ну и ладно, просто начнём с пустого
            pass

    # ===== Валидация =====

    def _validate(self, title, genre, year_str, rating_str):
        """Проверяем что юзер нормально заполнил форму.
        Возвращает None если всё ок, либо текст ошибки."""
        if not title.strip():
            return "Эй, без названия фильм не добавишь 😅"

        if not genre.strip():
            return "Жанр — выбери из списка"

        try:
            year = int(year_str)
        except ValueError:
            return "Год должен быть числом"

        cur_year = datetime.now().year
        if year < 1888 or year > cur_year + 5:
            return f"Год какой-то странный — должен быть от 1888 до {cur_year + 5}"

        try:
            rating = float(rating_str)
        except ValueError:
            return "Рейтинг тоже число 🎯"

        if rating < 0 or rating > 10:
            return "Рейтинг строго от 0 до 10"

        return None

    # ===== Действия с фильмами =====

    def add_movie(self):
        """Добавляем новый фильм в список."""
        title  = self.title_entry.get()
        genre  = self.genre_box.get()
        year   = self.year_entry.get()
        rating = self.rating_entry.get()

        problem = self._validate(title, genre, year, rating)
        if problem:
            messagebox.showwarning("Минутку", problem)
            return

        movie = {
            "title":  title.strip(),
            "genre":  genre.strip(),
            "year":   int(year),
            "rating": float(rating),
        }
        self.movies.append(movie)
        self._refresh_table(self.movies)

        # Чистим поля чтобы можно было сразу добавить следующий
        self.title_entry.delete(0, tk.END)
        self.year_entry.delete(0, tk.END)
        self.rating_entry.delete(0, tk.END)
        self.genre_box.set("")

        messagebox.showinfo("Есть!", f"«{movie['title']}» добавлен в кинотеку")

    def delete_selected(self):
        """Удаляем выбранную в таблице строку."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Минутку", "Сначала выбери фильм в таблице")
            return

        if not messagebox.askyesno("Точно?", "Удалить выбранный фильм?"):
            return

        for item in sel:
            vals = self.tree.item(item, "values")
            t, g, y, r = vals[0], vals[1], int(vals[2]), float(vals[3])
            for i, m in enumerate(self.movies):
                if m["title"] == t and m["genre"] == g and m["year"] == y and m["rating"] == r:
                    del self.movies[i]
                    break

        self._refresh_table(self.movies)

    def clear_all(self):
        """Чистим весь список."""
        if not self.movies:
            messagebox.showinfo("А ничего и нет", "Список и так пустой")
            return
        if messagebox.askyesno("Точно?", "Очистить ВСЮ кинотеку? Это нельзя отменить"):
            self.movies.clear()
            self._refresh_table(self.movies)

    # ===== Поиск (фишка 1) =====

    def search_movies(self):
        """Ищем по подстроке в названии — на лету, без кнопки."""
        query = self.search_entry.get().strip().lower()
        if not query:
            self._refresh_table(self.movies)
            return
        found = [m for m in self.movies if query in m["title"].lower()]
        self._refresh_table(found)

    # ===== Фильтры =====

    def apply_filter(self):
        """Применяем выбранные фильтры по жанру и периоду."""
        result = list(self.movies)

        g = self.filter_genre.get()
        if g and g != "Все":
            result = [m for m in result if m["genre"] == g]

        y = self.filter_year.get()
        if y == "Классика (до 1970)":
            result = [m for m in result if m["year"] < 1970]
        elif y == "Золотой век (1970-2000)":
            result = [m for m in result if 1970 <= m["year"] <= 2000]
        elif y == "Современные (2001-2015)":
            result = [m for m in result if 2001 <= m["year"] <= 2015]
        elif y == "Новинки (2016+)":
            result = [m for m in result if m["year"] >= 2016]

        self._refresh_table(result)

    def reset_filter(self):
        """Сбрасываем фильтры и поиск, показываем всё."""
        self.filter_genre.set("Все")
        self.filter_year.set("Все")
        self.search_entry.delete(0, tk.END)
        self._refresh_table(self.movies)

    # ===== Таблица + счётчик (фишки 2 и 3) =====

    def _refresh_table(self, data):
        """Перерисовываем таблицу. Каждой строке — тег по рейтингу
        (high/mid/low), чтобы ttk покрасил её в нужный цвет.
        Заодно обновляем счётчик внизу."""
        # Удаляем старые строки
        for item in self.tree.get_children():
            self.tree.delete(item)

        for movie in data:
            r = movie["rating"]
            if r >= 7:
                tag = "high"
            elif r >= 5:
                tag = "mid"
            else:
                tag = "low"

            self.tree.insert(
                "", tk.END,
                values=(movie["title"], movie["genre"], movie["year"], movie["rating"]),
                tags=(tag,),
            )

        # Обновляем счётчик. Если показано не всё — пишем сколько из скольких.
        total = len(self.movies)
        shown = len(data)
        if total == shown:
            self.counter_label.config(text=f"Всего фильмов: {total}")
        else:
            self.counter_label.config(text=f"Показано: {shown} из {total}")


# ===== Запуск =====

if __name__ == "__main__":
    root = tk.Tk()
    app = MovieLibrary(root)
    root.mainloop()
