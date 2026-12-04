from datetime import datetime, timedelta
import html
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ==========================================
# 0. АВТОНАСТРОЙКА БАЗОВОЙ ТЕМЫ STREAMLIT
# ==========================================
def ensure_light_theme_config() -> None:
    cfg_dir = Path(".streamlit")
    cfg_file = cfg_dir / "config.toml"
    if cfg_file.exists():
        return
    try:
        cfg_dir.mkdir(parents=True, exist_ok=True)
        cfg_file.write_text(
            '[theme]\n'
            'base = "light"\n'
            'primaryColor = "#B87A56"\n'
            'backgroundColor = "#F9F5F1"\n'
            'secondaryBackgroundColor = "#FFFFFF"\n'
            'textColor = "#3E322C"\n',
            encoding="utf-8",
        )
    except OSError:
        pass


# ==========================================
# 1. КОНСТАНТЫ: ПАЛИТРА, 8 КОРПУСОВ, ПАРЫ (ДО 19:30),
#    КРИТЕРИИ «КНУТ И ПРЯНИК», ЗАЧЁТКИ И КАТАЛОГ МЕНЮ
# ==========================================
CAFETERIA_TX_PATH = Path("cafeteria_transactions.csv")
CAFES_TX_PATH = Path("adjacent_cafes_transactions.csv")
MAPPING_PATH = Path("menu_mapping.csv")
DOW_LABELS = {0: "Пн", 1: "Вт", 2: "Ср", 3: "Чт", 4: "Пт"}
HOURS_GRID = [10, 11, 12, 13, 14, 15]
FORECAST_DATES = [
    ("2026-11-30", 0, "Пн, 30 ноя"),
    ("2026-12-01", 1, "Вт, 1 дек"),
    ("2026-12-02", 2, "Ср, 2 дек"),
    ("2026-12-03", 3, "Чт, 3 дек"),
    ("2026-12-04", 4, "Пт, 4 дек"),
]

# Строго кофейная палитра: крем-латте, капучино, мокко, эспрессо (без бирюзового)
BRAND_PEACH = "#F8CBAD"       # Крем-латте — RGB(248, 203, 173)
BRAND_GREY = "#7C7C7C"        # Кофейный графит — RGB(124, 124, 124)
BRAND_TERRA = "#B87A56"       # Капучино / карамель
BRAND_MOCHA = "#8C6D5A"       # Мокко (второй кофейный тон)
BRAND_DARK = "#4A3B33"        # Тёмный эспрессо
BRAND_CREAM = "#F3E9DF"       # Лёгкий молочно-кофейный фон для светлой темы

# Алиасы для совместимости со всеми графиками
SBER_GREEN = BRAND_TERRA
SBER_DARK = BRAND_DARK
ACCENT_BLUE = BRAND_MOCHA
ACCENT_PURPLE = "#6F584B"
ACCENT_ORANGE = BRAND_PEACH
ACCENT_RED = "#A84A32"        # Тёплая терракота-обжарка для пика
STATIC_PLOT_CONFIG = {
    "staticPlot": False,
    "displayModeBar": False,
    "scrollZoom": False,
    "doubleClick": False,
    "editable": False,
    "showTips": False,
}

# 8 корпусов СГТУ по данным таблицы (вместо этажей)
CAMPUS_BUILDINGS = [
    {"short": "ИММТ", "name": "Корпус ИММТ", "address": "ул. Политехническая, 77, ауд. 229/1", "institute": "Машиностроения, материаловедения и транспорта (ИММТ)", "range": "~1400–1700", "students": 1550, "cap": 124},
    {"short": "ИнЭТиП", "name": "Корпус ИнЭТиП", "address": "ул. Политехническая, 77, ауд. 212/2", "institute": "Электронной техники и приборостроения (ИнЭТиП)", "range": "~1300–1600", "students": 1450, "cap": 116},
    {"short": "ИнПИТ", "name": "Корпус ИнПИТ", "address": "ул. Политехническая, 122, ауд. 418/5", "institute": "Прикладных информационных технологий и коммуникаций (ИнПИТ)", "range": "~2000–2500", "students": 2250, "cap": 180},
    {"short": "УрбаС", "name": "Корпус УрбаС", "address": "ул. Политехническая, 77, ауд. 502/4", "institute": "Урбанистики, архитектуры и строительства (УрбаС)", "range": "~2500–3000", "students": 2750, "cap": 220},
    {"short": "ИнЭН", "name": "Корпус ИнЭН", "address": "ул. Политехническая, 77, ауд. 147/1", "institute": "Энергетики (ИнЭН)", "range": "~900–1100", "students": 1000, "cap": 80},
    {"short": "ФТИ", "name": "Корпус ФТИ", "address": "ул. Политехническая, 77, ауд. 363/1", "institute": "Физико-технический институт (ФТИ)", "range": "~300–400", "students": 350, "cap": 28},
    {"short": "СЭИ", "name": "Социально-экономический институт", "address": "отдельный корпус не указан", "institute": "Социально-экономический институт (СЭИ)", "range": "~3500–4000", "students": 3750, "cap": 300},
    {"short": "Главный", "name": "Главный корпус", "address": "ул. Политехническая, 77", "institute": "Общие дисциплины, администрация, занятия всех институтов", "range": "высокая нагрузка (~1900)", "students": 1900, "cap": 152},
]

# Точное расписание пар СГТУ (пик — обеденная перемена 40 мин 13:00–13:40; после 16:50 студентов мало; 19:30–00:00 исключён)
PAIRS_SCHEDULE = [
    {"pair": "1 пара", "start": "08:00", "end": "09:30", "break": "15 мин (09:30–09:45)", "load": "Низкая (свободно)", "advice": "Завтрак и кофе без очереди со скидкой по зачётке"},
    {"pair": "2 пара", "start": "09:45", "end": "11:15", "break": "15 мин (11:15–11:30)", "load": "Умеренная", "advice": "Ранний обед или предзаказ до 13:00 (+5 Б «Пряник»)"},
    {"pair": "3 пара", "start": "11:30", "end": "13:00", "break": "40 мин — обеденная (13:00–13:40)", "load": "КРИТИЧНЫЙ ПИК (13:00–13:40)", "advice": "Предзаказ до 13:00 (+5 Б) или на 13:45+ (+6 Б), либо быстрые позиции"},
    {"pair": "4 пара", "start": "13:40", "end": "15:10", "break": "10 мин (15:10–15:20)", "load": "Спад после 13:45", "advice": "Старт окна скидок до 25–30% (+6 Б «Пряник»)"},
    {"pair": "5 пара", "start": "15:20", "end": "16:50", "break": "Окончание основного потока", "load": "Свободно (лучшее дневное окно)", "advice": "Минимальная очередь (~2 мин), максимум бонусов"},
    {"pair": "После 5-й пары", "start": "16:50", "end": "19:30", "break": "Закрытие точек в 19:30", "load": "Очень мало студентов (<12%)", "advice": "Свободный зал до закрытия точек"},
]

# Временные слоты загруженности 8 корпусов (08:00–19:30, БЕЗ 19:30–00:00)
CAMPUS_TIME_SLOTS = [
    ("08:00–09:30", "1 пара (утренний поток)", 0.28, [0.95, 1.00, 0.92, 1.05, 0.98, 0.90, 1.02, 1.10]),
    ("09:30–11:15", "Перемена 15 мин + 2 пара", 0.45, [0.98, 0.96, 1.04, 1.02, 0.95, 0.92, 1.00, 1.06]),
    ("11:15–13:00", "Перемена 15 мин + 3 пара", 0.64, [1.00, 1.02, 1.05, 0.98, 0.94, 0.88, 1.02, 1.04]),
    ("13:00–13:40", "Обеденная перемена 40 мин (ПИК)", 0.95, [0.99, 0.97, 1.02, 1.01, 0.96, 0.93, 1.01, 1.04]),
    ("13:40–15:10", "4 пара (спад, окно скидок)", 0.42, [0.96, 0.95, 1.06, 1.00, 0.92, 0.89, 1.03, 0.98]),
    ("15:10–16:50", "Перемена 10 мин + 5 пара", 0.24, [0.92, 0.90, 1.10, 0.96, 0.88, 0.86, 1.04, 0.94]),
    ("16:50–18:10", "После 5-й пары (мало студентов)", 0.11, [0.85, 0.88, 1.15, 0.92, 0.80, 0.78, 1.08, 0.88]),
    ("18:10–19:30", "Вечер до закрытия (минимум)", 0.06, [0.75, 0.80, 1.18, 0.85, 0.75, 0.70, 1.10, 0.82]),
]

# Система «Кнут и пряник» — критерии начисления и списания баллов (П-1 и П-3 обновлены под предзаказ до 13:00)
CARROT_STICK_CRITERIA = [
    {"Тип": "Пряник (+)", "Код": "П-1", "Критерий": "Обед или предзаказ до 13:00 (08:00–13:00)", "Баллы": 5, "Условие": "За визит / предзаказ", "Цель": "Смещение спроса до пика после 3-й пары"},
    {"Тип": "Пряник (+)", "Код": "П-2", "Критерий": "Обед в вечернее окно (13:50–19:30)", "Баллы": 6, "Условие": "За визит (до +30/нед)", "Цель": "Равномерная загрузка зала после пика"},
    {"Тип": "Пряник (+)", "Код": "П-3", "Критерий": "Любой предзаказ в Конструкторе (в т.ч. до 13:00 и после 13:50)", "Баллы": 5, "Условие": "За выкупленный заказ", "Цель": "Разгрузка касс в пик"},
    {"Тип": "Пряник (+)", "Код": "П-4", "Критерий": "Серия 5 визитов подряд вне пика после 3-й пары", "Баллы": 15, "Условие": "1 раз в 2 недели", "Цель": "Закрепление привычки"},
    {"Тип": "Пряник (+)", "Код": "П-5", "Критерий": "Оценка и отзыв по качеству блюда после покупки", "Баллы": 2, "Условие": "До 3 раз в неделю", "Цель": "Обратная связь кухне"},
    {"Тип": "Пряник (+)", "Код": "П-6", "Критерий": "Волонтёрство / помощь в навигации кампусного фуд-хаба", "Баллы": 20, "Условие": "По акту студсовета", "Цель": "Развитие экосистемы СГТУ"},
    {"Тип": "Пряник (+)", "Код": "П-7", "Критерий": "Месяц без нарушений и отмен предзаказов", "Баллы": 10, "Условие": "Ежемесячно", "Цель": "Поощрение дисциплины"},
    {"Тип": "Кнут (–)", "Код": "К-1", "Критерий": "Поздняя отмена предзаказа (менее чем за 15 мин)", "Баллы": -8, "Условие": "За каждый инцидент", "Цель": "Защита кухни от избытка варки"},
    {"Тип": "Кнут (–)", "Код": "К-2", "Критерий": "Оставленный поднос и посуда в обеденном зале", "Баллы": -10, "Условие": "По фиксации зала", "Цель": "Быстрый оборот столов"},
    {"Тип": "Кнут (–)", "Код": "К-3", "Критерий": "Невыкуп оформленного предзаказа (неявка)", "Баллы": -12, "Условие": "За каждый инцидент", "Цель": "Порядок в предзаказах"},
    {"Тип": "Кнут (–)", "Код": "К-4", "Критерий": "Проход без очереди / конфликт в пик после 3-й пары", "Баллы": -15, "Условие": "По фиксации кассы", "Цель": "Порядок на линии раздачи"},
    {"Тип": "Кнут (–)", "Код": "К-5", "Критерий": "Передача своей зачётной льготы другому лицу", "Баллы": -20, "Условие": "Снятие льготы на 7 дн.", "Цель": "Честный учёт студентов"},
    {"Тип": "Кнут (–)", "Код": "К-6", "Критерий": "Повторное нарушение правил столовой / порча инвентаря", "Баллы": -25, "Условие": "Перевод в статус «Риск»", "Цель": "Сдерживание нарушений"},
]

DEFAULT_STUDENTS = [
    {"zachetka": "260101", "fio": "Соколов Артём Сергеевич", "building": "ИнПИТ", "group": "Б-ИФСТ-11", "benefit": "Социальная льгота", "campus_score": 100, "bonuses": 420, "offpeak_visits": 14, "favorites": ["Борщ", "Котлета с пюре"], "last_reason": "+40 Б (Пряник): визиты в непик + предзаказы без отмен"},
    {"zachetka": "260102", "fio": "Кузнецова Алина Павловна", "building": "СЭИ", "group": "Б-ЭКОН-21", "benefit": "Стандарт (бюджет)", "campus_score": 100, "bonuses": 385, "offpeak_visits": 12, "favorites": ["Паста с курицей", "Овощной салат"], "last_reason": "+40 Б (Пряник): 12 обедов вне пика + предзаказы до 13:00"},
    {"zachetka": "260103", "fio": "Морозова Дарья Ильинична", "building": "УрбаС", "group": "Б-АРХ-12", "benefit": "Повышенная стипендия", "campus_score": 98, "bonuses": 310, "offpeak_visits": 10, "favorites": ["Капучино", "Сэндвич с курицей"], "last_reason": "+38 Б (Пряник): предзаказы на 13:50+ и отзывы меню"},
    {"zachetka": "260104", "fio": "Волков Максим Андреевич", "building": "ИММТ", "group": "Б-МАШ-12", "benefit": "Стандарт (бюджет)", "campus_score": 95, "bonuses": 255, "offpeak_visits": 8, "favorites": ["Куриная грудка гриль с гречкой", "Борщ"], "last_reason": "+35 Б (Пряник): обеды и предзаказы до 13:00"},
    {"zachetka": "260105", "fio": "Новикова Полина Евгеньевна", "building": "ИнЭТиП", "group": "Б-ЭЛЕК-13", "benefit": "Социальная льгота", "campus_score": 92, "bonuses": 240, "offpeak_visits": 9, "favorites": ["Овощной салат", "Суп дня"], "last_reason": "+32 Б (Пряник): 9 визитов в непик"},
    {"zachetka": "260106", "fio": "Лебедев Никита Дмитриевич", "building": "ИнЭН", "group": "Б-ЭНЕР-13", "benefit": "Стандарт", "campus_score": 90, "bonuses": 190, "offpeak_visits": 6, "favorites": ["Ролл с курицей"], "last_reason": "+30 Б (Пряник): серия визитов без нарушений"},
    {"zachetka": "260107", "fio": "Смирнова Екатерина Олеговна", "building": "СЭИ", "group": "Б-МЕН-14", "benefit": "Активист профкома", "campus_score": 88, "bonuses": 275, "offpeak_visits": 9, "favorites": ["Паста с курицей", "Булочка с корицей"], "last_reason": "+28 Б (Пряник): регулярные предзаказы"},
    {"zachetka": "260108", "fio": "Попов Илья Алексеевич", "building": "Главный", "group": "Б-ИФСТ-14", "benefit": "Стандарт", "campus_score": 78, "bonuses": 135, "offpeak_visits": 4, "favorites": ["Котлета с пюре"], "last_reason": "+18 Б (Пряник): предзаказы вне пика"},
    {"zachetka": "260109", "fio": "Фёдоров Егор Владимирович", "building": "ФТИ", "group": "Б-ФИЗ-11", "benefit": "Стандарт", "campus_score": 72, "bonuses": 95, "offpeak_visits": 3, "favorites": ["Острая шаурма с курицей"], "last_reason": "+12 Б (Пряник): обеды после 14:00"},
    {"zachetka": "260110", "fio": "Захарова Юлия Игоревна", "building": "ИнПИТ", "group": "Б-ИФСТ-12", "benefit": "Социальная льгота", "campus_score": 50, "bonuses": 45, "offpeak_visits": 1, "favorites": ["Борщ", "Салат с овощами"], "last_reason": "-10 Б (Кнут): поздняя отмена предзаказа в пик после 3-й пары"},
]

MENU_CATALOG = [
    {
        "name": "Котлета с пюре", "location": "Столовая", "category": "Горячее",
        "base_price": 179, "stock": 14, "prep_min": 3,
        "kcal": 465, "protein": 24, "fat": 22, "carbs": 42,
        "ingredients": ["Куриный фарш", "Картофель", "Сливочное масло", "Молоко", "Пшеничные сухари", "Лук репчатый", "Яйцо"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 182.4, "rating_cnt": 38,
        "removable": ["Лук репчатый", "Сливочное масло", "Подлива"],
        "addons": {"Двойная котлета": (75, 190, 18, 11, 5), "Зелень свежая": (10, 5, 0, 0, 1), "Соус томатный": (15, 25, 0, 0, 6)},
    },
    {
        "name": "Борщ", "location": "Столовая", "category": "Супы",
        "base_price": 125, "stock": 18, "prep_min": 2,
        "kcal": 195, "protein": 11, "fat": 8, "carbs": 19,
        "ingredients": ["Говяжий бульон", "Свёкла", "Капуста", "Картофель", "Морковь", "Томатная паста", "Сметана", "Зелень"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": True, "sport": False,
        "rating_sum": 216.0, "rating_cnt": 45,
        "removable": ["Сметана", "Зелень", "Чеснок"],
        "addons": {"Пампушка с чесноком": (25, 120, 3, 2, 22), "Доп. порция сметаны": (20, 60, 1, 6, 1), "Хлеб ржаной": (12, 65, 2, 0, 13)},
    },
    {
        "name": "Паста с курицей", "location": "Столовая", "category": "Горячее",
        "base_price": 195, "stock": 11, "prep_min": 4,
        "kcal": 510, "protein": 29, "fat": 16, "carbs": 61,
        "ingredients": ["Макароны из твёрдых сортов пшеницы", "Куриное филе", "Сливки 10%", "Сыр твёрдый", "Чеснок", "Итальянские травы"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 173.9, "rating_cnt": 37,
        "removable": ["Сыр твёрдый", "Чеснок", "Сливочный соус"],
        "addons": {"Доп. куриное филе": (60, 110, 22, 2, 0), "Перец халапеньо": (15, 5, 0, 0, 1), "Сыр пармезан": (30, 80, 7, 5, 0)},
    },
    {
        "name": "Овощной салат", "location": "Столовая", "category": "Салаты",
        "base_price": 99, "stock": 9, "prep_min": 1,
        "kcal": 115, "protein": 3, "fat": 7, "carbs": 10,
        "ingredients": ["Огурцы свежие", "Томаты", "Перец болгарский", "Лист салата", "Оливковое масло", "Кунжут"],
        "allergens": [],
        "halal": True, "spicy": False, "diabetic": True, "sport": True,
        "rating_sum": 133.4, "rating_cnt": 29,
        "removable": ["Кунжут", "Перец болгарский", "Оливковое масло"],
        "addons": {"Отварная куриная грудка": (55, 110, 23, 2, 0), "Сыр фета": (35, 90, 5, 7, 1), "Тыквенные семечки": (20, 70, 4, 6, 1)},
    },
    {
        "name": "Куриная грудка гриль с гречкой", "location": "Столовая", "category": "Горячее",
        "base_price": 210, "stock": 7, "prep_min": 6,
        "kcal": 380, "protein": 39, "fat": 7, "carbs": 38,
        "ingredients": ["Филе куриной грудки", "Гречневая крупа", "Оливковое масло", "Брокколи на пару", "Специи без соли"],
        "allergens": [],
        "halal": True, "spicy": False, "diabetic": True, "sport": True,
        "rating_sum": 147.0, "rating_cnt": 30,
        "removable": ["Брокколи на пару", "Специи"],
        "addons": {"Яйцо пашот": (30, 75, 6, 5, 1), "Доп. порция гречки": (35, 110, 4, 1, 21), "Овощи гриль": (45, 55, 2, 2, 7)},
    },
    {
        "name": "Сэндвич с курицей", "location": "Кафе у входа", "category": "Закуски",
        "base_price": 207, "stock": 12, "prep_min": 3,
        "kcal": 420, "protein": 22, "fat": 17, "carbs": 44,
        "ingredients": ["Тостовый хлеб пшеничный", "Куриное филе", "Сыр чеддер", "Томаты", "Лист салата", "Горчичный соус"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": False, "sport": False,
        "rating_sum": 135.0, "rating_cnt": 30,
        "removable": ["Горчичный соус", "Томаты", "Сыр чеддер"],
        "addons": {"Халапеньо (острое)": (15, 5, 0, 0, 1), "Доп. сыр": (25, 70, 5, 5, 0)},
    },
    {
        "name": "Ролл с курицей", "location": "Кафе у входа", "category": "Закуски",
        "base_price": 224, "stock": 8, "prep_min": 4,
        "kcal": 445, "protein": 24, "fat": 18, "carbs": 46,
        "ingredients": ["Тортилья пшеничная", "Курица гриль", "Огурец", "Пекинская капуста", "Соус цезарь", "Сыр"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 128.8, "rating_cnt": 28,
        "removable": ["Соус цезарь", "Сыр", "Огурец"],
        "addons": {"Острый соус чили": (15, 20, 0, 0, 5), "Доп. курица": (55, 110, 22, 2, 0)},
    },
    {
        "name": "Острая шаурма с курицей", "location": "Кафе у входа", "category": "Закуски",
        "base_price": 215, "stock": 5, "prep_min": 7,
        "kcal": 495, "protein": 27, "fat": 19, "carbs": 52,
        "ingredients": ["Лаваш пшеничный", "Курица на вертеле", "Капуста", "Томаты", "Перец чили", "Соус шрирача", "Чесночный соус"],
        "allergens": [],
        "halal": True, "spicy": True, "diabetic": False, "sport": True,
        "rating_sum": 112.8, "rating_cnt": 24,
        "removable": ["Перец чили", "Чесночный соус", "Томаты"],
        "addons": {"Сыр моцарелла": (30, 80, 6, 6, 1), "Двойной чили": (15, 5, 0, 0, 1)},
    },
    {
        "name": "Суп дня", "location": "Кофейня в корпусе Б", "category": "Супы",
        "base_price": 160, "stock": 6, "prep_min": 3,
        "kcal": 210, "protein": 8, "fat": 10, "carbs": 21,
        "ingredients": ["Тыква", "Сливки", "Морковь", "Овощной бульон", "Сухарики пшеничные", "Имбирь острый"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": True, "diabetic": True, "sport": False,
        "rating_sum": 94.5, "rating_cnt": 21,
        "removable": ["Сухарики пшеничные", "Имбирь острый", "Сливки"],
        "addons": {"Тыквенные семечки": (20, 70, 4, 6, 1), "Гренки ржаные": (15, 60, 2, 1, 11)},
    },
    {
        "name": "Салат с овощами", "location": "Кафе у входа", "category": "Салаты",
        "base_price": 164, "stock": 4, "prep_min": 2,
        "kcal": 140, "protein": 4, "fat": 9, "carbs": 11,
        "ingredients": ["Микс салатов", "Томаты черри", "Огурец", "Грецкий орех", "Оливковое масло", "Лимонный сок"],
        "allergens": [],
        "halal": True, "spicy": False, "diabetic": True, "sport": True,
        "rating_sum": 84.6, "rating_cnt": 18,
        "removable": ["Грецкий орех", "Лимонный сок"],
        "addons": {"Куриное филе": (55, 110, 22, 2, 0), "Авокадо": (50, 80, 1, 7, 4)},
    },
    {
        "name": "Капучино", "location": "Кофейня в корпусе Б", "category": "Напитки",
        "base_price": 154, "stock": 25, "prep_min": 3,
        "kcal": 125, "protein": 6, "fat": 6, "carbs": 11,
        "ingredients": ["Эспрессо 100% арабика", "Молоко 3.2%"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": True, "sport": False,
        "rating_sum": 196.0, "rating_cnt": 40,
        "removable": ["Сахар (подаётся без сахара)"],
        "addons": {"Безлактозное / овсяное молоко": (35, 10, 0, 0, 2), "Сироп без сахара": (25, 0, 0, 0, 0), "Двойной эспрессо": (40, 5, 0, 0, 1)},
    },
    {
        "name": "Булочка с корицей", "location": "Кофейня в корпусе Б", "category": "Выпечка",
        "base_price": 105, "stock": 9, "prep_min": 1,
        "kcal": 340, "protein": 7, "fat": 13, "carbs": 49,
        "ingredients": ["Пшеничная мука", "Сливочное масло", "Яйцо", "Сахар тростниковый", "Корица", "Сливочная глазурь"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": False, "sport": False,
        "rating_sum": 119.6, "rating_cnt": 26,
        "removable": ["Сливочная глазурь"],
        "addons": {"Подогреть": (0, 0, 0, 0, 0)},
    },
    {
        "name": "Плов с говядиной (халяль)", "location": "Столовая", "category": "Горячее",
        "base_price": 189, "stock": 0, "prep_min": 4,
        "kcal": 485, "protein": 23, "fat": 19, "carbs": 55,
        "ingredients": ["Говядина халяль", "Рис длиннозёрный", "Морковь", "Лук", "Зира", "Барбарис", "Чеснок"],
        "allergens": [],
        "halal": True, "spicy": True, "diabetic": False, "sport": True,
        "rating_sum": 161.5, "rating_cnt": 33,
        "removable": ["Чеснок", "Барбарис"],
        "addons": {"Салат ачичук": (40, 45, 1, 1, 8)},
    },
    {
        "name": "Сырники со сметаной", "location": "Столовая", "category": "Выпечка",
        "base_price": 135, "stock": 0, "prep_min": 5,
        "kcal": 310, "protein": 19, "fat": 12, "carbs": 31,
        "ingredients": ["Творог 5%", "Яйцо", "Мука пшеничная", "Сметана", "Ванилин"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 141.0, "rating_cnt": 30,
        "removable": ["Сметана"],
        "addons": {"Ягодный соус без сахара": (25, 30, 0, 0, 7)},
    },
]

ALLERGEN_KEYWORDS = {
    "Молочное": ["молок", "сливк", "сливоч", "сыр", "сметан", "творог"],
}


def min_to_str(minutes: int) -> str:
    return f"{int(minutes // 60):02d}:{int(minutes % 60):02d}"


def str_to_min(time_str: str) -> int:
    h, m = map(int, time_str.split(":"))
    return h * 60 + m


def get_student_tier(bonuses: int, benefit: str, campus_score: int) -> dict:
    """Расчёт уровня и скидок по системе «Кнут и пряник» (при <55 баллов — статус «Риск»)."""
    social_bonus = 5 if "Социальная" in benefit else 0
    if campus_score < 55:
        return {
            "tier": "Риск (ограничения)",
            "status_short": "Риск",
            "offpeak_discount_pct": 0,
            "social_discount_pct": 15 if "Социальная" in benefit else 0,
            "points_per_offpeak": 5,
            "early_writeoff_access": False,
        }
    if campus_score >= 90 or bonuses >= 350:
        return {
            "tier": "Лидер кампуса",
            "status_short": "Лидер",
            "offpeak_discount_pct": 15 + social_bonus,
            "social_discount_pct": 15 if "Социальная" in benefit else 0,
            "points_per_offpeak": 35,
            "early_writeoff_access": True,
        }
    if campus_score >= 70 or bonuses >= 200:
        return {
            "tier": "Хорошо (Активный)",
            "status_short": "Хорошо",
            "offpeak_discount_pct": 10 + social_bonus,
            "social_discount_pct": 15 if "Социальная" in benefit else 0,
            "points_per_offpeak": 25,
            "early_writeoff_access": True,
        }
    return {
        "tier": "Норма (Базовый)",
        "status_short": "Норма",
        "offpeak_discount_pct": 5 + social_bonus,
        "social_discount_pct": 15 if "Социальная" in benefit else 0,
        "points_per_offpeak": 15,
        "early_writeoff_access": False,
    }


def get_current_pair_status(time_str: str) -> str:
    """Определяет текущую пару или перемену по расписанию СГТУ (до 19:30)."""
    m = str_to_min(time_str)
    if m < 8 * 60:
        return "До начала 1-й пары (подготовка к открытию)"
    if m < 9 * 60 + 30:
        return "Идёт 1 пара (08:00–09:30) · Свободно"
    if m < 9 * 60 + 45:
        return "Перемена после 1-й пары (09:30–09:45)"
    if m < 11 * 60 + 15:
        return "Идёт 2 пара (09:45–11:15) · Непик (+5 Б)"
    if m < 11 * 60 + 30:
        return "Перемена после 2-й пары (11:15–11:30)"
    if m < 13 * 60:
        return "Идёт 3 пара (11:30–13:00) · Предзаказ до 13:00 (+5 Б)"
    if m < 13 * 60 + 40:
        return "Большая обеденная перемена 40 мин (13:00–13:40) · Главный пик"
    if m < 15 * 60 + 10:
        return "Идёт 4 пара (13:40–15:10) · Окно скидок (+6 Б)"
    if m < 15 * 60 + 20:
        return "Перемена 10 мин после 4-й пары (15:10–15:20)"
    if m < 16 * 60 + 50:
        return "Идёт 5 пара (15:20–16:50) · Свободное дневное окно"
    return "После 5-й пары (16:50–19:30) · Студентов очень мало"


def compute_campus_buildings_load() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Расчёт почасовой нагрузки и сводки по 8 корпусам СГТУ (08:00–19:30, пик после 3-й пары)."""
    total_cap = sum(b["cap"] for b in CAMPUS_BUILDINGS)
    slot_rows = []
    for slot_t, stage, base_share, mods in CAMPUS_TIME_SLOTS:
        row = {"Временной слот": slot_t, "Этап учебного дня": stage}
        tot = 0
        for idx, b in enumerate(CAMPUS_BUILDINGS):
            val = min(b["cap"], int(round(b["cap"] * base_share * mods[idx])))
            row[b["short"]] = val
            tot += val
        load_pct = round(tot / total_cap * 100, 1)
        wait_min = round(1.5 + (tot / total_cap) ** 2 * 9.5, 1)
        if load_pct >= 75:
            status = "Пиковая нагрузка"
        elif load_pct >= 40:
            status = "Умеренная"
        elif load_pct <= 15:
            status = "Очень мало студентов"
        else:
            status = "Свободно"
        row["Всего (чел.)"] = tot
        row["Загрузка (%)"] = load_pct
        row["Статус"] = status
        row["Ожидание (мин)"] = wait_min
        slot_rows.append(row)
    slots_df = pd.DataFrame(slot_rows)
    peak_tot = int(slots_df["Всего (чел.)"].max())
    bld_rows = []
    for b in CAMPUS_BUILDINGS:
        col = b["short"]
        avg_v = round(float(slots_df[col].mean()), 1)
        pk_v = int(slots_df[col].max())
        pk_pct = round(pk_v / b["cap"] * 100, 1)
        share_pct = round(pk_v / max(1, peak_tot) * 100, 1)
        if pk_pct >= 92:
            ev = "Критичный пик"
        elif pk_pct >= 85:
            ev = "Высокий пик"
        else:
            ev = "Стабильно"
        bld_rows.append(
            {
                "Корпус": b["name"],
                "Кратко": b["short"],
                "Оценка контингента": b["range"],
                "Пропуск. спос.": b["cap"],
                "Среднее (чел.)": avg_v,
                "Пик после 3-й пары": pk_v,
                "Загрузка в пик (%)": pk_pct,
                "Доля в пике (%)": share_pct,
                "Оценка": ev,
                "Адрес": b["address"],
            }
        )
    bld_df = pd.DataFrame(bld_rows).sort_values("Пик после 3-й пары", ascending=False)
    return slots_df, bld_df


# ==========================================
# 2. РЕЗЕРВНЫЙ ГЕНЕРАТОР (ЕСЛИ CSV НЕ НАЙДЕНЫ)
# ==========================================
def _generate_fallback_datasets(seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    start_date = datetime(2026, 11, 9)
    workdays = [start_date + timedelta(days=w * 7 + d) for w in range(3) for d in range(5)]
    caf_menu = {"Котлета с пюре": 179, "Борщ": 125, "Паста с курицей": 195, "Овощной салат": 99}
    cafe_menu = {"Сэндвич с курицей": 207, "Суп дня": 160, "Ролл с курицей": 224, "Салат с овощами": 164, "Капучино": 154, "Булочка с корицей": 105}
    mapping_df = pd.DataFrame(
        [("Котлета с пюре", "Сэндвич с курицей"), ("Борщ", "Суп дня"), ("Паста с курицей", "Ролл с курицей"), ("Овощной салат", "Салат с овощами")],
        columns=["cafeteria_dish", "cafe_dish"],
    )
    dow_mult = {0: 0.92, 1: 1.03, 2: 1.06, 3: 1.12, 4: 0.70}
    caf_rows, adj_rows = [], []
    st_id, cf_id = 1, 1
    for day in workdays:
        mult = dow_mult[day.weekday()]
        n_st = int(round(72 * mult))
        peak_m = rng.normal(13 * 60 + 5, 22, int(n_st * 0.80))
        bg_m = rng.uniform(10 * 60 + 30, 14 * 60 + 50, n_st - len(peak_m))
        mins = np.clip(np.concatenate([peak_m, bg_m]), 10 * 60 + 30, 14 * 60 + 58)
        for m in mins:
            rid = f"ST{st_id:04d}"
            st_id += 1
            ts = day.replace(hour=int(m // 60), minute=int(m % 60), second=0)
            in_peak = 12 * 60 + 45 <= m <= 13 * 60 + 45
            svc = float(np.clip(rng.normal(6.3 if in_peak else 2.3, 1.1), 1.0, 9.7))
            dish = str(rng.choice(list(caf_menu.keys()), p=[0.29, 0.28, 0.27, 0.16]))
            qty = int(rng.choice([1, 2], p=[0.96, 0.04]))
            caf_rows.append((rid, ts.strftime("%Y-%m-%d %H:%M:%S"), dish, qty, caf_menu[dish], round(svc, 1)))
        for loc, lag_shift, base_n in [("Кафе у входа", 15, 36), ("Кофейня в корпусе Б", 20, 31)]:
            n_cf = int(round(base_n * mult))
            pm = rng.normal(13 * 60 + 5 + lag_shift, 24, int(n_cf * 0.78))
            bm = rng.uniform(10 * 60 + 45, 15 * 60 + 40, n_cf - len(pm))
            cmins = np.clip(np.concatenate([pm, bm]), 10 * 60 + 30, 15 * 60 + 44)
            for m in cmins:
                rid = f"CF{cf_id:04d}"
                cf_id += 1
                ts = day.replace(hour=int(m // 60), minute=int(m % 60), second=0)
                dish = str(rng.choice(list(cafe_menu.keys()), p=[0.26, 0.12, 0.17, 0.07, 0.24, 0.14]))
                qty = int(rng.choice([1, 2], p=[0.97, 0.03]))
                adj_rows.append((rid, ts.strftime("%Y-%m-%d %H:%M:%S"), loc, dish, qty, cafe_menu[dish]))
    return (
        pd.DataFrame(caf_rows, columns=["receipt_id", "datetime", "dish", "quantity", "unit_price_rub", "service_minutes"]),
        pd.DataFrame(adj_rows, columns=["receipt_id", "datetime", "location", "dish", "quantity", "unit_price_rub"]),
        mapping_df,
    )


# ==========================================
# 3. ЗАГРУЗКА И ПОДГОТОВКА ТАБЛИЦ
# ==========================================
def _prep_tx(df: pd.DataFrame, default_location: Optional[str] = None) -> pd.DataFrame:
    df = df.copy()
    rename_map = {}
    for col in df.columns:
        cl = col.lower().strip()
        if cl in ("dish_name", "item_name", "item", "product", "блюдо"):
            rename_map[col] = "dish"
        elif cl in ("qty", "count", "amount"):
            rename_map[col] = "quantity"
        elif cl in ("price", "unit_price"):
            rename_map[col] = "unit_price_rub"
    df = df.rename(columns=rename_map)
    if default_location is not None and "location" not in df.columns:
        df["location"] = default_location
    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
    df = df.dropna(subset=["datetime", "dish"]).copy()
    df["location"] = df["location"].astype(str).str.strip()
    df["dish"] = df["dish"].astype(str).str.strip()
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1).astype(int)
    df["unit_price_rub"] = pd.to_numeric(df["unit_price_rub"], errors="coerce").fillna(0.0)
    if "service_minutes" in df.columns:
        df["service_minutes"] = pd.to_numeric(df["service_minutes"], errors="coerce")
    df["revenue"] = df["quantity"] * df["unit_price_rub"]
    df["date"] = df["datetime"].dt.date
    df["dow"] = df["datetime"].dt.dayofweek
    df["hour"] = df["datetime"].dt.hour
    df["minute_of_day"] = df["hour"] * 60 + df["datetime"].dt.minute
    return df


@st.cache_data(show_spinner=False)
def load_all_datasets(
    up_caf: Optional[bytes] = None,
    up_adj: Optional[bytes] = None,
    up_map: Optional[bytes] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, str]:
    has_local = all(p.exists() for p in [CAFETERIA_TX_PATH, CAFES_TX_PATH, MAPPING_PATH])
    if up_caf or up_adj or up_map:
        fb_caf, fb_adj, fb_map = _generate_fallback_datasets()
        caf_raw = pd.read_csv(BytesIO(up_caf)) if up_caf else (pd.read_csv(CAFETERIA_TX_PATH) if CAFETERIA_TX_PATH.exists() else fb_caf)
        adj_raw = pd.read_csv(BytesIO(up_adj)) if up_adj else (pd.read_csv(CAFES_TX_PATH) if CAFES_TX_PATH.exists() else fb_adj)
        map_raw = pd.read_csv(BytesIO(up_map)) if up_map else (pd.read_csv(MAPPING_PATH) if MAPPING_PATH.exists() else fb_map)
        source_label = "Загруженные таблицы пользователя"
    elif has_local:
        caf_raw = pd.read_csv(CAFETERIA_TX_PATH)
        adj_raw = pd.read_csv(CAFES_TX_PATH)
        map_raw = pd.read_csv(MAPPING_PATH)
        source_label = "Официальные данные + 8 корпусов СГТУ"
    else:
        caf_raw, adj_raw, map_raw = _generate_fallback_datasets()
        source_label = "Симуляция + 8 корпусов СГТУ"
    caf_df = _prep_tx(caf_raw, default_location="Столовая")
    adj_df = _prep_tx(adj_raw)
    map_df = map_raw.copy()
    map_df["cafeteria_dish"] = map_df["cafeteria_dish"].astype(str).str.strip()
    map_df["cafe_dish"] = map_df["cafe_dish"].astype(str).str.strip()
    return caf_df, adj_df, map_df, source_label


# ==========================================
# 4. АНАЛИТИЧЕСКОЕ ЯДРО, ПРАВИЛА РАЗГРУЗКИ И МЕНЮ
# ==========================================
def compute_heatmaps(all_tx: pd.DataFrame, metric: str) -> Dict[str, pd.DataFrame]:
    """Тепловые карты по 3 точкам (Чеки/час и Позиции/час)."""
    work = all_tx[(all_tx["dow"].isin(DOW_LABELS.keys())) & (all_tx["hour"].isin(HOURS_GRID))].copy()
    result = {}
    for loc in ["Столовая"] + [l for l in sorted(all_tx["location"].unique()) if l != "Столовая"]:
        sub = work[work["location"] == loc]
        active_days = sub.groupby("dow")["date"].nunique().to_dict()
        if sub.empty:
            pivot = pd.DataFrame(0.0, index=list(DOW_LABELS.keys()), columns=HOURS_GRID)
        else:
            if metric == "Чеки/час":
                agg = sub.groupby(["dow", "hour"])["receipt_id"].nunique()
            else:
                agg = sub.groupby(["dow", "hour"])["quantity"].sum()
            pivot = (
                agg.unstack(fill_value=0)
                .reindex(index=list(DOW_LABELS.keys()), columns=HOURS_GRID, fill_value=0)
                .astype(float)
            )
            for d in pivot.index:
                denom = active_days.get(d, 1) or 1
                pivot.loc[d] = pivot.loc[d] / denom
        pivot.index = [DOW_LABELS[d] for d in pivot.index]
        pivot.columns = [f"{h}:00" for h in pivot.columns]
        result[loc] = pivot.round(1)
    return result


def compute_service_heatmap(caf_df: pd.DataFrame) -> pd.DataFrame:
    work = caf_df[(caf_df["dow"].isin(DOW_LABELS.keys())) & (caf_df["hour"].isin(HOURS_GRID))].copy()
    agg = work.groupby(["dow", "hour"])["service_minutes"].mean()
    pivot = (
        agg.unstack()
        .reindex(index=list(DOW_LABELS.keys()), columns=HOURS_GRID)
        .astype(float)
        .round(2)
    )
    pivot.index = [DOW_LABELS[d] for d in pivot.index]
    pivot.columns = [f"{h}:00" for h in pivot.columns]
    return pivot


def _cross_corr_df(a: np.ndarray, b: np.ndarray, bin_minutes: int = 5) -> Tuple[pd.DataFrame, int, float]:
    lags = np.arange(-120, 121, bin_minutes)
    corrs = []
    for lag in lags:
        k = int(lag // bin_minutes)
        if k > 0:
            a_s, b_s = a[:-k], b[k:]
        elif k < 0:
            a_s, b_s = a[-k:], b[:k]
        else:
            a_s, b_s = a, b
        if len(a_s) < 5 or np.std(a_s) == 0 or np.std(b_s) == 0:
            corrs.append(0.0)
        else:
            corrs.append(float(np.corrcoef(a_s, b_s)[0, 1]))
    cdf = pd.DataFrame({"Лаг (мин)": lags, "Корреляция": corrs})
    best_idx = int(cdf["Корреляция"].idxmax())
    return cdf, int(cdf.loc[best_idx, "Лаг (мин)"]), float(cdf.loc[best_idx, "Корреляция"])


def compute_spillover_analysis(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    bin_minutes: int = 5,
    smooth_window_min: int = 15,
) -> dict:
    start_m, end_m = 10 * 60 + 30, 15 * 60 + 45
    grid = np.arange(start_m, end_m + 1, bin_minutes)
    win = max(1, int(round(smooth_window_min / bin_minutes)))

    def _profile(df_in: pd.DataFrame) -> pd.Series:
        sub = df_in[(df_in["minute_of_day"] >= start_m) & (df_in["minute_of_day"] <= end_m)].copy()
        sub["bin"] = ((sub["minute_of_day"] - start_m) // bin_minutes) * bin_minutes + start_m
        n_days = max(1, df_in["date"].nunique())
        s = sub.groupby("bin")["receipt_id"].nunique().reindex(grid, fill_value=0).astype(float) / n_days
        return s.rolling(window=win, center=True, min_periods=1).mean()

    s_stol = _profile(caf_df)
    s_cafes_all = _profile(adj_df)
    cafe_locs = sorted(adj_df["location"].unique())
    cafe_profiles = {loc: _profile(adj_df[adj_df["location"] == loc]) for loc in cafe_locs}
    c_sub = caf_df[(caf_df["minute_of_day"] >= start_m) & (caf_df["minute_of_day"] <= end_m)].copy()
    c_sub["bin"] = ((c_sub["minute_of_day"] - start_m) // bin_minutes) * bin_minutes + start_m
    s_wait = (
        c_sub.groupby("bin")["service_minutes"]
        .mean()
        .reindex(grid)
        .interpolate(limit_area="inside")
        .fillna(0.0)
        .rolling(window=win, center=True, min_periods=1)
        .mean()
    )
    corr_all_df, best_lag_all, best_r_all = _cross_corr_df(s_stol.to_numpy(), s_cafes_all.to_numpy(), bin_minutes)
    _, best_lag_wait, best_r_wait = _cross_corr_df(s_wait.to_numpy(), s_cafes_all.to_numpy(), bin_minutes)
    per_cafe_stats = []
    peak_stol_m = int(s_stol.idxmax())
    for loc, ser in cafe_profiles.items():
        _, bl, br = _cross_corr_df(s_stol.to_numpy(), ser.to_numpy(), bin_minutes)
        pk_m = int(ser.idxmax())
        per_cafe_stats.append(
            {
                "Точка": loc,
                "Пик чеков": min_to_str(pk_m),
                "Разница пиков (мин)": pk_m - peak_stol_m,
                "Лаг по кросс-корр. (мин)": bl,
                "Корреляция": round(br, 3),
            }
        )
    series_data = {
        "minute": grid,
        "time_label": [min_to_str(m) for m in grid],
        "Столовая": s_stol.values,
        "Оба кафе (сумма)": s_cafes_all.values,
        "Очередь столовой (мин)": s_wait.values,
    }
    for loc, ser in cafe_profiles.items():
        series_data[loc] = ser.values
    return {
        "series_df": pd.DataFrame(series_data),
        "corr_df": corr_all_df,
        "cafe_locs": cafe_locs,
        "per_cafe_df": pd.DataFrame(per_cafe_stats),
        "peak_stol_min": peak_stol_m,
        "peak_stol_str": min_to_str(peak_stol_m),
        "peak_wait_min": int(s_wait.idxmax()),
        "peak_wait_str": min_to_str(int(s_wait.idxmax())),
        "max_wait_val": float(s_wait.max()),
        "peak_cafes_min": int(s_cafes_all.idxmax()),
        "peak_cafes_str": min_to_str(int(s_cafes_all.idxmax())),
        "best_lag_all": best_lag_all,
        "best_r_all": best_r_all,
        "best_lag_wait": best_lag_wait,
        "best_r_wait": best_r_wait,
    }


def compute_substitution_analysis(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    map_df: pd.DataFrame,
    bin_minutes: int = 5,
) -> pd.DataFrame:
    """Анализ замещения блюд и перетока спроса в соседние кафе."""
    start_m, end_m = 10 * 60 + 30, 15 * 60 + 45
    grid = np.arange(start_m, end_m + 1, bin_minutes)
    c_sub = caf_df[(caf_df["minute_of_day"] >= start_m) & (caf_df["minute_of_day"] <= end_m)].copy()
    c_sub["bin"] = ((c_sub["minute_of_day"] - start_m) // bin_minutes) * bin_minutes + start_m
    a_sub = adj_df[(adj_df["minute_of_day"] >= start_m) & (adj_df["minute_of_day"] <= end_m)].copy()
    a_sub["bin"] = ((a_sub["minute_of_day"] - start_m) // bin_minutes) * bin_minutes + start_m
    stol_load = (
        c_sub.groupby("bin")["receipt_id"]
        .nunique()
        .reindex(grid, fill_value=0)
        .rolling(3, center=True, min_periods=1)
        .mean()
        .to_numpy(dtype=float)
    )
    rows = []
    for _, r in map_df.iterrows():
        cd = r["cafeteria_dish"]
        ad = r["cafe_dish"]
        if pd.isna(cd) or pd.isna(ad):
            continue
        sc = (
            c_sub[c_sub["dish"] == cd]
            .groupby("bin")["quantity"]
            .sum()
            .reindex(grid, fill_value=0)
            .rolling(3, center=True, min_periods=1)
            .mean()
            .to_numpy(dtype=float)
        )
        sa = (
            a_sub[a_sub["dish"] == ad]
            .groupby("bin")["quantity"]
            .sum()
            .reindex(grid, fill_value=0)
            .rolling(3, center=True, min_periods=1)
            .mean()
            .to_numpy(dtype=float)
        )
        _, blag, bcorr = _cross_corr_df(sc, sa, bin_minutes)
        _, lag_load, corr_load = _cross_corr_df(stol_load, sa, bin_minutes)
        if bcorr == 0.0:
            blag = 0
        if corr_load == 0.0:
            lag_load = 0
        qty_caf = int(caf_df[caf_df["dish"] == cd]["quantity"].sum())
        qty_adj = int(adj_df[adj_df["dish"] == ad]["quantity"].sum())
        raw_p_caf = caf_df[caf_df["dish"] == cd]["unit_price_rub"].mean()
        raw_p_adj = adj_df[adj_df["dish"] == ad]["unit_price_rub"].mean()
        price_caf = 0.0 if pd.isna(raw_p_caf) else float(raw_p_caf)
        price_adj = 0.0 if pd.isna(raw_p_adj) else float(raw_p_adj)
        peak_mask = (grid >= 12 * 60 + 30) & (grid <= 13 * 60 + 40)
        cafe_share_peak = sa[peak_mask].sum() / max(1e-6, sc[peak_mask].sum() + sa[peak_mask].sum()) * 100
        rows.append(
            {
                "Блюдо столовой": cd,
                "Аналог в кафе": ad,
                "Цена столовая (₽)": int(round(price_caf)),
                "Цена кафе (₽)": int(round(price_adj)),
                "Переплата студента (₽)": int(round(price_adj - price_caf)),
                "Продано в столовой": qty_caf,
                "Ушло в кафе (аналог)": qty_adj,
                "Корр. с загрузкой столовой": round(corr_load, 3),
                "Лаг от нагрузки (мин)": lag_load,
                "Лаг по паре (мин)": blag,
                "Корреляция пары": round(bcorr, 3),
                "Доля кафе в пик (%)": round(cafe_share_peak, 1),
            }
        )
    if not rows:
        return pd.DataFrame(
            columns=[
                "Блюдо столовой",
                "Аналог в кафе",
                "Ушло в кафе (аналог)",
                "Корр. с загрузкой столовой",
            ]
        )
    return pd.DataFrame(rows).sort_values("Ушло в кафе (аналог)", ascending=False)


def evaluate_balancing_rule(
    dow: int,
    time_str: str,
    stol_wait: float,
    cafe_wait: float,
    stock_left: int,
) -> dict:
    """Rule-based движок балансировки потоков."""
    m = str_to_min(time_str)
    is_peak_window = 12 * 60 + 30 <= m <= 13 * 60 + 40
    is_friday = dow == 4
    if (is_peak_window and stol_wait >= 5.0) or stol_wait >= 6.5:
        if cafe_wait < 4.0 and cafe_wait + 1.0 < stol_wait:
            return {
                "rule": "R1 — Перенаправление быстрого спроса в кафе",
                "severity": "warning",
                "manager": (
                    "Открыть доп. кассу; переключить быстрые позиции (суп/салат/сэндвич) "
                    "в соседние кафе; активировать пуш на предзаказ до 13:00 или после 13:50."
                ),
                "student": (
                    f"В столовой очередь ~{stol_wait:.1f} мин. Сейчас быстрее в соседнем кафе "
                    f"(~{cafe_wait:.1f} мин) или по предзаказу в столовой (+5–6 Б «Пряник»)."
                ),
                "effect": "Снижение очереди столовой на 30–35% без потери общей выручки кампуса.",
            }
        return {
            "rule": "R2 — Перегруз всех точек (сдвиг спроса по времени)",
            "severity": "error",
            "manager": (
                "Вынести экспресс-комбо на отдельную стойку; включить повышенный бонус +6 Б «Пряник» "
                "и скидку 15% за перенос обеда на 13:50–15:00."
            ),
            "student": (
                f"Перегружены и столовая (~{stol_wait:.1f} мин), и кафе (~{cafe_wait:.1f} мин). "
                "Оформите предзаказ до 13:00 (+5 Б) или на 13:50+ — получите скидку 15% и +6 Б."
            ),
            "effect": "Сглаживание пика на 20–25% и удержание 12–18 чеков в контуре кампуса.",
        }
    if m >= 13 * 60 + 45 and stock_left >= 6:
        disc = 30 if is_friday else 25
        return {
            "rule": "R3 — «Счастливый час» после пика",
            "severity": "success",
            "manager": (
                f"Запустить авто-скидку -{disc}% на готовые блюда ({stock_left} порц.) "
                "и отправить уведомление студентам ближайших корпусов."
            ),
            "student": (
                f"Действует «Счастливый час»: скидка -{disc}% на готовые блюда в столовой "
                f"(очередь ~{stol_wait:.1f} мин) и +6 Б «Пряник»."
            ),
            "effect": "Равномерная загрузка зала после 13:45 и рост оборачиваемости.",
        }
    if m < 13 * 60:
        return {
            "rule": "R0-Утро — Стимулирование обеда и предзаказа до 13:00",
            "severity": "info",
            "manager": "Поддерживать стандартную раздачу; таргетировать пуш на корпуса СЭИ, УрбаС и ИнПИТ.",
            "student": f"Свободно (~{stol_wait:.1f} мин). Оформите предзаказ или пообедайте до 13:00 со скидкой по зачётке и +5 Б «Пряник».",
            "effect": "Сдвиг 10–15% обеденного потока на утренние часы.",
        }
    return {
        "rule": "R0 — Штатный режим (сбалансированная нагрузка)",
        "severity": "info",
        "manager": "Поддерживать базовый ритм раздачи и приём предзаказов.",
        "student": f"В столовой свободно (~{stol_wait:.1f} мин). Можно спокойно пообедать без переплаты в кафе.",
        "effect": "Стабильная оборачиваемость зала.",
    }


def build_next_week_rules_table(caf_df: pd.DataFrame) -> pd.DataFrame:
    """Таблица правил балансировки потоков на следующую неделю (30 ноя – 4 дек 2026)."""
    hm_svc = compute_service_heatmap(caf_df)
    rows = []
    for _date_str, dow, label in FORECAST_DATES:
        day_name = DOW_LABELS[dow]
        peak_12 = float(hm_svc.loc[day_name, "12:00"]) if day_name in hm_svc.index else 6.0
        peak_13 = float(hm_svc.loc[day_name, "13:00"]) if day_name in hm_svc.index else 5.5
        peak_wait = max(peak_12, peak_13)
        rows.append(
            {
                "Дата и день": label,
                "Окно": "08:00–12:30 (до пика)",
                "Условие": "Свободные кассы (очередь < 3 мин)",
                "Рекомендация (правило)": "Пряник (+5 Б): ранний обед или предзаказ до 13:00 со скидкой 10–20%",
                "Списания и выручка": "Сдвиг 12–15% потока из пика, +3–5 чек/день",
            }
        )
        if dow in (1, 2, 3):
            rule_peak = (
                "Открыть доп. кассу; быстрые позиции (суп/салат/сэндвич) перевести в кафе; "
                "предзаказ на 13:50+ (+6 Б), за невыкуп -12 Б"
            )
            eff_peak = f"Очередь {peak_wait:.1f} -> ~3.8 мин (-35%), возврат 8–12 чеков"
        elif dow == 0:
            rule_peak = "Предзаказ на 13:50+ (+6 Б), направление быстрого спроса в Кафе у входа"
            eff_peak = f"Очередь {peak_wait:.1f} -> 4.1 мин, удержание 6–9 чеков"
        else:
            rule_peak = "Умеренная нагрузка: комбо «Суп + Горячее» по цене столовой"
            eff_peak = "Удержание 10–14 чеков в столовой"
        rows.append(
            {
                "Дата и день": label,
                "Окно": "12:30–13:40 (пик)",
                "Условие": f"Пиковая нагрузка (очередь {peak_wait:.1f} мин)",
                "Рекомендация (правило)": rule_peak,
                "Списания и выручка": eff_peak,
            }
        )
        disc = 30 if dow == 4 else 25
        rows.append(
            {
                "Дата и день": label,
                "Окно": "13:50–15:30 (после пика)",
                "Условие": "Спад потока, остаток готовых блюд к 15:00",
                "Рекомендация (правило)": f"Счастливый час: скидка -{disc}% на готовые блюда + 6 Б «Пряник»",
                "Списания и выручка": "Сокращение списаний на 50–65% (~6–9 порц./день)",
            }
        )
    return pd.DataFrame(rows)


def compute_menu_popularity(caf_df: pd.DataFrame, adj_df: pd.DataFrame) -> Tuple[Dict[str, int], Dict[str, int], str]:
    all_tx = pd.concat([caf_df[["date", "dish", "quantity"]], adj_df[["date", "dish", "quantity"]]], ignore_index=True)
    if all_tx.empty:
        return {}, {}, "Котлета с пюре"
    max_dt = all_tx["date"].max()
    week_start = max_dt - timedelta(days=6)
    month_pop = all_tx.groupby("dish")["quantity"].sum().to_dict()
    week_pop = all_tx[all_tx["date"] >= week_start].groupby("dish")["quantity"].sum().to_dict()
    caf_week = caf_df[caf_df["date"] >= week_start].groupby("dish")["quantity"].sum()
    dish_of_day = str(caf_week.idxmax()) if not caf_week.empty else "Котлета с пюре"
    return {k: int(v) for k, v in week_pop.items()}, {k: int(v) for k, v in month_pop.items()}, dish_of_day


def simulate_student_card_impact(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    map_df: pd.DataFrame,
    card_adoption_pct: int,
    offpeak_shift_pct: int,
    avg_card_discount_pct: int,
) -> dict:
    """Расчёт разгрузки пика, сокращения списаний к 15:00 и доп. выручки."""
    n_days = max(1, caf_df["date"].nunique())
    sp = compute_spillover_analysis(caf_df, adj_df)
    pk_m = sp["peak_stol_min"]
    peak_caf = caf_df[(caf_df["minute_of_day"] >= pk_m - 35) & (caf_df["minute_of_day"] <= pk_m + 35)]
    raw_wait = peak_caf["service_minutes"].mean() if not peak_caf.empty else 6.0
    base_peak_wait = 6.0 if pd.isna(raw_wait) or raw_wait <= 0 else float(raw_wait)
    effective_shift = (card_adoption_pct / 100.0) * (offpeak_shift_pct / 100.0)
    new_peak_wait = max(2.0, base_peak_wait * (1.0 - effective_shift * 1.45))
    mapped_cafe_dishes = set(map_df["cafe_dish"].unique())
    spillover_adj = adj_df[adj_df["dish"].isin(mapped_cafe_dishes)]
    raw_check = caf_df.groupby("receipt_id")["revenue"].sum().mean() if not caf_df.empty else 160.0
    avg_caf_check = 160.0 if pd.isna(raw_check) else float(raw_check)
    avg_unit_price = float(caf_df["unit_price_rub"].mean()) if not caf_df.empty else 150.0
    avg_food_cost_rate = 0.49
    daily_spillover_orders = spillover_adj["receipt_id"].nunique() / n_days
    return_rate = min(0.65, effective_shift * 1.8)
    returned_orders_day = daily_spillover_orders * return_rate
    added_revenue_day = returned_orders_day * avg_caf_check
    added_gross_profit_day = added_revenue_day * (1.0 - avg_food_cost_rate)
    daily_portions = caf_df["quantity"].sum() / n_days if not caf_df.empty else 75.0
    base_writeoff_day = max(5.0, daily_portions * 0.12)
    writeoff_cut_share = min(0.75, 0.25 + effective_shift * 1.35)
    saved_portions_day = base_writeoff_day * writeoff_cut_share
    saved_writeoff_rub_day = saved_portions_day * avg_unit_price * avg_food_cost_rate
    happy_hour_rev_day = saved_portions_day * avg_unit_price * 0.75
    daily_caf_revenue = caf_df["revenue"].sum() / n_days
    discounted_revenue_day = daily_caf_revenue * (effective_shift + 0.10 * (card_adoption_pct / 100.0))
    discount_cost_day = discounted_revenue_day * (avg_card_discount_pct / 100.0)
    return {
        "base_peak_wait": round(base_peak_wait, 1),
        "new_peak_wait": round(new_peak_wait, 1),
        "wait_reduction_pct": int(round((1 - new_peak_wait / base_peak_wait) * 100)),
        "returned_orders_day": round(returned_orders_day, 1),
        "base_writeoff_day": round(base_writeoff_day, 1),
        "saved_portions_day": round(saved_portions_day, 1),
        "writeoff_reduction_pct": int(round(writeoff_cut_share * 100)),
        "saved_writeoff_month": int(round(saved_writeoff_rub_day * 22)),
        "added_revenue_month": int(round((added_revenue_day + happy_hour_rev_day) * 22)),
        "discount_budget_month": int(round(discount_cost_day * 22)),
        "net_effect_month": int(round((added_gross_profit_day + saved_writeoff_rub_day - discount_cost_day) * 22)),
        "effective_shift_pct": round(effective_shift * 100, 1),
    }


def get_student_live_advice(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    current_time_str: str,
    tier_info: dict,
) -> dict:
    cur_m = str_to_min(current_time_str)
    wait_stol = None
    if not caf_df.empty and "service_minutes" in caf_df.columns:
        win_caf = caf_df[(caf_df["minute_of_day"] >= cur_m - 15) & (caf_df["minute_of_day"] <= cur_m + 15)]
        if not win_caf.empty:
            avg_wait = win_caf["service_minutes"].mean()
            if not pd.isna(avg_wait):
                wait_stol = round(float(avg_wait), 1)
    if wait_stol is None:
        if 12 * 60 + 30 <= cur_m <= 13 * 60 + 40:
            wait_stol = 8.2
        elif 11 * 60 + 30 <= cur_m < 12 * 60 + 30:
            wait_stol = 4.2
        elif cur_m >= 15 * 60 + 10:
            wait_stol = 1.8
        else:
            wait_stol = 2.4
    is_peak = (12 * 60 + 30 <= cur_m <= 13 * 60 + 40) or (wait_stol >= 5.0)
    is_offpeak = (not is_peak) and ((cur_m < 12 * 60 + 30) or (cur_m >= 13 * 60 + 45))
    is_happy_hour = cur_m >= 14 * 60
    if is_happy_hour and tier_info["early_writeoff_access"]:
        discount_now = max(25, tier_info["offpeak_discount_pct"] + 10)
    elif is_offpeak:
        discount_now = tier_info["offpeak_discount_pct"]
    else:
        discount_now = tier_info["social_discount_pct"]
    points_now = tier_info["points_per_offpeak"] if is_offpeak else 5
    cafe_waits = {}
    if not adj_df.empty:
        win_adj = adj_df[(adj_df["minute_of_day"] >= cur_m - 15) & (adj_df["minute_of_day"] <= cur_m + 15)]
        n_days = max(1, adj_df["date"].nunique())
        for loc in sorted(adj_df["location"].unique()):
            cnt = win_adj[win_adj["location"] == loc]["receipt_id"].nunique() / n_days
            cafe_waits[loc] = round(max(1.5, cnt * 0.55), 1)
    return {
        "wait_stol": wait_stol,
        "cafe_waits": cafe_waits,
        "is_peak": is_peak,
        "is_offpeak": is_offpeak,
        "is_happy_hour": is_happy_hour,
        "discount_now": discount_now,
        "points_now": points_now,
    }


def answer_menu_assistant(
    question: str,
    menu_items: List[dict],
    advice: dict,
    current_time: str,
) -> str:
    q = question.lower().strip()
    if not q:
        return "Задайте вопрос про блюда, состав, молочные продукты, халяль, цены, расписание пар или баллы."
    in_stock = [m for m in menu_items if m["stock"] > 0]
    if any(w in q for w in ["пар", "звонк", "распис"]):
        lines = ["**Расписание пар СГТУ (08:00–19:30):**"]
        for p in PAIRS_SCHEDULE:
            lines.append(f"- **{p['pair']}**: {p['start']}–{p['end']} (перемена: {p['break']}) — {p['load']}")
        return "\n".join(lines)
    if any(w in q for w in ["кнут", "пряник", "балл", "штраф"]):
        return (
            "**Система «Кнут и пряник»:** старт — 60 баллов. "
            "**Пряник (+):** обед или предзаказ до 13:00 (+5 Б), после 13:50 (+6 Б), серия 5 визитов (+15 Б). "
            "**Кнут (-):** поздняя отмена предзаказа (-8 Б), неубранный поднос (-10 Б), невыкуп (-12 Б), обход очереди (-15 Б). "
            "Ниже 55 баллов скидки ставятся на паузу."
        )
    if any(w in q for w in ["очеред", "когда", "пик", "быстр", "ждать"]):
        cafes_txt = ", ".join(f"{k} (~{v} мин)" for k, v in advice["cafe_waits"].items())
        return (
            f"Сейчас ({current_time}) в столовой ожидание ~**{advice['wait_stol']} мин**, "
            f"в соседних точках: {cafes_txt}. Главный пик — **13:00–13:40**. "
            f"Свободные окна со скидкой: **08:00–12:15** и **13:50–19:30**."
        )
    filtered = list(in_stock)
    notes = []
    if "без молок" in q or "лактоз" in q or "молоч" in q:
        filtered = [m for m in filtered if "Молочное" not in m["allergens"]]
        notes.append("без молочного")
    if "халял" in q:
        filtered = [m for m in filtered if m["halal"]]
        notes.append("халяль")
    if "дешев" in q or "бюджет" in q or "150" in q:
        filtered = [m for m in filtered if m["final_price"] <= 160]
        filtered.sort(key=lambda x: x["final_price"])
        notes.append("до 160 ₽")
    if "калор" in q or "легк" in q or "лёгк" in q:
        filtered.sort(key=lambda x: x["kcal"])
        notes.append("меньше калорий")
    exact = [m for m in menu_items if m["name"].lower() in q]
    if exact:
        m = exact[0]
        dairy_txt = "содержит молочное" if "Молочное" in m["allergens"] else "без молочного"
        halal_txt = "халяль" if m["halal"] else "не халяль"
        st_txt = f"в наличии {m['stock']} шт." if m["stock"] > 0 else "сейчас нет в наличии"
        return (
            f"**{m['name']}** ({m['location']}) — **{m['final_price']} ₽** ({st_txt}). "
            f"Калорийность: **{m['kcal']} ккал**, {dairy_txt}, {halal_txt}. "
            f"Состав: {', '.join(m['ingredients'])}. Время: ~**{m['total_min']} мин**."
        )
    if not filtered:
        return "По заданным условиям среди блюд в наличии ничего не найдено. Попробуйте изменить фильтры."
    top = filtered[:4]
    title = f"Подборка ({', '.join(notes)})" if notes else "Рекомендуемые блюда в наличии"
    lines = [f"**{title}:**"]
    for m in top:
        lines.append(f"- **{m['name']}** ({m['location']}) — **{m['final_price']} ₽**, {m['kcal']} ккал, ~{m['total_min']} мин")
    return "\n".join(lines)


# ==========================================
# 5. ВИЗУАЛИЗАЦИЯ (НОВАЯ ПАЛИТРА + ПОЧИНЕННАЯ ТЁМНАЯ ТЕМА)
# ==========================================
def _is_dark() -> bool:
    return st.session_state.get("ui_theme", "light") == "dark"


def _style_fig(fig: go.Figure, height: int = 350) -> go.Figure:
    dark = _is_dark()
    txt_col = "#F5ECE4" if dark else "#3E322C"
    muted_col = "#C8B8AC" if dark else "#78685E"
    paper_bg = "#261F1C" if dark else "#FFFFFF"
    plot_bg = "#1F1917" if dark else "#FCF9F6"
    grid_col = "rgba(245,236,228,0.10)" if dark else "rgba(74,59,51,0.09)"
    zero_col = "rgba(245,236,228,0.22)" if dark else "rgba(74,59,51,0.18)"
    hover_bg = "#332925" if dark else "#FFFFFF"
    hover_border = "#9A7A65" if dark else "#D8C9BC"
    ann_bg = "rgba(51,41,37,0.92)" if dark else "rgba(255,250,245,0.95)"
    has_heatmap = any(tr.type == "heatmap" for tr in fig.data)
    has_bar = any(tr.type == "bar" for tr in fig.data)
    is_hbar = any(tr.type == "bar" and getattr(tr, "orientation", None) == "h" for tr in fig.data)
    fig.update_layout(
        template="plotly_dark" if dark else "plotly_white",
        height=height,
        paper_bgcolor=paper_bg,
        plot_bgcolor=plot_bg,
        margin=dict(l=24, r=24, t=56, b=30),
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", color=txt_col, size=12),
        title=dict(font=dict(color=txt_col, size=15), x=0.01, xanchor="left"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.03, xanchor="right", x=1,
            font=dict(color=txt_col, size=12), bgcolor="rgba(0,0,0,0)",
            itemsizing="constant",
        ),
        bargap=0.28,
        bargroupgap=0.14,
        dragmode=False,
        hovermode="closest",
        hoverlabel=dict(bgcolor=hover_bg, bordercolor=hover_border, font=dict(color=txt_col, size=12)),
        clickmode="none",
    )
    if has_bar:
        try:
            fig.update_layout(barcornerradius=8)
        except Exception:
            pass
    fig.update_xaxes(
        fixedrange=True,
        showline=False,
        showgrid=(not has_heatmap) and (is_hbar or not has_bar),
        gridcolor=grid_col,
        griddash="dot",
        zeroline=False,
        zerolinecolor=zero_col,
        tickfont=dict(color=muted_col if not has_heatmap else txt_col, size=11.5),
        title_font=dict(color=muted_col, size=12),
    )
    fig.update_yaxes(
        fixedrange=True,
        showline=False,
        showgrid=(not has_heatmap) and (not is_hbar),
        gridcolor=grid_col,
        griddash="dot",
        zeroline=False,
        zerolinecolor=zero_col,
        tickfont=dict(color=txt_col if is_hbar or has_heatmap else muted_col, size=11.5),
        title_font=dict(color=muted_col, size=12),
    )
    if fig.layout.annotations:
        fig.update_annotations(
            font=dict(color=txt_col, size=11),
            bgcolor=ann_bg,
            bordercolor=hover_border,
            borderwidth=1,
            borderpad=4,
        )
    for tr in fig.data:
        if tr.type == "bar":
            tr.update(textfont=dict(color=txt_col, size=11.5), cliponaxis=False)
        elif tr.type == "heatmap":
            tr.update(
                xgap=4,
                ygap=4,
                textfont=dict(size=12),
                hovertemplate="День: %{y}<br>Время: %{x}<br>Значение: <b>%{z}</b><extra></extra>",
            )
            fig.update_coloraxes(
                colorbar=dict(
                    thickness=10,
                    len=0.84,
                    outlinewidth=0,
                    tickfont=dict(color=muted_col, size=10.5),
                    title=dict(font=dict(color=muted_col, size=11)),
                )
            )
    return fig


def _render_static_chart(fig: go.Figure, height: int = 350) -> None:
    styled = _style_fig(fig, height)
    for kwargs in (
        {"width": "stretch", "config": STATIC_PLOT_CONFIG, "theme": None},
        {"use_container_width": True, "config": STATIC_PLOT_CONFIG, "theme": None},
        {"use_container_width": True, "config": STATIC_PLOT_CONFIG},
    ):
        try:
            st.plotly_chart(styled, **kwargs)
            return
        except Exception:
            continue


def _render_table(df: pd.DataFrame) -> None:
    """Стилизованная HTML-таблица: приглушённый тёмный тон для комфортного чтения в обеих темах."""
    if df is None or df.empty:
        st.caption("Нет данных для отображения.")
        return
    dark = _is_dark()
    if dark:
        wrap_bg, hdr_bg, hdr_txt = "#221F1D", "#36302C", "#F8CBAD"
        row_even, row_odd, row_hover = "#262321", "#2E2A27", "#383330"
        cell_txt, brd = "#EFEAE5", "#433C38"
    else:
        wrap_bg, hdr_bg, hdr_txt = "#ECE6DF", "#5A514C", "#FAF7F4"
        row_even, row_odd, row_hover = "#F2ECE6", "#E8E0D7", "#E3D6C9"
        cell_txt, brd = "#352F2C", "#D5CAC0"
    ths = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    trs = []
    for r_idx, row in enumerate(df.itertuples(index=False, name=None)):
        bg = row_even if r_idx % 2 == 0 else row_odd
        tds = "".join(f"<td>{html.escape('—' if pd.isna(v) else str(v))}</td>" for v in row)
        trs.append(f'<tr style="background:{bg};">{tds}</tr>')
    tbl_html = f"""
    <div class="sgtu-tbl-wrap" style="background:{wrap_bg};border:1px solid {brd};border-radius:12px;overflow-x:auto;margin:6px 0 10px 0;">
      <table class="sgtu-tbl" style="width:100%;border-collapse:collapse;font-size:13.5px;color:{cell_txt};">
        <thead>
          <tr style="background:{hdr_bg};color:{hdr_txt};">{ths}</tr>
        </thead>
        <tbody>{''.join(trs)}</tbody>
      </table>
    </div>
    <style>
      .sgtu-tbl th {{ padding:10px 12px; text-align:left; font-weight:700; border-bottom:2px solid {BRAND_TERRA}; white-space:nowrap; }}
      .sgtu-tbl td {{ padding:8px 12px; border-bottom:1px solid {brd}; vertical-align:top; line-height:1.4; }}
      .sgtu-tbl tbody tr:hover {{ background:{row_hover} !important; }}
    </style>
    """
    st.markdown(tbl_html, unsafe_allow_html=True)


def _apply_time_xaxis(fig: go.Figure, title: str = "Время суток") -> None:
    tickvals = list(range(10 * 60 + 30, 15 * 60 + 46, 30))
    ticktext = [min_to_str(m) for m in tickvals]
    fig.update_xaxes(tickvals=tickvals, ticktext=ticktext, title=title, fixedrange=True)


def _init_app_state() -> None:
    if "ui_theme" not in st.session_state:
        st.session_state.ui_theme = "light"
    if "active_role" not in st.session_state:
        st.session_state.active_role = "admin"
    if "pending_toasts" not in st.session_state:
        st.session_state.pending_toasts = []
    if "active_student_tab" not in st.session_state:
        st.session_state.active_student_tab = "menu"
    if "active_admin_tab" not in st.session_state:
        st.session_state.active_admin_tab = "lag"
    if "students_db" not in st.session_state:
        st.session_state.students_db = [dict(s, favorites=list(s["favorites"])) for s in DEFAULT_STUDENTS]
    if "logged_zachetka" not in st.session_state:
        st.session_state.logged_zachetka = None
    if "menu_stock" not in st.session_state:
        st.session_state.menu_stock = {m["name"]: m["stock"] for m in MENU_CATALOG}
    if "menu_ratings" not in st.session_state:
        st.session_state.menu_ratings = {m["name"]: [m["rating_sum"], m["rating_cnt"]] for m in MENU_CATALOG}
    if "user_rated" not in st.session_state:
        st.session_state.user_rated = {}
    if "cart" not in st.session_state:
        st.session_state.cart = []
    if "orders_history" not in st.session_state:
        st.session_state.orders_history = []
    if "carrot_stick_log" not in st.session_state:
        st.session_state.carrot_stick_log = [
            {"Время": "11:10", "Зачётка": "260101", "Корпус": "ИнПИТ", "Студент": "Соколов А.С.", "Событие": "П-1: Обед / предзаказ до 13:00", "Баллы": "+5 Б"},
            {"Время": "13:15", "Зачётка": "260110", "Корпус": "ИнПИТ", "Студент": "Захарова Ю.И.", "Событие": "К-1: Поздняя отмена в пик", "Баллы": "-8 Б"},
            {"Время": "14:15", "Зачётка": "260102", "Корпус": "СЭИ", "Студент": "Кузнецова А.П.", "Событие": "П-2: Обед после 14:00", "Баллы": "+6 Б"},
        ]


def _notify(message: str) -> None:
    """Откладывает уведомление: показывается st.toast на следующем рендере (без верхней плашки)."""
    st.session_state.setdefault("pending_toasts", []).append(message)


def render_sidebar_nav(tab_specs: List[Tuple[str, str]], state_key: str) -> str:
    """Вертикальные вкладки на боковой панели с сохранением состояния и выдвижением при наведении."""
    valid_ids = [tid for tid, _ in tab_specs]
    if st.session_state.get(state_key) not in valid_ids:
        st.session_state[state_key] = valid_ids[0]
    current = st.session_state[state_key]
    for tid, lbl in tab_specs:
        is_act = tid == current
        if st.button(
            lbl,
            key=f"sidenav_{state_key}_{tid}",
            type="primary" if is_act else "secondary",
            use_container_width=True,
        ):
            if tid != current:
                st.session_state[state_key] = tid
                st.rerun()
    return st.session_state[state_key]


def _render_carrot_stick_banner(current_time: str, peak_str: str) -> None:
    """Короткий блок правил «Кнут и пряник» — только на экране входа (без expander: правила ушли в сайдбар)."""
    dark = _is_dark()
    cur_m = str_to_min(current_time)
    is_peak_now = 12 * 60 + 30 <= cur_m <= 13 * 60 + 40
    logged = st.session_state.get("logged_zachetka")
    stu = next((s for s in st.session_state.students_db if s["zachetka"] == logged), None) if (logged and logged != "GUEST") else None
    bg = "#28201C" if dark else "#FFFBF7"
    brd = "#5D4A3F" if dark else "#E2CBB7"
    card_bg = "#201916" if dark else "#FFFFFF"
    card_brd = "#4A3B33" if dark else "#EAE0D6"
    txt = "#F5ECE4" if dark else "#3E322C"
    sub = "#C8B8AC" if dark else "#6E5E54"
    plus_bg, plus_fg = ("#433127", "#F8CBAD") if dark else ("#F5E3D3", "#7D482A")
    minus_bg, minus_fg = ("#4B2924", "#F5A896") if dark else ("#FCE5E0", "#9E3B27")
    if stu is not None:
        t_inf = get_student_tier(stu["bonuses"], stu["benefit"], stu["campus_score"])
        status_pill = f"Рейтинг {stu['campus_score']}/100 · {t_inf['status_short']}"
    else:
        status_pill = "Старт 60 баллов · скидка до 30%"
    time_pill = f"{current_time} — пик, лучше предзаказ" if is_peak_now else f"{current_time} — свободное окно"
    st.markdown(
        f"""
        <div style="background:{bg};border:1px solid {brd};border-left:4px solid {BRAND_TERRA};
                    border-radius:14px;padding:12px 16px;margin:4px 0 10px 0;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
                <span style="font-size:16px;font-weight:800;color:{txt};">
                    Система «Кнут и пряник» — обед без очереди и со скидкой
                </span>
                <span style="font-size:12px;color:{sub};font-weight:600;">
                    {time_pill} · <b>{status_pill}</b>
                </span>
            </div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(220px, 1fr));gap:8px;">
                <div style="background:{card_bg};border:1px solid {card_brd};border-radius:10px;padding:8px 11px;">
                    <span style="background:{plus_bg};color:{plus_fg};padding:1px 6px;border-radius:6px;font-size:11px;font-weight:700;">Пряник: +5…+15 Б</span>
                    <div style="font-size:12.5px;color:{sub};margin-top:4px;">
                        Обед или предзаказ до 13:00 и после 13:50 даёт скидку 10–30% и быструю выдачу.
                    </div>
                </div>
                <div style="background:{card_bg};border:1px solid {card_brd};border-radius:10px;padding:8px 11px;">
                    <span style="background:{minus_bg};color:{minus_fg};padding:1px 6px;border-radius:6px;font-size:11px;font-weight:700;">Кнут: -8…-15 Б</span>
                    <div style="font-size:12.5px;color:{sub};margin-top:4px;">
                        Невыкуп, поздняя отмена или оставленный поднос снижают баллы. Ниже 55 — скидка на паузе.
                    </div>
                </div>
                <div style="background:{card_bg};border:1px solid {card_brd};border-radius:10px;padding:8px 11px;">
                    <span style="background:{plus_bg};color:{plus_fg};padding:1px 6px;border-radius:6px;font-size:11px;font-weight:700;">Пик по данным: ~{peak_str}</span>
                    <div style="font-size:12.5px;color:{sub};margin-top:4px;">
                        В пик оформляйте предзаказ в разделе «Заказ», а после 14:00 забирайте готовые блюда со скидкой.
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_rules_expander() -> None:
    """Полные правила и лог баллов — свёрнуто в сайдбаре (доступно с любой вкладки)."""
    with st.expander("Баллы и правила («Кнут и пряник»)", expanded=False):
        st.markdown("**Критерии начисления и списания:**")
        _render_table(pd.DataFrame(CARROT_STICK_CRITERIA))
        st.markdown("**Последние события:**")
        _render_table(pd.DataFrame(st.session_state.carrot_stick_log[:6]))


def _apply_theme_css() -> None:
    dark = _is_dark()
    if dark:
        scheme = "dark"
        app_bg, side_bg, card_bg = "#1A1513", "#221C19", "#28211E"
        input_bg, border_c = "#332A26", "#54453E"
        text_c, muted_c = "#F5ECE4", "#C8B8AC"
        tab_bg, tab_txt = "#28211E", "#C8B8AC"
        btn_sec_bg, btn_sec_txt = "#362C27", "#F5ECE4"
        alert_bg, alert_border = "#302621", BRAND_TERRA
        delta_bg, delta_txt = "#3D3029", BRAND_PEACH
        tab_active = BRAND_PEACH
        tag_bg = "#463730"
        strip_bg = "#2E2622"          
    else:
        scheme = "light"
        app_bg, side_bg, card_bg = "#F9F5F1", "#FFFFFF", "#FFFFFF"
        input_bg, border_c = "#FFFFFF", "#E3D6CB"
        text_c, muted_c = "#3E322C", "#78685E"
        tab_bg, tab_txt = "#FBF8F5", "#78685E"
        btn_sec_bg, btn_sec_txt = "#FFFFFF", "#3E322C"
        alert_bg, alert_border = BRAND_CREAM, "#DFC8B6"
        delta_bg, delta_txt = BRAND_CREAM, "#7D4E33"
        tab_active = BRAND_TERRA
        tag_bg = BRAND_CREAM
        strip_bg = "#FFF7F0"          
    st.markdown(
        f"""
        <style>
        :root, .stApp {{
            color-scheme: {scheme} !important;
            --primary-color: {BRAND_TERRA} !important;
            --background-color: {app_bg} !important;
            --secondary-background-color: {card_bg} !important;
            --text-color: {text_c} !important;
        }}
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
        [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stBottom"] {{
            background-color: {app_bg} !important;
            color: {text_c} !important;
        }}
        [data-testid="stSidebar"], [data-testid="stSidebar"] > div,
        [data-testid="stSidebarContent"] {{
            background-color: {side_bg} !important;
            border-right: 1px solid {border_c};
        }}
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4,
        [data-testid="stMarkdownContainer"] li,
        [data-testid="stCaptionContainer"],
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] label,
        .stRadio label p, .stSelectSlider label p, .stSlider label p {{
            color: {text_c} !important;
        }}
        /* Уведомления — тёплый кофе, без двойных рамок */
        [data-testid="stAlert"] {{
            background-color: {alert_bg} !important;
            border: 1px solid {alert_border} !important;
            border-left: 4px solid {BRAND_TERRA} !important;
            border-radius: 12px !important;
            color: {text_c} !important;
        }}
        [data-testid="stAlert"] > div {{
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
        }}
        [data-testid="stAlert"] p, [data-testid="stAlert"] span,
        [data-testid="stAlert"] strong {{ color: {text_c} !important; }}
        /* Поля ввода, поиск, selectbox и multiselect — 0% белого */
        .stApp [data-testid="stTextInputRootElement"],
        .stApp [data-testid="stTextInputRootElement"] > div,
        .stApp [data-testid="stTextInputRootElement"] input,
        .stApp div[data-baseweb="input"],
        .stApp div[data-baseweb="base-input"],
        .stApp div[data-baseweb="input"] input,
        .stApp div[data-baseweb="base-input"] input,
        .stApp [data-baseweb="select"],
        .stApp [data-baseweb="select"] div,
        .stApp [data-baseweb="select"] input,
        .stApp [class*="stSelectbox"] div:not(:has([data-testid="stWidgetLabel"])):has([role="combobox"]),
        .stApp [class*="stSelectbox"] div:not(:has([data-testid="stWidgetLabel"])):has([role="combobox"]) div,
        .stApp [class*="stMultiSelect"] div:not(:has([data-testid="stWidgetLabel"])):has([role="combobox"]),
        .stApp [class*="stMultiSelect"] div:not(:has([data-testid="stWidgetLabel"])):has([role="combobox"]) div,
        .stApp div:not(:has([data-testid="stWidgetLabel"])):has(> [role="combobox"]),
        .stApp div:not(:has([data-testid="stWidgetLabel"])):has(> [role="combobox"]) > div,
        .stApp div:not(:has([data-testid="stWidgetLabel"])):has(> div > [role="combobox"]),
        .stApp div:not(:has([data-testid="stWidgetLabel"])):has(> div > [role="combobox"]) > div,
        .stApp [role="combobox"] {{
            background-color: {input_bg} !important;
            background: {input_bg} !important;
            border-color: {border_c} !important;
            color: {text_c} !important;
            -webkit-text-fill-color: {text_c} !important;
        }}
        input::placeholder {{
            color: {muted_c} !important;
            -webkit-text-fill-color: {muted_c} !important;
            opacity: 1 !important;
        }}
        .stApp [data-baseweb="select"] span,
        .stApp [data-baseweb="select"] div,
        .stApp [class*="stSelectbox"] div:not(:has([data-testid="stWidgetLabel"])) span,
        .stApp [class*="stMultiSelect"] div:not(:has([data-testid="stWidgetLabel"])) span {{
            color: {text_c} !important;
            -webkit-text-fill-color: {text_c} !important;
        }}
        .stApp [data-baseweb="select"] svg,
        .stApp [data-baseweb="input"] svg,
        .stApp [class*="stSelectbox"] svg,
        .stApp [class*="stMultiSelect"] svg,
        .stApp div:not(:has([data-testid="stWidgetLabel"])):has([role="combobox"]) svg {{
            fill: {text_c} !important;
            color: {text_c} !important;
        }}
        /* Выбранные теги внутри multiselect */
        .stApp [class*="stMultiSelect"] [data-baseweb="tag"],
        .stApp [data-baseweb="select"] [data-baseweb="tag"],
        .stApp [data-baseweb="tag"] {{
            background-color: {tag_bg} !important;
            background: {tag_bg} !important;
            border: 1px solid {BRAND_TERRA} !important;
            color: {text_c} !important;
        }}
        .stApp [data-baseweb="tag"] span,
        .stApp [data-baseweb="tag"] svg {{
            color: {text_c} !important;
            fill: {text_c} !important;
            -webkit-text-fill-color: {text_c} !important;
        }}
        /* Системные всплывающие уведомления (toast) и порталы выпадающих меню */
        [data-testid="stToastContainer"] [data-testid="stToast"],
        [data-testid="stToast"] {{
            background-color: {alert_bg} !important;
            background: {alert_bg} !important;
            border: 1px solid {BRAND_TERRA} !important;
            color: {text_c} !important;
            border-radius: 12px !important;
        }}
        [data-testid="stToast"] *,
        [data-testid="stToast"] svg {{
            color: {text_c} !important;
            fill: {text_c} !important;
            -webkit-text-fill-color: {text_c} !important;
        }}
        [data-baseweb="popover"], [data-baseweb="popover"] > div,
        [data-testid="stPopoverBody"], [data-baseweb="menu"],
        [data-testid="stSelectboxVirtualDropdown"],
        [data-testid="stSelectboxVirtualDropdownEmpty"],
        ul[role="listbox"], ul[role="listbox"] li,
        [role="listbox"], [role="option"] {{
            background-color: {card_bg} !important;
            border-color: {border_c} !important;
            color: {text_c} !important;
        }}
        ul[role="listbox"] li:hover, li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {{
            background-color: {input_bg} !important;
        }}
        [data-testid="stPopover"] > button, [data-testid="stPopoverButton"] {{
            background-color: {btn_sec_bg} !important;
            color: {btn_sec_txt} !important;
            border: 1px solid {border_c} !important;
            border-radius: 10px !important;
        }}
        [data-testid="stPopover"] > button *, [data-testid="stPopoverButton"] * {{
            color: {btn_sec_txt} !important;
            fill: {btn_sec_txt} !important;
        }}
        [data-testid="stExpander"], [data-testid="stExpander"] details,
        [data-testid="stExpander"] details > summary,
        [data-testid="stExpander"] details > div,
        [data-testid="stExpanderDetails"] {{
            background-color: {card_bg} !important;
            border-color: {border_c} !important;
            color: {text_c} !important;
            border-radius: 12px !important;
        }}
        [data-testid="stExpander"] summary *, [data-testid="stExpander"] summary svg {{
            color: {text_c} !important;
            fill: {text_c} !important;
        }}
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {input_bg} !important;
            border: 1px dashed {BRAND_TERRA} !important;
            color: {text_c} !important;
        }}
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] small {{ color: {muted_c} !important; }}
        [data-testid="stFileUploaderDropzone"] button {{
            background-color: {btn_sec_bg} !important;
            color: {btn_sec_txt} !important;
            border: 1px solid {border_c} !important;
        }}
        /* Метрики (KPI) — компактные, контрастны в обеих темах */
        [data-testid="stMetric"] {{
            display: block !important;
            visibility: visible !important;
            background-color: {card_bg} !important;
            border: 1px solid {border_c} !important;
            border-top: 3px solid {BRAND_TERRA} !important;
            border-radius: 14px !important;
            padding: 10px 14px !important;
        }}
        [data-testid="stMetricLabel"] p, [data-testid="stMetricLabel"] div {{
            color: {muted_c} !important;
        }}
        [data-testid="stMetricValue"] div {{
            color: {text_c} !important;
            font-size: 1.4rem !important;
            font-weight: 700 !important;
        }}
        [data-testid="stMetricDelta"] {{
            background-color: {delta_bg} !important;
            color: {delta_txt} !important;
            border-radius: 999px !important;
            padding: 2px 8px !important;
        }}
        [data-testid="stMetricDelta"] div, [data-testid="stMetricDelta"] svg {{
            color: {delta_txt} !important;
            fill: {delta_txt} !important;
        }}
        /* Компактные чипы статуса студента */
        .sgtu-chip {{
            background: {tag_bg};
            border: 1px solid {border_c};
            color: {text_c};
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            white-space: nowrap;
        }}
             /* === ЯРКИЕ АКЦЕНТЫ В КОФЕЙНОЙ ТЕМЕ === */
     /* Градиентная линия-акцент сверху контента */
     .sgtu-accent-line {{
         height: 4px;
         border-radius: 999px;
         margin: 2px 0 10px 0;
         background: linear-gradient(90deg, {BRAND_PEACH} 0%, {BRAND_TERRA} 45%, {BRAND_MOCHA} 100%);
         box-shadow: 0 2px 10px rgba(184, 122, 86, 0.35);
     }}
     /* Пульсирующая точка пика */
     .sgtu-pulse {{
         display: inline-block;
         width: 9px; height: 9px;
         border-radius: 50%;
         background: {ACCENT_RED};
         margin-right: 7px;
         animation: sgtu-pulse 1.6s ease-out infinite;
     }}
     @keyframes sgtu-pulse {{
         0% {{ box-shadow: 0 0 0 0 rgba(168, 74, 50, 0.45); }}
         70% {{ box-shadow: 0 0 0 9px rgba(168, 74, 50, 0); }}
         100% {{ box-shadow: 0 0 0 0 rgba(168, 74, 50, 0); }}
     }}
     /* Градиентный чип (тtier / товар дня) */
     .sgtu-chip-accent {{
         background: linear-gradient(135deg, {BRAND_PEACH} 0%, {BRAND_TERRA} 100%);
         color: #3A2C25;
         padding: 2px 11px;
         border-radius: 999px;
         font-size: 12px;
         font-weight: 800;
         white-space: nowrap;
         box-shadow: 0 2px 8px rgba(184, 122, 86, 0.30);
     }}
     /* Статус-стрип как акцентная карточка */
     .sgtu-strip {{
         background: {strip_bg};
         border: 1px solid {border_c};
         border-left: 4px solid {BRAND_TERRA};
         border-radius: 12px;
         padding: 8px 14px;
         font-size: 13.5px;
         color: {text_c};
         box-shadow: 0 3px 12px rgba(74, 59, 51, 0.10);
     }}
     .sgtu-strip-sep {{ color: {muted_c}; margin: 0 8px; }}
     /* Primary-кнопки: персиковый градиент + тёплое свечение */
     .stButton > button[kind="primary"], [data-testid="stDownloadButton"] > button[kind="primary"] {{
         background: linear-gradient(135deg, {BRAND_PEACH} 0%, #F0B48C 100%) !important;
         box-shadow: 0 4px 14px rgba(184, 122, 86, 0.28) !important;
     }}
     .stButton > button[kind="primary"]:hover, [data-testid="stDownloadButton"] > button[kind="primary"]:hover {{
         background: linear-gradient(135deg, #FBDCC3 0%, {BRAND_PEACH} 100%) !important;
         box-shadow: 0 6px 18px rgba(184, 122, 86, 0.38) !important;
     }}
     /* Сайдбар: активная вкладка — градиентный персик */
     [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
         background: linear-gradient(135deg, {BRAND_PEACH} 0%, #EDAF85 100%) !important;
         color: #3A2C25 !important;
         border: 1px solid {BRAND_TERRA} !important;
     }}
     [data-testid="stSidebar"] .stButton > button[kind="primary"] p {{
         color: #3A2C25 !important;
     }}
        /* Плотный вертикальный ритм: меньше воздуха между блоками */
        [data-testid="stVerticalBlock"] {{ gap: 0.55rem !important; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{ padding: 10px 14px !important; }}
        /* Контейнеры, графики, кнопки и вкладки */
        .modebar-container, [data-testid="stElementToolbar"] {{ display: none !important; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {card_bg} !important;
            border: 1px solid {border_c} !important;
            border-radius: 16px !important;
        }}
        [data-testid="stPlotlyChart"] {{
            border-radius: 12px !important;
            overflow: hidden !important;
        }}
        [data-baseweb="radio"] > div:first-child {{
            background-color: {input_bg} !important;
            border-color: {BRAND_MOCHA} !important;
        }}
        .stButton > button[kind="primary"], [data-testid="stDownloadButton"] > button[kind="primary"] {{
            background-color: {BRAND_PEACH} !important;
            border: 1px solid {BRAND_TERRA} !important;
            border-radius: 10px !important;
            color: #3A2C25 !important;
            font-weight: 700 !important;
        }}
        .stButton > button[kind="primary"] p, [data-testid="stDownloadButton"] > button[kind="primary"] p {{
            background: transparent !important;
            border: none !important;
            color: #3A2C25 !important;
            font-weight: 700 !important;
        }}
        .stButton > button[kind="primary"]:hover, [data-testid="stDownloadButton"] > button[kind="primary"]:hover {{
            background-color: #EBB795 !important;
        }}
        .stButton > button[kind="secondary"], [data-testid="stDownloadButton"] > button[kind="secondary"] {{
            background-color: {btn_sec_bg} !important;
            color: {btn_sec_txt} !important;
            border: 1px solid {border_c} !important;
            border-radius: 10px !important;
        }}
        .stButton > button[kind="secondary"] p, [data-testid="stDownloadButton"] > button[kind="secondary"] p {{
            background: transparent !important;
            border: none !important;
            color: {btn_sec_txt} !important;
        }}
        .stTabs [data-baseweb="tab-list"] {{ gap: 6px; flex-wrap: wrap; }}
        .stTabs [data-baseweb="tab"] {{
            background-color: {tab_bg} !important;
            color: {tab_txt} !important;
            border-radius: 10px 10px 0 0;
            padding: 8px 14px;
            border: 1px solid {border_c};
        }}
        .stTabs [aria-selected="true"] {{
            border-bottom: 3px solid {tab_active} !important;
            color: {tab_active} !important;
            font-weight: 700;
        }}
        /* Боковая панель: выдвижение вкладок навигации при наведении */
        [data-testid="stSidebar"] .stButton {{
            padding-right: 12px !important;
            margin-bottom: 2px !important;
        }}
        [data-testid="stSidebar"] .stButton > button {{
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 10px 14px !important;
            border-radius: 12px !important;
            transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                        background-color 0.2s ease,
                        border-color 0.2s ease,
                        box-shadow 0.22s ease !important;
            will-change: transform;
        }}
        [data-testid="stSidebar"] .stButton > button > div {{
            justify-content: flex-start !important;
            width: 100% !important;
        }}
        [data-testid="stSidebar"] .stButton > button:hover {{
            transform: translateX(8px) !important;
            border-left: 4px solid {BRAND_TERRA} !important;
            box-shadow: 0 6px 16px rgba(42, 30, 24, 0.20) !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            transform: translateX(5px) !important;
            border-left: 4px solid {BRAND_DARK if not dark else BRAND_TERRA} !important;
            box-shadow: 0 4px 14px rgba(184, 122, 86, 0.26) !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{
            transform: translateX(10px) !important;
        }}
        /* Плавный микро-подъём для кнопок на главном экране */
        [data-testid="stMain"] .stButton > button {{
            transition: transform 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
        }}
        [data-testid="stMain"] .stButton > button:hover {{
            transform: translateY(-1px) !important;
            box-shadow: 0 5px 14px rgba(42, 30, 24, 0.14) !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _highlight_ingredients_html(ingredients: List[str], allergens: List[str]) -> str:
    dark = _is_dark()
    al_bg, al_fg = ("#472424", "#FCA5A5") if dark else ("#FEE2E2", "#B91C1C")
    parts = []
    has_dairy = "Молочное" in allergens
    dairy_kws = ALLERGEN_KEYWORDS.get("Молочное", [])
    for ing in ingredients:
        low = ing.lower()
        if has_dairy and any(k in low for k in dairy_kws):
            parts.append(f'<span style="background:{al_bg};color:{al_fg};padding:1px 6px;border-radius:4px;font-weight:600;">{ing}</span>')
        else:
            parts.append(ing)
    return ", ".join(parts)


def _build_enriched_menu(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    advice: dict,
    student: dict,
) -> Tuple[List[dict], str]:
    week_pop, month_pop, dish_of_day = compute_menu_popularity(caf_df, adj_df)
    top_week_names = {k for k, _ in sorted(week_pop.items(), key=lambda x: -x[1])[:3]}
    top_month_names = {k for k, _ in sorted(month_pop.items(), key=lambda x: -x[1])[:3]}
    favs = set(student.get("favorites", []))
    items = []
    for base in MENU_CATALOG:
        name = base["name"]
        stock = st.session_state.menu_stock.get(name, base["stock"])
        r_sum, r_cnt = st.session_state.menu_ratings.get(name, [base["rating_sum"], base["rating_cnt"]])
        rating = round(r_sum / max(1, r_cnt), 2)
        disc_pct = advice["discount_now"] if base["location"] == "Столовая" else 0
        final_price = int(round(base["base_price"] * (1 - disc_pct / 100.0)))
        queue_min = advice["wait_stol"] if base["location"] == "Столовая" else advice["cafe_waits"].get(base["location"], 2.0)
        total_min = int(round(base["prep_min"] + queue_min))
        items.append(
            {
                **base,
                "stock": stock,
                "rating": rating,
                "rating_cnt": r_cnt,
                "disc_pct": disc_pct,
                "final_price": final_price,
                "queue_min": queue_min,
                "total_min": total_min,
                "week_sales": week_pop.get(name, 0),
                "month_sales": month_pop.get(name, 0),
                "is_fav": name in favs,
                "is_day_dish": name == dish_of_day,
                "is_top_week": name in top_week_names,
                "is_top_month": name in top_month_names,
            }
        )
    return items, dish_of_day


def _render_pairs_schedule_block(current_time: str) -> None:
    """Расписание пар СГТУ и окон нагрузки (08:00–19:30)."""
    st.subheader("Расписание пар СГТУ и окон нагрузки (08:00–19:30)")
    st.info(f"Сейчас ({current_time}): {get_current_pair_status(current_time)}")
    df_pairs = pd.DataFrame(
        [
            {
                "Пара": p["pair"],
                "Время пары": f"{p['start']} – {p['end']}",
                "Перемена": p["break"],
                "Загруженность": p["load"],
                "Рекомендация": p["advice"],
            }
            for p in PAIRS_SCHEDULE
        ]
    )
    _render_table(df_pairs)


def _render_campus_buildings_charts(slots_df: pd.DataFrame, bld_df: pd.DataFrame) -> None:
    """Две диаграммы: нагрузка по слотам (до 19:30) и вклад 8 корпусов."""
    dark = _is_dark()
    c1, c2 = st.columns(2)
    with c1:
        low_c = "#6D5649" if dark else "#D9C3B0"
        mid_c = "#D89A72" if dark else BRAND_PEACH
        colors = [
            ACCENT_RED if "ПИК" in s else (low_c if p <= 25 else mid_c)
            for s, p in zip(slots_df["Этап учебного дня"], slots_df["Загрузка (%)"])
        ]
        line_colors = [
            "#D9725B" if "ПИК" in s else (BRAND_MOCHA if p <= 25 else BRAND_TERRA)
            for s, p in zip(slots_df["Этап учебного дня"], slots_df["Загрузка (%)"])
        ]
        fig_s = go.Figure(
            go.Bar(
                x=slots_df["Временной слот"],
                y=slots_df["Всего (чел.)"],
                marker=dict(color=colors, line=dict(color=line_colors, width=1.2)),
                text=[f"<b>{int(v)}</b><br>({int(round(p))}%)" for v, p in zip(slots_df["Всего (чел.)"], slots_df["Загрузка (%)"])],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Поток: %{y} чел.<extra></extra>",
            )
        )
        fig_s.update_layout(title="Поток 8 корпусов по времени (08:00–19:30)")
        fig_s.update_yaxes(title="Человек за слот", range=[0, int(slots_df["Всего (чел.)"].max() * 1.24)])
        _render_static_chart(fig_s, 350)
    with c2:
        bld_sorted = bld_df.sort_values("Пик после 3-й пары", ascending=True)
        n_b = len(bld_sorted)
        coffee_ramp = (
            ["#5C473C", "#6E5446", "#816250", "#96705A", "#AC7F64", "#C39172", "#DCA887", "#F8CBAD"]
            if dark
            else ["#E8D5C4", "#DFC2AA", "#D4AE90", "#C89A78", "#BC8561", "#A86E4B", "#8D593C", "#6E432C"]
        )
        bar_cols = [coffee_ramp[min(len(coffee_ramp) - 1, int(i * len(coffee_ramp) / max(1, n_b)))] for i in range(n_b)]
        fig_b = go.Figure(
            go.Bar(
                y=bld_sorted["Кратко"],
                x=bld_sorted["Пик после 3-й пары"],
                orientation="h",
                marker=dict(color=bar_cols, line=dict(color=BRAND_TERRA, width=0.8)),
                text=[f"<b>{v} чел.</b> ({s}%)" for v, s in zip(bld_sorted["Пик после 3-й пары"], bld_sorted["Доля в пике (%)"])],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Пик после 3-й пары: %{x} чел.<extra></extra>",
            )
        )
        fig_b.update_layout(title="Вклад 8 корпусов в пик (13:00–13:40)")
        fig_b.update_xaxes(title="Человек в пик", range=[0, int(bld_sorted["Пик после 3-й пары"].max() * 1.36)])
        _render_static_chart(fig_b, 350)


def _render_student_login(current_time: str, peak_str: str) -> Optional[dict]:
    students = st.session_state.students_db
    if st.session_state.logged_zachetka == "GUEST":
        if "guest_student" not in st.session_state:
            st.session_state.guest_student = {
                "zachetka": "ГОСТЬ",
                "fio": "Гостевой просмотр",
                "building": "Главный",
                "group": "Без авторизации",
                "benefit": "Гость (без льгот)",
                "campus_score": 60,
                "bonuses": 0,
                "offpeak_visits": 0,
                "favorites": [],
                "last_reason": "Войдите по зачётке для начисления баллов «Пряник»",
            }
        return st.session_state.guest_student
    if st.session_state.logged_zachetka:
        for s in students:
            if s["zachetka"] == st.session_state.logged_zachetka:
                return s
        st.session_state.logged_zachetka = None
    _render_carrot_stick_banner(current_time, peak_str)
    st.markdown("### Вход по номеру зачётной книжки")
    c1, c2 = st.columns([1.2, 1])
    with c1:
        with st.container(border=True):
            st.subheader("Авторизация студента СГТУ")
            z_input = st.text_input("Номер зачётной книжки:", placeholder="Например: 260101")
            if st.button("Войти по зачётке", type="primary", use_container_width=True):
                code = z_input.strip()
                found = next((s for s in students if s["zachetka"] == code), None)
                if found:
                    st.session_state.logged_zachetka = found["zachetka"]
                    _notify(f"Выполнен вход: {found['fio']}")
                    st.rerun()
                else:
                    st.error("Зачётка не найдена. Проверьте номер или зарегистрируйте новую справа.")
            if st.button("Открыть меню и очереди без входа", key="guest_login_btn", use_container_width=True):
                st.session_state.logged_zachetka = "GUEST"
                st.rerun()
            st.caption("Быстрый вход для демонстрации:")
            demo_cols = st.columns(3)
            for i, demo_s in enumerate(students[:3]):
                with demo_cols[i]:
                    if st.button(f"№ {demo_s['zachetka']}\n({demo_s['building']})", use_container_width=True):
                        st.session_state.logged_zachetka = demo_s["zachetka"]
                        st.rerun()
    with c2:
        with st.container(border=True):
            st.subheader("Регистрация новой зачётки")
            new_z = st.text_input("Новый номер зачётки", value=f"2601{11 + len(students) - len(DEFAULT_STUDENTS):02d}")
            new_fio = st.text_input("ФИО студента", placeholder="Иванов Иван Иванович")
            new_bld = st.selectbox("Корпус обучения:", [b["short"] for b in CAMPUS_BUILDINGS])
            new_grp = st.text_input("Учебная группа", value="Б-ИФСТ-11")
            new_ben = st.selectbox("Категория льготы", ["Стандарт (бюджет)", "Социальная льгота", "Повышенная стипендия", "Активист профкома"])
            if st.button("Зарегистрировать и войти", type="primary", use_container_width=True):
                zc = new_z.strip()
                if not zc or not new_fio.strip():
                    st.error("Заполните номер зачётки и ФИО.")
                elif any(s["zachetka"] == zc for s in students):
                    st.error("Такой номер зачётки уже зарегистрирован.")
                else:
                    students.append(
                        {
                            "zachetka": zc,
                            "fio": new_fio.strip(),
                            "building": new_bld,
                            "group": new_grp.strip() or "Б-ИФСТ-11",
                            "benefit": new_ben,
                            "campus_score": 60,
                            "bonuses": 50,
                            "offpeak_visits": 0,
                            "favorites": ["Борщ"],
                            "last_reason": "Базовый старт: 60 баллов (система «Кнут и пряник»)",
                        }
                    )
                    st.session_state.logged_zachetka = zc
                    _notify(f"Зачётка № {zc} ({new_bld}) зарегистрирована")
                    st.rerun()
    with st.expander("Список действующих зачёток по корпусам"):
        demo_tbl = pd.DataFrame(
            [
                {"Зачётка": s["zachetka"], "ФИО": s["fio"], "Корпус": s["building"], "Группа": s["group"], "Балл": s["campus_score"], "Бонусы": s["bonuses"]}
                for s in students
            ]
        )
        _render_table(demo_tbl)
    return None


def _render_dish_details(item: dict, extra_badges_html: str = "") -> None:
    """Состав, БЖУ и доп. бейджи — внутри popover «Детали»."""
    st.markdown(f"**Состав:** {_highlight_ingredients_html(item['ingredients'], item['allergens'])}")
    if extra_badges_html:
        st.markdown(f"<div style='display:flex;gap:5px;flex-wrap:wrap;'>{extra_badges_html}</div>", unsafe_allow_html=True)
    st.caption(
        f"Готовка {item['prep_min']} мин + очередь {item['queue_min']:.0f} мин · "
        f"БЖУ: {item['protein']}/{item['fat']}/{item['carbs']} · "
        f"Продажи: {item['week_sales']} за неделю / {item['month_sales']} за месяц"
    )


def _render_dish_card(item: dict, stu: dict, key_prefix: str, is_guest: bool = False, host=None) -> None:
    """Компактная карточка: суть на поверхности, состав и оценка — в popover."""
    dark = _is_dark()
    out_of_stock = item["stock"] <= 0
    border_col = ACCENT_RED if out_of_stock else (BRAND_TERRA if (item["is_fav"] and not is_guest) else ("#524A45" if dark else "#E3DBD4"))
    bg_col = ("#25211F" if out_of_stock else "#2B2725") if dark else ("#FAF7F4" if out_of_stock else "#FFFFFF")
    title_col = "#F5EFEA" if dark else "#4A4340"
    meta_col = "#B8AEA6" if dark else BRAND_GREY
    badges = []
    if item["is_fav"] and not is_guest:
        badges.append(f'<span style="background:{BRAND_PEACH};color:#3D3532;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">Избранное</span>')
    if item["is_day_dish"] and not out_of_stock:
                badges.append('<span class="sgtu-chip-accent">Товар дня</span>')
    if item["halal"]:
        b_bg, b_fg = ("#3A2F28", "#F2D3B8") if dark else ("#F5ECE4", "#6B4C38")
        badges.append(f'<span style="background:{b_bg};color:{b_fg};padding:2px 8px;border-radius:6px;font-size:11px;font-weight:600;">Халяль</span>')
    if "Молочное" in item["allergens"]:
        b_bg, b_fg = ("#472424", "#FCA5A5") if dark else ("#FEE2E2", "#B91C1C")
        badges.append(f'<span style="background:{b_bg};color:{b_fg};padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">Молочное</span>')
    else:
        b_bg, b_fg = ("#362B25", "#E8CBB2") if dark else ("#F3EAE1", "#5C4435")
        badges.append(f'<span style="background:{b_bg};color:{b_fg};padding:2px 8px;border-radius:6px;font-size:11px;font-weight:600;">Без молочного</span>')
    badges_html = "".join(badges[:2])
    extra_badges_html = "".join(badges[2:])
    if item["disc_pct"] > 0 and not out_of_stock and not is_guest:
        price_col = BRAND_PEACH if dark else BRAND_TERRA
        price_html = (
            f'<span style="text-decoration:line-through;color:{meta_col};font-size:12px;margin-right:5px;">{item["base_price"]} ₽</span>'
            f'<span style="color:{price_col};font-size:17px;font-weight:800;">{item["final_price"]} ₽</span>'
        )
    else:
        shown_price = item["base_price"] if is_guest else item["final_price"]
        price_html = f'<span style="color:{title_col};font-size:17px;font-weight:800;">{shown_price} ₽</span>'
    if out_of_stock:
        oos_bg, oos_fg, oos_brd = ("#472424", "#FCA5A5", "#7F2D2D") if dark else ("#FEE2E2", "#B91C1C", "#FCA5A5")
        stock_right_html = f'<span style="background:{oos_bg};color:{oos_fg};padding:3px 8px;border-radius:8px;font-size:11px;font-weight:800;border:1px solid {oos_brd};">Нет в наличии</span>'
    elif dark:
        stock_right_html = f'<span style="background:#383330;color:#F5EFEA;padding:2px 8px;border-radius:8px;font-size:11px;font-weight:600;">{item["stock"]} шт.</span>'
    else:
        stock_right_html = f'<span style="background:#F4EFEA;color:#4A4340;padding:2px 8px;border-radius:8px;font-size:11px;font-weight:600;">{item["stock"]} шт.</span>'
    ctx = host if host is not None else st.container(border=True)
    with ctx:
        st.markdown(
            f"""
            <div style="background:{bg_col};border-left:4px solid {border_col};padding:6px 10px;border-radius:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                    <div>
                        <span style="font-size:16px;font-weight:700;color:{title_col};">{item['name']}</span>
                        <span style="font-size:11.5px;color:{meta_col};margin-left:6px;">{item['location']} · {item['category']}</span>
                    </div>
                    <div style="display:flex;align-items:center;gap:8px;">{price_html}{stock_right_html}</div>
                </div>
                <div style="margin:5px 0 2px 0;display:flex;gap:5px;flex-wrap:wrap;">{badges_html}</div>
                <div style="font-size:12px;color:{meta_col};margin-top:2px;">
                    {item['kcal']} ккал · выдача ~{item['total_min']} мин · рейтинг {item['rating']:.1f}/5 ({item['rating_cnt']})
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if is_guest:
            with st.popover("Детали и состав"):
                _render_dish_details(item, extra_badges_html)
        else:
            a1, a2, a3 = st.columns([2.2, 0.6, 1.4])
            with a1:
                if out_of_stock:
                    st.button("Нет в наличии", key=f"{key_prefix}_add_{item['name']}", disabled=True, use_container_width=True)
                else:
                    if st.button("Добавить в заказ", key=f"{key_prefix}_add_{item['name']}", type="primary", use_container_width=True):
                        st.session_state.cart.append(
                            {
                                "name": item["name"], "location": item["location"], "price": item["final_price"],
                                "kcal": item["kcal"], "protein": item["protein"], "fat": item["fat"],
                                "carbs": item["carbs"], "prep_min": item["total_min"], "removed": [], "addons": [],
                            }
                        )
                        _notify(f"«{item['name']}» добавлено в раздел «Заказ»")
                        st.rerun()
            with a2:
                fav_lbl = "♥" if item["is_fav"] else "♡"
                fav_help = "Убрать из избранного" if item["is_fav"] else "В избранное"
                if st.button(fav_lbl, key=f"{key_prefix}_fav_{item['name']}", help=fav_help):
                    if item["name"] in stu["favorites"]:
                        stu["favorites"].remove(item["name"])
                        _notify(f"«{item['name']}» убрано из Избранного")
                    else:
                        stu["favorites"].append(item["name"])
                        _notify(f"«{item['name']}» добавлено в Избранное")
                    st.rerun()
            with a3:
                with st.popover("Детали и оценка"):
                    _render_dish_details(item, extra_badges_html)
                    rate_key = f"{stu['zachetka']}_{item['name']}"
                    prev_val = st.session_state.user_rated.get(rate_key, 5)
                    new_rate = st.select_slider("Ваша оценка:", options=[1, 2, 3, 4, 5], value=prev_val, key=f"{key_prefix}_sl_{item['name']}")
                    if st.button("Сохранить оценку", key=f"{key_prefix}_sv_{item['name']}", type="primary"):
                        r_sum, r_cnt = st.session_state.menu_ratings[item["name"]]
                        if rate_key in st.session_state.user_rated:
                            r_sum = r_sum - st.session_state.user_rated[rate_key] + new_rate
                        else:
                            r_sum += new_rate
                            r_cnt += 1
                            stu["campus_score"] = min(100, stu["campus_score"] + 2)
                        st.session_state.menu_ratings[item["name"]] = [r_sum, r_cnt]
                        st.session_state.user_rated[rate_key] = new_rate
                        _notify(f"Оценка {new_rate}/5 сохранена (+2 Б по системе «Пряник»)")
                        st.rerun()


def _render_dish_grid(items: List[dict], stu: dict, key_prefix: str, is_guest: bool = False) -> None:
    """Сетка блюд 2 колонки с компактными карточками."""
    for i in range(0, len(items), 2):
        row_cols = st.columns(2)
        for col, item in zip(row_cols, items[i:i + 2]):
            _render_dish_card(item, stu, key_prefix, is_guest=is_guest, host=col.container(border=True))


def _render_student_header(stu: dict, tier_info: dict, is_guest: bool) -> None:
    """Одна строка: личность + чипы статуса + выход (без дублирующей градиентной карточки)."""
    h1, h2, h3 = st.columns([4.6, 3.0, 1.2])
    with h1:
        if is_guest:
            st.markdown("### Гостевой просмотр · Столовая и кафе СГТУ")
            st.caption("Меню, расписание и вопросы — без входа")
        else:
            st.markdown(f"### {stu['fio']}")
            st.caption(f"Зачётка № {stu['zachetka']} · {stu['building']} · {stu['group']} · {stu['benefit']}")
    with h2:
        if not is_guest:
            st.markdown(
                "<div style='display:flex;gap:6px;flex-wrap:wrap;padding-top:8px;'>"
                f"<span class='sgtu-chip-accent'>{tier_info['tier']}</span>"
                f"<span class='sgtu-chip'>Рейтинг {stu['campus_score']}/100</span>"
                f"<span class='sgtu-chip'>Бонусы: {stu['bonuses']} Б</span>"
                "</div>",
                unsafe_allow_html=True,
            )
    with h3:
        exit_lbl = "Войти по зачётке" if is_guest else "Выйти из зачётки"
        if st.button(exit_lbl, use_container_width=True, key="hdr_exit"):
            st.session_state.logged_zachetka = None
            st.rerun()


def _render_status_strip(current_time: str, advice: dict, is_guest: bool) -> None:
    """Единая акцент-строка: время/режим (с пульсом в пик), очереди, скидка/баллы + CTA."""
    state = "Пик после 3-й пары" if advice["is_peak"] else ("Счастливый час" if advice["is_happy_hour"] else "Свободное окно")
    dot = "<span class='sgtu-pulse'></span>" if advice["is_peak"] else ""
    cafes = " · ".join(f"{loc}: ~{w:.1f} мин" for loc, w in advice["cafe_waits"].items())
    disc_txt = "—" if is_guest else f"<b>{advice['discount_now']}%</b>"
    pts_txt = "" if is_guest else f"<span class='sgtu-strip-sep'>|</span> <b>+{advice['points_now']} Б</b> сейчас"
    left, right = st.columns([7.5, 1.6])
    with left:
        st.markdown(
            f"""
            <div class="sgtu-strip">
                {dot}<b>{current_time} · {state}</b>
                <span class="sgtu-strip-sep">|</span> столовая ~<b>{advice['wait_stol']} мин</b>
                <span class="sgtu-strip-sep">|</span> {cafes}
                <span class="sgtu-strip-sep">|</span> скидка {disc_txt}
                {pts_txt}
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        if is_guest:
            st.caption("предзаказ — после входа")
        elif st.button("Предзаказ", type="primary", use_container_width=True, key="strip_preorder"):
            st.session_state.active_student_tab = "builder"
            st.rerun()


def render_student_view(caf_df: pd.DataFrame, adj_df: pd.DataFrame, current_time: str) -> None:
    sp_live = compute_spillover_analysis(caf_df, adj_df)
    peak_str = sp_live["peak_stol_str"]
    stu = _render_student_login(current_time, peak_str)
    if stu is None:
        return
    is_guest = stu["zachetka"] == "ГОСТЬ"
    tier_info = get_student_tier(stu["bonuses"], stu["benefit"], stu["campus_score"])
    advice = get_student_live_advice(caf_df, adj_df, current_time, tier_info)
    menu_items, dish_of_day = _build_enriched_menu(caf_df, adj_df, advice, stu)
    slots_df, bld_df = compute_campus_buildings_load()
    valid_st_tabs = ["menu", "schedule", "assistant"] if is_guest else [
        "menu", "favorites", "builder", "schedule", "assistant"
    ]
    active_tab = st.session_state.get("active_student_tab", "menu")
    if active_tab not in valid_st_tabs:
        active_tab = "menu"
        st.session_state.active_student_tab = "menu"

    # Компактная шапка студента (на всех вкладках)
    _render_student_header(stu, tier_info, is_guest)

    if active_tab == "menu":
        # Единая строка статуса вместо баннера + карточки + KPI + caption + блока очередей
        _render_status_strip(current_time, advice, is_guest)
        if not is_guest and advice["is_peak"]:
            st.warning(
                f"**Пик после 3-й пары ({current_time}, очередь ~{advice['wait_stol']} мин).** "
                f"Оформите предзаказ в разделе «Заказ» до 13:00 (+5 Б) или на 13:50+ (+6 Б) со скидкой {tier_info['offpeak_discount_pct']}%."
            )
        elif not is_guest and advice["is_happy_hour"]:
            st.success(
                f"**Счастливый час ({current_time}):** скидка **{advice['discount_now']}%** на готовые блюда и **+6 Б** по системе «Кнут и пряник»."
            )
        # Тулбар фильтров без рамки; доп. фильтры — в popover
        f1, f2, f3, f4, f5 = st.columns([2.2, 1.1, 1.2, 1.3, 0.45])
        search_q = f1.text_input("Поиск по названию или составу:", placeholder="курица, борщ, гречка, сыр...")
        cat_filter = f2.selectbox("Категория:", ["Все", "Горячее", "Супы", "Салаты", "Закуски", "Напитки", "Выпечка"])
        avail_filter = f3.selectbox("Наличие:", ["Все (нет в наличии внизу)", "Только в наличии", "Быстро (до 6 мин)"])
        sort_options = (
            [
                "По умолчанию (Товар дня -> Популярные)",
                "Популярные за неделю",
                "Популярные за месяц",
                "Высокий рейтинг",
                "Сначала дешевле",
                "Меньше калорий",
            ]
            if is_guest
            else [
                "По умолчанию (Избранное -> Товар дня -> Популярные)",
                "Популярные за неделю",
                "Популярные за месяц",
                "Высокий рейтинг",
                "Сначала дешевле",
                "Меньше калорий",
            ]
        )
        sort_mode = f4.selectbox("Сортировка:", sort_options)
        with f5.popover("⚙️"):
            price_range = st.slider("Ценовой диапазон (₽):", 80, 260, (80, 260), 10)
            no_dairy = st.checkbox("Без молочного", value=False)
            only_halal = st.checkbox("Только халяль", value=False)
        filtered = []
        q_low = search_q.lower().strip()
        for m in menu_items:
            if q_low and (q_low not in m["name"].lower() and not any(q_low in ing.lower() for ing in m["ingredients"])):
                continue
            if cat_filter != "Все" and m["category"] != cat_filter:
                continue
            if avail_filter == "Только в наличии" and m["stock"] <= 0:
                continue
            if avail_filter == "Быстро (до 6 мин)" and (m["stock"] <= 0 or m["total_min"] > 6):
                continue
            chk_price = m["base_price"] if is_guest else m["final_price"]
            if not (price_range[0] <= chk_price <= price_range[1]):
                continue
            if no_dairy and "Молочное" in m["allergens"]:
                continue
            if only_halal and not m["halal"]:
                continue
            filtered.append(m)

        def _sort_key(x: dict):
            oos = 1 if x["stock"] <= 0 else 0
            if sort_mode.startswith("По умолчанию"):
                return (oos, 0 if (x["is_fav"] and not is_guest) else 1, 0 if x["is_day_dish"] else 1, -x["week_sales"], -x["month_sales"])
            if sort_mode == "Популярные за неделю":
                return (oos, -x["week_sales"], -x["rating"])
            if sort_mode == "Популярные за месяц":
                return (oos, -x["month_sales"], -x["rating"])
            if sort_mode == "Высокий рейтинг":
                return (oos, -x["rating"], -x["week_sales"])
            if sort_mode == "Сначала дешевле":
                return (oos, x["base_price"] if is_guest else x["final_price"])
            return (oos, x["kcal"], x["final_price"])

        filtered.sort(key=_sort_key)
        caption_note = "режим просмотра — вход по зачётке открывает заказы, избранное и оценки" if is_guest else "наверху — избранные и «Товар дня», отсутствующие — внизу"
        st.caption(f"Найдено блюд: **{len(filtered)}** ({caption_note}).")
        if not filtered:
            st.info("По выбранным фильтрам блюд не найдено.")
        else:
            _render_dish_grid(filtered, stu, "all", is_guest=is_guest)
    elif active_tab == "favorites" and not is_guest:
        fav_items = [m for m in menu_items if m["is_fav"]]
        fav_items.sort(key=lambda x: (1 if x["stock"] <= 0 else 0, -x["week_sales"]))
        if not fav_items:
            st.info("Список Избранного пуст. Нажмите «♡» на любом блюде в меню.")
        else:
            _render_dish_grid(fav_items, stu, "fav", is_guest=False)
    elif active_tab == "builder" and not is_guest:
        c_build, c_cart = st.columns([1.25, 1])
        with c_build:
            with st.container(border=True):
                st.subheader("Сборка блюда (изменение состава)")
                avail_items = [m for m in menu_items if m["stock"] > 0]
                if not avail_items:
                    st.warning("Нет блюд в наличии.")
                else:
                    sel_name = st.selectbox("Выберите блюдо:", [m["name"] for m in avail_items])
                    chosen = next(m for m in avail_items if m["name"] == sel_name)
                    rem_opts = st.multiselect("Убрать из состава:", chosen["removable"], placeholder="Выберите, что убрать...")
                    sel_addons = st.multiselect(
                        "Добавить в блюдо:",
                        list(chosen["addons"].keys()),
                        format_func=lambda a: f"{a} (+{chosen['addons'][a][0]} ₽, +{chosen['addons'][a][1]} ккал)",
                        placeholder="Выберите добавки...",
                    )
                    add_p = sum(chosen["addons"][a][0] for a in sel_addons)
                    add_k = sum(chosen["addons"][a][1] for a in sel_addons)
                    add_pr = sum(chosen["addons"][a][2] for a in sel_addons)
                    add_f = sum(chosen["addons"][a][3] for a in sel_addons)
                    add_c = sum(chosen["addons"][a][4] for a in sel_addons)
                    st.info(
                        f"**Итог:** **{chosen['final_price'] + add_p} ₽** · "
                        f"Калорийность: **{chosen['kcal'] + add_k} ккал** · "
                        f"~**{chosen['total_min'] + (1 if sel_addons else 0)} мин**"
                    )
                    if st.button("Добавить в корзину", type="primary", use_container_width=True):
                        st.session_state.cart.append(
                            {
                                "name": chosen["name"], "location": chosen["location"],
                                "price": chosen["final_price"] + add_p, "kcal": chosen["kcal"] + add_k,
                                "protein": chosen["protein"] + add_pr, "fat": chosen["fat"] + add_f,
                                "carbs": chosen["carbs"] + add_c, "prep_min": chosen["total_min"] + (1 if sel_addons else 0),
                                "removed": rem_opts, "addons": sel_addons,
                            }
                        )
                        _notify(f"«{chosen['name']}» добавлено в корзину")
                        st.rerun()
        with c_cart:
            with st.container(border=True):
                st.subheader("Корзина и оплата по зачётке")
                # Комбо дня переехало сюда из перегруженного блока очередей
                if st.button("🍲 Комбо дня в 1 клик (Суп + Горячее)", key="btn_quick_combo", use_container_width=True):
                    soup = next((m for m in menu_items if m["location"] == "Столовая" and m["category"] == "Супы" and m["stock"] > 0), None)
                    hot = next((m for m in menu_items if m["location"] == "Столовая" and m["category"] == "Горячее" and m["stock"] > 0), None)
                    picked = [m for m in (soup, hot) if m is not None]
                    if not picked:
                        st.warning("Позиции для комбо дня сейчас закончились.")
                    else:
                        for pick in picked:
                            st.session_state.cart.append(
                                {
                                    "name": pick["name"], "location": pick["location"], "price": pick["final_price"],
                                    "kcal": pick["kcal"], "protein": pick["protein"], "fat": pick["fat"],
                                    "carbs": pick["carbs"], "prep_min": pick["total_min"], "removed": [], "addons": [],
                                }
                            )
                        names_txt = " + ".join(p["name"] for p in picked)
                        total_p = sum(p["final_price"] for p in picked)
                        _notify(f"Добавлено: {names_txt} ({total_p} ₽). Перейдите в «Заказ» для оплаты.")
                        st.rerun()
                if not st.session_state.cart:
                    st.info("Корзина пуста.")
                else:
                    total_sum = sum(c["price"] for c in st.session_state.cart)
                    total_kcal = sum(c["kcal"] for c in st.session_state.cart)
                    max_wait = max(c["prep_min"] for c in st.session_state.cart)
                    for idx, ci in enumerate(st.session_state.cart):
                        mods = []
                        if ci["removed"]:
                            mods.append(f"без: {', '.join(ci['removed'])}")
                        if ci["addons"]:
                            mods.append(f"+ {', '.join(ci['addons'])}")
                        mod_str = f" ({'; '.join(mods)})" if mods else ""
                        r_l, r_r = st.columns([4, 1])
                        r_l.markdown(f"**{idx + 1}. {ci['name']}**{mod_str} — **{ci['price']} ₽**")
                        if r_r.button("Удалить", key=f"del_cart_{idx}"):
                            removed_item = st.session_state.cart.pop(idx)
                            _notify(f"«{removed_item['name']}» удалено из корзины")
                            st.rerun()
                    st.divider()
                    pickup_slot = st.selectbox(
                        "Окно получения заказа:",
                        [
                            f"Сейчас ({current_time}, ~{max_wait} мин)",
                            "Предзаказ до 13:00 (+5 Б «Пряник»)",
                            "Предзаказ до 3-й пары: 11:15 (+5 Б «Пряник»)",
                            "Предзаказ после 4-й пары: 14:05 (скидка, +6 Б «Пряник»)",
                        ],
                    )
                    st.radio("Способ оплаты:", ["СБП / Карта Мир", "Зачётная карта + бонусы"], horizontal=True)
                    max_b = min(stu["bonuses"], int(total_sum * 0.30))
                    use_b = st.slider("Списать бонусы (до 30%):", 0, max_b, 0, 5) if max_b >= 5 else 0
                    to_pay = max(0, total_sum - use_b)
                    st.markdown(f"**К оплате:** **{to_pay} ₽** ({total_kcal} ккал)")
                    if st.button("Оплатить и оформить заказ", type="primary", use_container_width=True):
                        for ci in st.session_state.cart:
                            if st.session_state.menu_stock.get(ci["name"], 0) > 0:
                                st.session_state.menu_stock[ci["name"]] -= 1
                        cur_m = str_to_min(current_time)
                        is_preorder = "Предзаказ" in pickup_slot
                        is_before_13 = ("до 13:00" in pickup_slot) or ("11:15" in pickup_slot) or (cur_m < 13 * 60)
                        if "14:05" in pickup_slot:
                            score_add = 6
                            event_lbl = "П-2/П-3: Предзаказ на 14:05"
                        elif is_preorder or is_before_13:
                            score_add = 5
                            event_lbl = "П-1/П-3: Предзаказ / обед до 13:00"
                        else:
                            score_add = 2
                            event_lbl = "Обычный заказ"
                        is_rewarded = is_preorder or is_before_13 or advice["is_offpeak"]
                        earned_pts = tier_info["points_per_offpeak"] if is_rewarded else 5
                        stu["bonuses"] = max(0, stu["bonuses"] - use_b) + earned_pts
                        stu["campus_score"] = min(100, stu["campus_score"] + score_add)
                        stu["last_reason"] = f"+{score_add} Б (Пряник): {event_lbl}"
                        if is_rewarded:
                            stu["offpeak_visits"] += 1
                        order_num = f"ЗК-{101 + len(st.session_state.orders_history)}"
                        st.session_state.orders_history.insert(
                            0, {"Заказ": order_num, "Зачётка": stu["zachetka"], "Корпус": stu["building"], "Получение": pickup_slot, "Оплачено (₽)": to_pay, "Пряник": f"+{score_add} Б"}
                        )
                        st.session_state.carrot_stick_log.insert(
                            0, {"Время": current_time, "Зачётка": stu["zachetka"], "Корпус": stu["building"], "Студент": stu["fio"], "Событие": f"{event_lbl} ({order_num})", "Баллы": f"+{score_add} Б"}
                        )
                        st.session_state.cart = []
                        _notify(f"Заказ {order_num} оформлен. Начислено +{score_add} Б («Пряник») и +{earned_pts} бонусов.")
                        st.rerun()
                if st.session_state.orders_history:
                    st.markdown("**Последние заказы:**")
                    _render_table(pd.DataFrame(st.session_state.orders_history[:5]))
    elif active_tab == "schedule":
        with st.container(border=True):
            _render_pairs_schedule_block(current_time)
        with st.container(border=True):
            st.subheader("Загруженность по 8 корпусам СГТУ (08:00–19:30)")
            _render_campus_buildings_charts(slots_df, bld_df)
            st.markdown("**Сводная оценка по 8 корпусам СГТУ:**")
            _render_table(bld_df.drop(columns=["Кратко"]))
    elif active_tab == "assistant":
        with st.container(border=True):
            st.subheader("Вопросы по меню, парам и баллам")
            q_cols = st.columns(4)
            preset_q = ""
            if q_cols[0].button("Расписание пар?", use_container_width=True):
                preset_q = "Покажи расписание пар"
            if q_cols[1].button("Кнут и пряник?", use_container_width=True):
                preset_q = "Как работает система кнут и пряник?"
            if q_cols[2].button("Без молочного?", use_container_width=True):
                preset_q = "Что есть без молочного?"
            if q_cols[3].button("Халяль?", use_container_width=True):
                preset_q = "Что есть халяль?"
            user_q = st.text_input("Ваш вопрос:", value=preset_q, placeholder="Спросите про состав, молочное, халяль, цены, пары или баллы...")
            if user_q:
                st.success(answer_menu_assistant(user_q, menu_items, advice, current_time))


def render_admin_view(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    map_df: pd.DataFrame,
    _current_time: str,
) -> None:
    """Дашборд управляющего — 3 вкладки строго по структуре кейса №2."""
    sp = compute_spillover_analysis(caf_df, adj_df)
    sub_kpi = compute_substitution_analysis(caf_df, adj_df, map_df)
    sim_base = simulate_student_card_impact(caf_df, adj_df, map_df, 75, 35, 12)
    total_outflow = int(sub_kpi["Ушло в кафе (аналог)"].sum()) if not sub_kpi.empty else 0
    avg_overpay = int(round(sub_kpi["Переплата студента (₽)"].mean())) if not sub_kpi.empty else 0
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Очередь в пик столовой", f"~{sp['max_wait_val']:.1f} мин", f"Пик чеков: {sp['peak_stol_str']}")
    k2.metric("Лаг перелива в кафе", f"+{sp['best_lag_all']} мин", f"Корреляция r = {sp['best_r_all']:.2f}")
    k3.metric("Переток в кафе (аналоги)", f"{total_outflow} порц.", f"Переплата ~{avg_overpay} ₽")
    k4.metric("Сокращение списаний к 15:00", f"-{sim_base['writeoff_reduction_pct']}%", f"~{sim_base['saved_portions_day']} порц./день")
    active_adm = st.session_state.get("active_admin_tab", "lag")
    if active_adm not in ("lag", "sub", "rules"):
        active_adm = "lag"
        st.session_state.active_admin_tab = "lag"
    if active_adm == "lag":
        dark = _is_dark()
        hm_scale = (
            ["#231C19", "#4A362C", "#855A42", "#C78B65", "#F8CBAD"]
            if dark
            else ["#FAF5EF", "#F8DFC9", "#E5B08B", "#B87A56", "#5E3C2B"]
        )
        svc_scale = (
            ["#231C19", "#5B3B2E", "#964E38", "#D9755A"]
            if dark
            else ["#FAF5EF", "#F8CBAD", "#D4845E", "#9C3F2B"]
        )
        all_tx = pd.concat([caf_df.drop(columns=["service_minutes"], errors="ignore"), adj_df], ignore_index=True)
        with st.container(border=True):
            st.subheader("Загруженность столовой и кафе по часам")
            metric = st.radio(
                "Показатель (в среднем за рабочий день):",
                ["Чеки/час", "Позиции/час"],
                horizontal=True,
                key="adm_hm_metric",
            )
            heatmaps = compute_heatmaps(all_tx, metric)
            hm_cols = st.columns(len(heatmaps))
            for col, (loc, piv) in zip(hm_cols, heatmaps.items()):
                with col:
                    fig = px.imshow(
                        piv,
                        text_auto=".1f",
                        color_continuous_scale=hm_scale,
                        aspect="auto",
                        labels=dict(x="Час", y="", color=metric),
                    )
                    fig.update_layout(title=loc)
                    _render_static_chart(fig, 285)
            with st.expander("Среднее время ожидания в столовой по часам (мин)", expanded=False):
                hm_svc = compute_service_heatmap(caf_df)
                fig_svc = px.imshow(
                    hm_svc,
                    text_auto=".1f",
                    color_continuous_scale=svc_scale,
                    aspect="auto",
                    labels=dict(x="Час", y="", color="Мин."),
                )
                fig_svc.update_layout(title="Время обслуживания в столовой (мин)")
                _render_static_chart(fig_svc, 250)
        with st.container(border=True):
            st.subheader("Сравнение потоков и эффект перелива (шаг 5 мин)")
            sdf = sp["series_df"]
            fig_lag = go.Figure()
            stol_line_c = BRAND_PEACH if dark else BRAND_TERRA
            stol_fill_c = "rgba(248, 203, 173, 0.16)" if dark else "rgba(184, 122, 86, 0.16)"
            cafe_line_c = "#C9A58C" if dark else BRAND_MOCHA
            fig_lag.add_trace(
                go.Scatter(
                    x=sdf["minute"],
                    y=sdf["Столовая"],
                    name="Столовая",
                    mode="lines",
                    fill="tozeroy",
                    fillcolor=stol_fill_c,
                    line=dict(color=stol_line_c, width=3.5, shape="spline", smoothing=0.85),
                    hovertemplate="Столовая · %{y:.1f} чек/5 мин<extra></extra>",
                )
            )
            colors = [cafe_line_c, "#A08C80" if dark else "#7D685C", BRAND_DARK]
            for idx, loc in enumerate(sp["cafe_locs"]):
                fig_lag.add_trace(
                    go.Scatter(
                        x=sdf["minute"],
                        y=sdf[loc],
                        name=loc,
                        mode="lines",
                        line=dict(color=colors[idx % len(colors)], width=2.6, shape="spline", smoothing=0.85),
                        hovertemplate=f"{loc} · %{{y:.1f}} чек/5 мин<extra></extra>",
                    )
                )
            fig_lag.add_vline(
                x=sp["peak_stol_min"],
                line_dash="dash",
                line_width=1.6,
                line_color=stol_line_c,
                annotation_text=f"Пик столовой: {sp['peak_stol_str']}",
                annotation_position="top left",
            )
            fig_lag.add_vline(
                x=sp["peak_cafes_min"],
                line_dash="dash",
                line_width=1.6,
                line_color=cafe_line_c,
                annotation_text=f"Пик кафе: {sp['peak_cafes_str']}",
                annotation_position="bottom right",
            )
            _apply_time_xaxis(fig_lag)
            fig_lag.update_yaxes(title="Среднее чеков / 5 мин")
            _render_static_chart(fig_lag, 340)
            st.warning(
                f"**Вывод по данным:** пик столовой приходится на **{sp['peak_stol_str']}**, "
                f"после чего волна спроса переходит в соседние кафе с лагом **+{sp['best_lag_all']} мин** "
                f"(корреляция **r = {sp['best_r_all']:.3f}**)."
            )
        c1, c2 = st.columns([1.2, 1])
        with c1:
            with st.container(border=True):
                st.subheader("Кросс-корреляция (Столовая -> Кафе)")
                cc_line = BRAND_PEACH if dark else BRAND_TERRA
                cc_fill = "rgba(248, 203, 173, 0.18)" if dark else "rgba(184, 122, 86, 0.20)"
                cdf = sp["corr_df"]
                fig_cc = go.Figure(
                    go.Scatter(
                        x=cdf["Лаг (мин)"],
                        y=cdf["Корреляция"],
                        mode="lines",
                        fill="tozeroy",
                        fillcolor=cc_fill,
                        line=dict(color=cc_line, width=3, shape="spline", smoothing=0.8),
                        hovertemplate="Лаг %{x:+d} мин · r = %{y:.3f}<extra></extra>",
                    )
                )
                fig_cc.add_vline(
                    x=sp["best_lag_all"],
                    line_dash="dot",
                    line_width=1.8,
                    line_color=ACCENT_RED,
                    annotation_text=f"Максимум: +{sp['best_lag_all']} мин",
                    annotation_position="top right",
                )
                fig_cc.update_xaxes(title="Лаг (мин)")
                fig_cc.update_yaxes(title="Корреляция r")
                _render_static_chart(fig_cc, 280)
        with c2:
            with st.container(border=True):
                st.subheader("Лаг по каждой точке")
                _render_table(sp["per_cafe_df"])
    elif active_adm == "sub":
        with st.container(border=True):
            st.subheader("Топ блюд-заместителей и переток спроса")
            sub_df = compute_substitution_analysis(caf_df, adj_df, map_df)
            if not sub_df.empty:
                dark = _is_dark()
                c1, c2 = st.columns(2)
                with c1:
                    top_sub = sub_df.sort_values("Ушло в кафе (аналог)", ascending=True)
                    max_x = max(1.0, float(top_sub["Ушло в кафе (аналог)"].max()))
                    sub_ramp = (
                        ["#755746", "#9E7259", "#C99270", "#F8CBAD"]
                        if dark
                        else ["#E2BFA2", "#CE9670", "#B0714B", "#7A4930"]
                    )
                    bar_c = [sub_ramp[min(len(sub_ramp) - 1, i)] for i in range(len(top_sub))]
                    fig_top = go.Figure(
                        go.Bar(
                            y=top_sub["Аналог в кафе"] + " <- " + top_sub["Блюдо столовой"],
                            x=top_sub["Ушло в кафе (аналог)"],
                            orientation="h",
                            marker=dict(color=bar_c, line=dict(color=BRAND_TERRA, width=0.9)),
                            text=[
                                f"<b>{int(q)} порц.</b> (r={r:.2f}, {int(lg):+d} мин)"
                                for q, r, lg in zip(
                                    top_sub["Ушло в кафе (аналог)"],
                                    top_sub["Корр. с загрузкой столовой"],
                                    top_sub["Лаг от нагрузки (мин)"],
                                )
                            ],
                            textposition="outside",
                            hovertemplate="<b>%{y}</b><br>Ушло в кафе: %{x} порц.<extra></extra>",
                        )
                    )
                    fig_top.update_layout(title="Топ блюд-заместителей (переток и корреляция)")
                    fig_top.update_xaxes(title="Продано в кафе (порций)", range=[0, max_x * 1.52])
                    _render_static_chart(fig_top, 330)
                with c2:
                    fig_pr = go.Figure()
                    fig_pr.add_trace(
                        go.Bar(
                            name="Столовая (₽)",
                            x=sub_df["Блюдо столовой"],
                            y=sub_df["Цена столовая (₽)"],
                            marker=dict(color=BRAND_PEACH, line=dict(color=BRAND_TERRA, width=1.2)),
                            text=[f"{int(p)} ₽" for p in sub_df["Цена столовая (₽)"]],
                            textposition="outside",
                        )
                    )
                    fig_pr.add_trace(
                        go.Bar(
                            name="Аналог в кафе (₽)",
                            x=sub_df["Блюдо столовой"],
                            y=sub_df["Цена кафе (₽)"],
                            marker=dict(color=BRAND_MOCHA if not dark else "#9E7761", line=dict(color=BRAND_DARK, width=1)),
                            text=[f"{int(p)} ₽" for p in sub_df["Цена кафе (₽)"]],
                            textposition="outside",
                        )
                    )
                    max_p = max(100.0, float(sub_df["Цена кафе (₽)"].max()))
                    fig_pr.update_layout(barmode="group", title="Сравнение цен: столовая и аналоги в кафе")
                    fig_pr.update_yaxes(title="Цена (₽)", range=[0, max_p * 1.22])
                    _render_static_chart(fig_pr, 330)
            st.subheader("Детальная таблица замещения спроса")
            _render_table(sub_df)
            with st.expander("Таблица соответствия блюд (menu_mapping)", expanded=False):
                _render_table(map_df.rename(columns={"cafeteria_dish": "Блюдо в столовой", "cafe_dish": "Аналог в кафе"}))
    elif active_adm == "rules":
        with st.container(border=True):
            st.subheader("Проверка правил на сценарии")
            t1, t2, t3, t4, t5 = st.columns(5)
            t_dow = t1.selectbox(
                "День недели",
                list(DOW_LABELS.keys()),
                format_func=lambda d: DOW_LABELS[d],
                index=3,
                key="rule_test_dow",
            )
            t_time = t2.select_slider(
                "Время",
                options=["11:15", "12:30", "12:50", "13:15", "14:15", "15:00"],
                value="12:50",
                key="rule_test_time",
            )
            t_sw = t3.slider("Очередь столовой (мин)", 1.0, 12.0, 6.5, 0.5, key="rule_test_sw")
            t_cw = t4.slider("Очередь кафе (мин)", 1.0, 10.0, 2.5, 0.5, key="rule_test_cw")
            t_st = t5.slider("Остаток порций", 0, 30, 14, 1, key="rule_test_st")
            res = evaluate_balancing_rule(t_dow, t_time, t_sw, t_cw, t_st)
            msg = (
                f"**Сработало правило: {res['rule']}**\n\n"
                f"- **Управляющему:** {res['manager']}\n"
                f"- **Студенту:** {res['student']}\n"
                f"- **Ожидаемый эффект:** {res['effect']}"
            )
            getattr(st, res["severity"])(msg)
        with st.container(border=True):
            st.subheader("Прогноз списаний и выручки")
            p1, p2, p3 = st.columns(3)
            adoption = p1.slider("Охват студентов (%)", 20, 100, 75, 5)
            shift_rate = p2.slider("Сдвиг обеда из пика (%)", 10, 60, 35, 5)
            avg_disc = p3.slider("Средняя скидка в непик (%)", 5, 25, 12, 1)
            sim = simulate_student_card_impact(caf_df, adj_df, map_df, adoption, shift_rate, avg_disc)
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Очередь в пик", f"{sim['new_peak_wait']} мин", f"-{sim['wait_reduction_pct']}% (было {sim['base_peak_wait']} мин)")
            r2.metric("Списания к 15:00", f"-{sim['writeoff_reduction_pct']}%", f"Спасено ~{sim['saved_portions_day']} порц./день ({sim['saved_writeoff_month']:,} ₽/мес)".replace(",", " "))
            r3.metric("Доп. выручка", f"+{sim['added_revenue_month']:,} ₽/мес".replace(",", " "), f"Возврат +{sim['returned_orders_day']} чек/день")
            r4.metric("Чистый эффект", f"{sim['net_effect_month']:+,} ₽/мес".replace(",", " "), f"Скидки: {sim['discount_budget_month']:,} ₽".replace(",", " "))
        with st.container(border=True):
            st.subheader("Таблица правил на следующую неделю (30 ноя – 4 дек 2026)")
            rules_df = build_next_week_rules_table(caf_df)
            _render_table(rules_df)
            st.download_button(
                "Скачать таблицу правил (CSV)",
                data=rules_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
                file_name="pravila_razgruzki_sgtu.csv",
                mime="text/csv",
                type="primary",
            )


# ==========================================
# 6. ТОЧКА ВХОДА
# ==========================================
def _render_role_switcher_cards() -> str:
    """Две компактные карточки-режима сверху контента: заметная точка входа, как раньше."""
    cur_role = st.session_state.get("active_role", "admin")
    r_left, r_right = st.columns(2)
    with r_left:
        if st.button(
            "🎛 Для управляющего",
            key="role_card_admin",
            type="primary" if cur_role == "admin" else "secondary",
            use_container_width=True,
        ):
            if cur_role != "admin":
                st.session_state.active_role = "admin"
                st.rerun()
    with r_right:
        if st.button(
            "🎓 Для студента",
            key="role_card_student",
            type="primary" if cur_role == "student" else "secondary",
            use_container_width=True,
        ):
            if cur_role != "student":
                st.session_state.active_role = "student"
                st.rerun()
    return st.session_state.get("active_role", "admin")

def main() -> None:
    ensure_light_theme_config()
    st.set_page_config(
        page_title="СГТУ | Умный фуд-хаб",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _init_app_state()
    _apply_theme_css()
    for _msg in st.session_state.pop("pending_toasts", []):
        st.toast(_msg, icon="☕")
    with st.sidebar:
        st.markdown("## Умный фуд-хаб · СГТУ")
        role_lbl = st.radio(
            "Режим",
            ["Для управляющего", "Для студента"],
            index=0 if st.session_state.get("active_role", "admin") == "admin" else 1,
            horizontal=True,
            label_visibility="collapsed",
            key="role_switch_radio",
        )
        new_role = "admin" if role_lbl == "Для управляющего" else "student"
        if new_role != st.session_state.get("active_role"):
            st.session_state.active_role = new_role
            st.rerun()
        st.divider()
        if st.session_state.get("active_role", "admin") == "student":
            logged = st.session_state.get("logged_zachetka")
            if logged == "GUEST":
                render_sidebar_nav(
                    [
                        ("menu", "Меню"),
                        ("schedule", "Расписание и корпуса"),
                        ("assistant", "Вопросы по меню"),
                    ],
                    "active_student_tab",
                )
            elif logged:
                cur_stu = next((s for s in st.session_state.students_db if s["zachetka"] == logged), None)
                fav_cnt = len(cur_stu["favorites"]) if cur_stu else 0
                cart_cnt = len(st.session_state.cart)
                render_sidebar_nav(
                    [
                        ("menu", "Меню"),
                        ("favorites", f"Избранное ({fav_cnt})"),
                        ("builder", f"Заказ ({cart_cnt})"),
                        ("schedule", "Расписание и корпуса"),
                        ("assistant", "Вопросы по меню"),
                    ],
                    "active_student_tab",
                )
            else:
                st.caption("Войдите по зачётке или откройте меню без входа.")
                if st.button("🍽 Меню (гость)", key="side_guest_menu", use_container_width=True):
                    st.session_state.logged_zachetka = "GUEST"
                    st.session_state.active_student_tab = "menu"
                    st.rerun()
                if st.button("📅 Расписание и корпуса (гость)", key="side_guest_schedule", use_container_width=True):
                    st.session_state.logged_zachetka = "GUEST"
                    st.session_state.active_student_tab = "schedule"
                    st.rerun()
                if st.button("💬 Вопросы по меню (гость)", key="side_guest_assistant", use_container_width=True):
                    st.session_state.logged_zachetka = "GUEST"
                    st.session_state.active_student_tab = "assistant"
                    st.rerun()
            _render_rules_expander()
        else:
            render_sidebar_nav(
                [
                    ("lag", "Нагрузка точек"),
                    ("sub", "Топ блюд-заместителей"),
                    ("rules", "Рекомендации для управляющего"),
                ],
                "active_admin_tab",
            )
        st.divider()
        demo_times = ["08:30", "11:20", "12:30", "12:50", "13:15", "14:15", "15:30", "17:15", "18:30"]
        current_time = st.select_slider("Демо-время кампуса (до 19:30):", options=demo_times, value="13:15")
        st.divider()
        with st.expander("Загрузить таблицы данных (CSV)", expanded=False):
            f_caf = st.file_uploader("Транзакции столовой", type=["csv"])
            f_adj = st.file_uploader("Транзакции соседних кафе", type=["csv"])
            f_map = st.file_uploader("Соответствие блюд меню", type=["csv"])
        st.divider()
        dark = _is_dark()
        if st.button(
            "🌙 Тёмная тема" if not dark else "☀️ Светлая тема",
            key="sidebar_theme_toggle",
            use_container_width=True,
        ):
            st.session_state.ui_theme = "light" if dark else "dark"
            st.rerun()
    caf_df, adj_df, map_df, _src_label = load_all_datasets(
        f_caf.getvalue() if f_caf else None,
        f_adj.getvalue() if f_adj else None,
        f_map.getvalue() if f_map else None,
    )
    if st.session_state.get("active_role", "admin") == "student":
        render_student_view(caf_df, adj_df, current_time)
    else:
        render_admin_view(caf_df, adj_df, map_df, current_time)


if __name__ == "__main__":
    main()
