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
    try:
        cfg_dir.mkdir(parents=True, exist_ok=True)
        cfg_file.write_text(
            '[theme]\n'
            'base = "light"\n'
            'primaryColor = "#B87A56"\n'
            'backgroundColor = "#F9F6F3"\n'
            'secondaryBackgroundColor = "#FFFFFF"\n'
            'textColor = "#4A4340"\n',
            encoding="utf-8",
        )
    except OSError:
        pass


# ==========================================
# 1. КОНСТАНТЫ: ПАЛИТРА, 8 КОРПУСОВ, ПАРЫ (ДО 19:30),
# ПОЛИТИКА СКИДОК (СТОЛОВАЯ 08:00–15:00), «КНУТ И ПРЯНИК» И КАТАЛОГ МЕНЮ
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

# Фирменная палитра: RGB(248, 203, 173) + RGB(124, 124, 124) + лёгкий второй цвет (шалфей)
BRAND_PEACH = "#F8CBAD"       # RGB(248, 203, 173)
BRAND_GREY = "#7C7C7C"        # RGB(124, 124, 124)
BRAND_TERRA = "#B87A56"       # Тёплый акцент со слайда
BRAND_DARK = "#5A4E4A"        # Графитово-коричневый заголовков со слайда
BRAND_SAGE = "#5E8B7E"        # Лёгкий второй цвет (шалфей) — облегчает интерфейс
BRAND_SAGE_SOFT = "#EAF3F0"   # Воздушный мятно-шалфейный фон для светлой темы

# Алиасы для совместимости со всеми графиками
SBER_GREEN = BRAND_SAGE
SBER_DARK = BRAND_DARK
ACCENT_BLUE = BRAND_SAGE
ACCENT_PURPLE = "#7A8C99"
ACCENT_ORANGE = BRAND_PEACH
ACCENT_RED = "#C25949"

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

# Параметры экономики и новой политики скидок столовой (работает 08:00–15:00)
STOLOVAYA_CLOSE_MIN = 15 * 60
FOODCOST_RATE = 0.49  # фудкост ~49%, валовая маржа ~51%
PERISHABLE_CATEGORIES = {"Горячее", "Супы", "Салаты"}
MAX_FRESH_TOTAL_DISCOUNT_PCT = 20   # потолок (скидка + бонусы) на свежие блюда
MAX_RESCUE_DISCOUNT_PCT = 45        # потолок на остатки перед закрытием в 15:00

# Точное расписание пар СГТУ (столовая 08:00–15:00; соседние кафе до 19:30)
PAIRS_SCHEDULE = [
    {"pair": "1 пара", "start": "08:00", "end": "09:30", "break": "15 мин (09:30–09:45)", "load": "Низкая (свободно)", "advice": "Завтрак без очереди: скидка 5–8% (предзаказ до 10%) + кешбэк баллами"},
    {"pair": "2 пара", "start": "09:45", "end": "11:15", "break": "15 мин (11:15–11:30)", "load": "Умеренная", "advice": "Ранний обед или предзаказ до 12:30 (скидка до 10% + кешбэк, +5 Б)"},
    {"pair": "3 пара", "start": "11:30", "end": "13:00", "break": "40 мин — обеденная (13:00–13:40)", "load": "КРИТИЧНЫЙ ПИК (12:30–13:45)", "advice": "0% скидок и без списания бонусов: экспресс-комбо или соседние кафе"},
    {"pair": "4 пара", "start": "13:40", "end": "15:10", "break": "10 мин (15:10–15:20)", "load": "Буфер 13:45–14:15 → Спасение остатков 14:15–15:00", "advice": "14:15–14:40: −20–25% на скоропорт; 14:40–15:00: −35–40% (Пт −45%) до закрытия столовой"},
    {"pair": "5 пара", "start": "15:20", "end": "16:50", "break": "Окончание основного потока", "load": "Столовая закрыта с 15:00 · Кафе свободны", "advice": "Работают Кафе у входа и Кофейня в корпусе Б (очередь ~2 мин)"},
    {"pair": "После 5-й пары", "start": "16:50", "end": "19:30", "break": "Закрытие кафе в 19:30", "load": "Очень мало студентов (<12%)", "advice": "Свободные залы соседних кафе до 19:30"},
]

# Временные слоты загруженности 8 корпусов (08:00–19:30, БЕЗ 19:30–00:00)
CAMPUS_TIME_SLOTS = [
    ("08:00–09:30", "1 пара (утренний поток)", 0.28, [0.95, 1.00, 0.92, 1.05, 0.98, 0.90, 1.02, 1.10]),
    ("09:30–11:15", "Перемена 15 мин + 2 пара", 0.45, [0.98, 0.96, 1.04, 1.02, 0.95, 0.92, 1.00, 1.06]),
    ("11:15–13:00", "Перемена 15 мин + 3 пара", 0.64, [1.00, 1.02, 1.05, 0.98, 0.94, 0.88, 1.02, 1.04]),
    ("13:00–13:40", "Обеденная перемена 40 мин (ПИК)", 0.95, [0.99, 0.97, 1.02, 1.01, 0.96, 0.93, 1.01, 1.04]),
    ("13:40–15:10", "4 пара (буфер → слив до 15:00)", 0.42, [0.96, 0.95, 1.06, 1.00, 0.92, 0.89, 1.03, 0.98]),
    ("15:10–16:50", "Перемена 10 мин + 5 пара", 0.24, [0.92, 0.90, 1.10, 0.96, 0.88, 0.86, 1.04, 0.94]),
    ("16:50–18:10", "После 5-й пары (мало студентов)", 0.11, [0.85, 0.88, 1.15, 0.92, 0.80, 0.78, 1.08, 0.88]),
    ("18:10–19:30", "Вечер до закрытия (минимум)", 0.06, [0.75, 0.80, 1.18, 0.85, 0.75, 0.70, 1.10, 0.82]),
]

# Система «Кнут и пряник» — критерии начисления и списания баллов
CARROT_STICK_CRITERIA = [
    {"Тип": "Пряник (+)", "Код": "П-1", "Критерий": "Обед или предзаказ до пика (08:00–12:30)", "Баллы": 5, "Условие": "За визит / предзаказ", "Цель": "Смещение спроса до пика после 3-й пары"},
    {"Тип": "Пряник (+)", "Код": "П-2", "Критерий": "Обед после пика (13:45–15:00 в столовой / вечерние кафе)", "Баллы": 6, "Условие": "За визит (до +30/нед)", "Цель": "Равномерная загрузка и выкуп остатков до 15:00"},
    {"Тип": "Пряник (+)", "Код": "П-3", "Критерий": "Предзаказ в Конструкторе (скидка до 10% + кешбэк)", "Баллы": 5, "Условие": "За выкупленный заказ", "Цель": "Разгрузка касс в пик"},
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
    {"zachetka": "260102", "fio": "Кузнецова Алина Павловна", "building": "СЭИ", "group": "Б-ЭКОН-21", "benefit": "Стандарт (бюджет)", "campus_score": 100, "bonuses": 385, "offpeak_visits": 12, "favorites": ["Паста с курицей", "Овощной салат"], "last_reason": "+40 Б (Пряник): 12 обедов вне пика + предзаказы до 12:30"},
    {"zachetka": "260103", "fio": "Морозова Дарья Ильинична", "building": "УрбаС", "group": "Б-АРХ-12", "benefit": "Повышенная стипендия", "campus_score": 98, "bonuses": 310, "offpeak_visits": 10, "favorites": ["Капучино", "Сэндвич с курицей"], "last_reason": "+38 Б (Пряник): предзаказы на 13:50+ и отзывы меню"},
    {"zachetka": "260104", "fio": "Волков Максим Андреевич", "building": "ИММТ", "group": "Б-МАШ-12", "benefit": "Стандарт (бюджет)", "campus_score": 95, "bonuses": 255, "offpeak_visits": 8, "favorites": ["Куриная грудка гриль с гречкой", "Борщ"], "last_reason": "+35 Б (Пряник): обеды и предзаказы до 12:30"},
    {"zachetka": "260105", "fio": "Новикова Полина Евгеньевна", "building": "ИнЭТиП", "group": "Б-ЭЛЕК-13", "benefit": "Социальная льгота", "campus_score": 92, "bonuses": 240, "offpeak_visits": 9, "favorites": ["Овощной салат", "Суп дня"], "last_reason": "+32 Б (Пряник): 9 визитов в непик"},
    {"zachetka": "260106", "fio": "Лебедев Никита Дмитриевич", "building": "ИнЭН", "group": "Б-ЭНЕР-13", "benefit": "Стандарт", "campus_score": 90, "bonuses": 190, "offpeak_visits": 6, "favorites": ["Ролл с курицей"], "last_reason": "+30 Б (Пряник): серия визитов без нарушений"},
    {"zachetka": "260107", "fio": "Смирнова Екатерина Олеговна", "building": "СЭИ", "group": "Б-МЕН-14", "benefit": "Активист профкома", "campus_score": 88, "bonuses": 275, "offpeak_visits": 9, "favorites": ["Паста с курицей", "Булочка с корицей"], "last_reason": "+28 Б (Пряник): регулярные предзаказы"},
    {"zachetka": "260108", "fio": "Попов Илья Алексеевич", "building": "Главный", "group": "Б-ИФСТ-14", "benefit": "Стандарт", "campus_score": 78, "bonuses": 135, "offpeak_visits": 4, "favorites": ["Котлета с пюре"], "last_reason": "+18 Б (Пряник): предзаказы вне пика"},
    {"zachetka": "260109", "fio": "Фёдоров Егор Владимирович", "building": "ФТИ", "group": "Б-ФИЗ-11", "benefit": "Стандарт", "campus_score": 72, "bonuses": 95, "offpeak_visits": 3, "favorites": ["Острая шаурма с курицей"], "last_reason": "+12 Б (Пряник): обеды после 14:15"},
    {"zachetka": "260110", "fio": "Захарова Юлия Игоревна", "building": "ИнПИТ", "group": "Б-ИФСТ-12", "benefit": "Социальная льгота", "campus_score": 50, "bonuses": 45, "offpeak_visits": 1, "favorites": ["Борщ", "Салат с овощами"], "last_reason": "-10 Б (Кнут): поздняя отмена предзаказа в пик после 3-й пары"},
]

MENU_CATALOG = [
    {
        "name": "Котлета с пюре", "location": "Столовая", "category": "Горячее",
        "base_price": 179, "stock": 14, "prep_min": 3,
        "kcal": 465, "protein": 24, "fat": 22, "carbs": 42,
        "ingredients": ["Куриный фарш", "Картофель", "Сливочное масло", "Молоко", "Пшеничные сухари", "Лук репчатый", "Яйцо"],
        "allergens": ["Глютен", "Молочное", "Яйца"],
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
        "allergens": ["Глютен", "Молочное"],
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
        "allergens": ["Кунжут"],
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
        "allergens": ["Глютен", "Молочное", "Горчица"],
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
        "allergens": ["Глютен", "Молочное", "Яйца"],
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
        "allergens": ["Глютен", "Яйца"],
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
        "allergens": ["Глютен", "Молочное"],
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
        "allergens": ["Орехи"],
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
        "allergens": ["Глютен", "Молочное", "Яйца"],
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
        "allergens": ["Молочное", "Яйца", "Глютен"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 141.0, "rating_cnt": 30,
        "removable": ["Сметана"],
        "addons": {"Ягодный соус без сахара": (25, 30, 0, 0, 7)},
    },
]

ALLERGEN_KEYWORDS = {
    "Глютен": ["пшенич", "мука", "хлеб", "макарон", "лаваш", "тортиль", "сухар"],
    "Молочное": ["молок", "сливк", "сливоч", "сыр", "сметан", "творог"],
    "Яйца": ["яйц"],
    "Орехи": ["орех"],
    "Кунжут": ["кунжут"],
    "Горчица": ["горчич"],
}


def min_to_str(minutes: int) -> str:
    return f"{int(minutes // 60):02d}:{int(minutes % 60):02d}"


def str_to_min(time_str: str) -> int:
    h, m = map(int, time_str.split(":"))
    return h * 60 + m


def get_student_tier(bonuses: int, benefit: str, campus_score: int) -> dict:
    """Расчёт уровня и скидок без двойного стекинга (правило максимума)."""
    social_disc = 15 if "Социальная" in benefit else 0

    if campus_score < 55:
        return {
            "tier": "Риск (ограничения)",
            "status_short": "Риск",
            "offpeak_discount_pct": 0,
            "preorder_discount_pct": 0,
            "cashback_pct": 0,
            "social_discount_pct": social_disc,
            "points_per_offpeak": 5,
            "early_writeoff_access": False,
        }
    if campus_score >= 90 or bonuses >= 350:
        return {
            "tier": "Лидер кампуса",
            "status_short": "Лидер",
            "offpeak_discount_pct": 8,
            "preorder_discount_pct": 10,
            "cashback_pct": 10,
            "social_discount_pct": social_disc,
            "points_per_offpeak": 35,
            "early_writeoff_access": True,
        }
    if campus_score >= 70 or bonuses >= 200:
        return {
            "tier": "Хорошо (Активный)",
            "status_short": "Хорошо",
            "offpeak_discount_pct": 5,
            "preorder_discount_pct": 8,
            "cashback_pct": 7,
            "social_discount_pct": social_disc,
            "points_per_offpeak": 25,
            "early_writeoff_access": True,
        }
    return {
        "tier": "Норма (Базовый)",
        "status_short": "Норма",
        "offpeak_discount_pct": 5,
        "preorder_discount_pct": 5,
        "cashback_pct": 5,
        "social_discount_pct": social_disc,
        "points_per_offpeak": 15,
        "early_writeoff_access": False,
    }


def get_current_pair_status(time_str: str) -> str:
    """Определяет текущую пару, окно скидок столовой (до 15:00) и работу кафе (до 19:30)."""
    m = str_to_min(time_str)
    if m < 8 * 60:
        return "До начала 1-й пары (подготовка к открытию)"
    if m < 9 * 60 + 30:
        return "Идёт 1 пара (08:00–09:30) · Утренний непик (5–8% + кешбэк)"
    if m < 9 * 60 + 45:
        return "Перемена после 1-й пары (09:30–09:45)"
    if m < 11 * 60 + 15:
        return "Идёт 2 пара (09:45–11:15) · Непик (+5 Б, кешбэк)"
    if m < 11 * 60 + 30:
        return "Перемена после 2-й пары (11:15–11:30)"
    if m < 12 * 60 + 30:
        return "Идёт 3 пара (до 12:30) · Последнее окно предзаказа со скидкой до 10%"
    if m <= 13 * 60 + 45:
        return "🔥 ПИК ОБЕДЕННОЙ ПЕРЕМЕНЫ (12:30–13:45) · 0% скидок, без списания бонусов"
    if m < 14 * 60 + 15:
        return "Идёт 4 пара (13:45–14:15) · Буферное окно (5–8% + кешбэк)"
    if m < 14 * 60 + 40:
        return "Идёт 4 пара (14:15–14:40) · Старт спасения остатков (−20–25% на скоропорт)"
    if m < STOLOVAYA_CLOSE_MIN:
        return "Идёт 4 пара (14:40–15:00) · Финальный слив остатков (−40–45%) до закрытия столовой"
    if m < 15 * 60 + 20:
        return "Столовая закрыта (с 15:00) · Работают соседние кафе"
    if m < 16 * 60 + 50:
        return "Идёт 5 пара (15:20–16:50) · Столовая закрыта, кафе свободны"
    return "После 5-й пары (16:50–19:30) · Столовая закрыта, открыты соседние кафе"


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
    """Rule-based движок балансировки потоков с учётом закрытия столовой в 15:00."""
    m = str_to_min(time_str)
    is_peak_window = 12 * 60 + 30 <= m <= 13 * 60 + 45
    is_friday = dow == 4

    if m >= STOLOVAYA_CLOSE_MIN:
        return {
            "rule": "R4 — Столовая закрыта (после 15:00)",
            "severity": "info",
            "manager": "Закрытие смены столовой, фиксация финальных списаний; весь вечерний трафик ведут соседние кафе до 19:30.",
            "student": f"Столовая закрылась в 15:00. Открыты Кафе у входа и Кофейня в корпусе Б (очередь ~{cafe_wait:.1f} мин).",
            "effect": "Нулевой простой персонала после 15:00 и перераспределение вечернего спроса в кафе.",
        }

    if (is_peak_window and stol_wait >= 5.0) or stol_wait >= 6.5:
        if cafe_wait < 4.0 and cafe_wait + 1.0 < stol_wait:
            return {
                "rule": "R1 — Пик: перенаправление быстрого спроса (0% скидок)",
                "severity": "warning",
                "manager": (
                    "Скидки и списание бонусов отключены. Открыть доп. кассу, перевести быстрый спрос "
                    "(суп/салат/сэндвич) в соседние кафе; пуш на предзаказ до 12:30 или после 13:45."
                ),
                "student": (
                    f"В столовой пик (~{stol_wait:.1f} мин), скидки и бонусы не действуют. "
                    f"Быстрее в соседнем кафе (~{cafe_wait:.1f} мин) или оформить предзаказ на непик (+5–6 Б)."
                ),
                "effect": "Снижение очереди на 30–35% при сохранении полной маржи в пик.",
            }
        return {
            "rule": "R2 — Перегруз всех точек (экспресс-комбо без скидок)",
            "severity": "error",
            "manager": (
                "Вынести экспресс-комбо по полной цене; списание бонусов закрыто. "
                "Стимулировать перенос обеда на 13:45–14:15 (кешбэк баллами +6 Б «Пряник»)."
            ),
            "student": (
                f"Перегружены столовая (~{stol_wait:.1f} мин) и кафе (~{cafe_wait:.1f} мин). "
                "Перенесите обед на 13:45+ (скидка 5–8% + повышенный кешбэк) или заберите экспресс-комбо."
            ),
            "effect": "Сглаживание пика на 20–25% без эрозии маржи.",
        }

    if 14 * 60 + 40 <= m < STOLOVAYA_CLOSE_MIN and stock_left >= 1:
        disc = 45 if is_friday else 40
        return {
            "rule": "R3-2 — Финальный слив остатков перед закрытием (14:40–15:00)",
            "severity": "success",
            "manager": (
                f"Включить −{disc}% только на скоропортящиеся остатки ({stock_left} порц.) и «Сюрприз-боксы». "
                "Списание бонусов и сложение с льготами заблокированы."
            ),
            "student": (
                f"Финальные 20 минут до закрытия столовой: скидка −{disc}% на готовые блюда к утилизации "
                f"(очередь ~{stol_wait:.1f} мин). Бонусы на акцию не суммируются."
            ),
            "effect": "Возврат 55–60% цены и покрытие фудкоста (49%) вместо списания в 0 ₽ в 15:00.",
        }

    if 14 * 60 + 15 <= m < 14 * 60 + 40 and stock_left >= 5:
        disc = 25 if is_friday else 20
        return {
            "rule": "R3-1 — Старт спасения остатков (14:15–14:40)",
            "severity": "success",
            "manager": (
                f"Запустить −{disc}% только на скоропорт (супы, горячее, салаты; остаток {stock_left} порц.). "
                "Списание бонусов поверх скидки отключено."
            ),
            "student": (
                f"Окно спасения остатков: −{disc}% на скоропортящиеся блюда столовой "
                f"(очередь ~{stol_wait:.1f} мин, без сложения с бонусами)."
            ),
            "effect": "Распродажа излишков с сохранением 25–30% маржи сверх фудкоста.",
        }

    if 13 * 60 + 45 < m < 14 * 60 + 15:
        return {
            "rule": "R0-Буфер — Защитное окно после пика (13:45–14:15)",
            "severity": "info",
            "manager": "Действует только мягкая скидка 5–8% + кешбэк. Глубокие скидки закрыты до 14:15.",
            "student": f"Свободно (~{stol_wait:.1f} мин). Действует непиковая скидка 5–8% и +6 Б «Пряник».",
            "effect": "Защита от каннибализации: студенты с 3-й пары не выжидают −30% сразу после перемены.",
        }

    if m < 12 * 60 + 30:
        return {
            "rule": "R0-Утро — Предпик с кешбэком (08:00–12:30)",
            "severity": "info",
            "manager": "Базовая скидка 5–8% (до 10% за предзаказ), упор на кешбэк баллами. Потолок скидка+бонусы = 20%.",
            "student": f"Свободно (~{stol_wait:.1f} мин). Обед или предзаказ до 12:30: скидка 5–10% + кешбэк и +5 Б «Пряник».",
            "effect": "Сдвиг 10–15% потока на утро с сохранением операционной маржи.",
        }

    return {
        "rule": "R0 — Штатный режим",
        "severity": "info",
        "manager": "Базовый ритм раздачи и приём предзаказов.",
        "student": f"В столовой свободно (~{stol_wait:.1f} мин).",
        "effect": "Стабильная оборачиваемость зала.",
    }


def build_next_week_rules_table(caf_df: pd.DataFrame) -> pd.DataFrame:
    """Таблица правил разгрузки на 30 ноя – 4 дек 2026 с новой маржинальной политикой."""
    hm_svc = compute_service_heatmap(caf_df)

    rows = []
    for _date_str, dow, label in FORECAST_DATES:
        day_name = DOW_LABELS[dow]
        peak_12 = float(hm_svc.loc[day_name, "12:00"]) if day_name in hm_svc.index else 6.0
        peak_13 = float(hm_svc.loc[day_name, "13:00"]) if day_name in hm_svc.index else 5.5

        rows.append(
            {
                "Дата и день": label,
                "Окно (по парам)": "08:00–12:30 (до пика)",
                "Условие (ЕСЛИ)": "Свободные кассы (< 3 мин), свежая кухня",
                "Правило рекомендации (ТО)": "Скидка 5–8% (до 10% за предзаказ) + кешбэк 5–10% баллами. Потолок скидка+бонусы ≤ 20% (без сложения с льготой)",
                "Канал / действие": "Зачётка + кешбэк «Пряник» (+5 Б)",
                "Ожидаемый эффект": "Сдвиг 15% пика без потери маржи",
            }
        )

        if dow in (1, 2, 3):
            rule_peak = (
                "0% скидок, запрет списания бонусов (соцльгота по регламенту). "
                "Доп. раздача, экспресс-комбо по полной цене, перелив быстрого спроса в кафе"
            )
            eff_peak = f"Очередь {max(peak_12, peak_13):.1f} → ~3.8 мин (-35%), полная маржа"
        elif dow == 0:
            rule_peak = "0% скидок и без списания бонусов; направлять быстрый спрос ИММТ/ИнЭТиП в Кафе у входа"
            eff_peak = f"Сглаживание пика ({max(peak_12, peak_13):.1f} → 4.1 мин)"
        else:
            rule_peak = "0% скидок, экспресс-комбо «Суп + Горячее» по полной цене столовой"
            eff_peak = "Удержание 10–15 чеков из кафе без демпинга"

        rows.append(
            {
                "Дата и день": label,
                "Окно (по парам)": "12:30–13:45 (ПИК после 3-й пары)",
                "Условие (ЕСЛИ)": f"Пиковая загрузка (очередь {max(peak_12, peak_13):.1f} мин)",
                "Правило рекомендации (ТО)": rule_peak,
                "Канал / действие": "Экспресс-комбо + Конструктор",
                "Ожидаемый эффект": eff_peak,
            }
        )

        rows.append(
            {
                "Дата и день": label,
                "Окно (по парам)": "13:45–14:15 (буфер после пика)",
                "Условие (ЕСЛИ)": "Спад потока, защита от выжидания скидок",
                "Правило рекомендации (ТО)": "Мягкая скидка 5–8% + кешбэк (+6 Б). Глубокие скидки закрыты до 14:15",
                "Канал / действие": "Антиканнибализация",
                "Ожидаемый эффект": "Сохранение выручки после 3-й пары",
            }
        )

        rule_rescue = (
            "Пятница: 14:15–14:40 −25% (от 5 порц.), 14:40–15:00 −45% на скоропорт к утилизации. Бонусы не суммируются. В 15:00 закрытие"
            if dow == 4
            else "14:15–14:40 −20% (от 5 порц.), 14:40–15:00 −35–40% только на скоропорт к утилизации. Бонусы не суммируются. В 15:00 закрытие"
        )
        rows.append(
            {
                "Дата и день": label,
                "Окно (по парам)": "14:15–15:00 (спасение остатков)",
                "Условие (ЕСЛИ)": "Остатки скоропорта перед закрытием столовой в 15:00",
                "Правило рекомендации (ТО)": rule_rescue,
                "Канал / действие": "Пуш-слив остатков (Sunk Cost)",
                "Ожидаемый эффект": "Покрытие фудкоста 49% вместо списания в 0 ₽",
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
    waste_rescue_pct: int = 65,
    avg_rescue_discount_pct: int = 35,
) -> dict:
    """Экономический симулятор: возврат из кафе + спасение остатков до 15:00 − бюджет утренних скидок."""
    n_days = max(1, caf_df["date"].nunique())
    peak_caf = caf_df[(caf_df["minute_of_day"] >= 12 * 60 + 30) & (caf_df["minute_of_day"] <= 13 * 60 + 45)]
    raw_wait = peak_caf["service_minutes"].mean() if not peak_caf.empty else 6.0
    base_peak_wait = 6.0 if pd.isna(raw_wait) or raw_wait <= 0 else float(raw_wait)

    effective_shift = (card_adoption_pct / 100.0) * (offpeak_shift_pct / 100.0)
    new_peak_wait = max(2.1, base_peak_wait * (1.0 - effective_shift * 1.45))

    mapped_cafe_dishes = set(map_df["cafe_dish"].unique())
    spillover_adj = adj_df[adj_df["dish"].isin(mapped_cafe_dishes)]
    raw_check = caf_df.groupby("receipt_id")["revenue"].sum().mean() if not caf_df.empty else 160.0
    avg_caf_check = 160.0 if pd.isna(raw_check) else float(raw_check)
    avg_caf_margin_rate = 1.0 - FOODCOST_RATE  # 0.51

    # 1. Возврат ушедших в соседние кафе студентов
    daily_spillover_orders = spillover_adj["receipt_id"].nunique() / n_days
    return_rate = min(0.65, effective_shift * 1.8)
    returned_orders_day = daily_spillover_orders * return_rate
    added_revenue_day = returned_orders_day * avg_caf_check
    added_gross_profit_day = added_revenue_day * avg_caf_margin_rate

    # 2. Бюджет прямых скидок в утреннем и буферном непике (свежая кухня)
    daily_caf_revenue = caf_df["revenue"].sum() / n_days
    discounted_revenue_day = daily_caf_revenue * (effective_shift + 0.12 * (card_adoption_pct / 100.0))
    discount_cost_day = discounted_revenue_day * (avg_card_discount_pct / 100.0)

    # 3. Спасение скоропортящихся остатков в 14:15–15:00 (логика Sunk Costs)
    daily_portions = caf_df["quantity"].sum() / n_days if not caf_df.empty else 75.0
    avg_dish_price = (caf_df["revenue"].sum() / max(1, caf_df["quantity"].sum())) if not caf_df.empty else 155.0
    est_daily_waste_portions = daily_portions * 0.14  # ~14% нереализованного скоропорта к 14:15
    rescued_portions_day = est_daily_waste_portions * (waste_rescue_pct / 100.0)
    rescue_revenue_day = rescued_portions_day * avg_dish_price * (1.0 - avg_rescue_discount_pct / 100.0)
    waste_loss_prevented_day = rescued_portions_day * avg_dish_price * FOODCOST_RATE

    net_day = added_gross_profit_day + rescue_revenue_day - discount_cost_day

    return {
        "base_peak_wait": round(base_peak_wait, 2),
        "new_peak_wait": round(new_peak_wait, 2),
        "wait_reduction_pct": int(round((1 - new_peak_wait / base_peak_wait) * 100)),
        "returned_orders_day": round(returned_orders_day, 1),
        "rescued_portions_day": round(rescued_portions_day, 1),
        "added_revenue_month": int(round(added_revenue_day * 22)),
        "rescue_revenue_month": int(round(rescue_revenue_day * 22)),
        "waste_loss_prevented_month": int(round(waste_loss_prevented_day * 22)),
        "discount_budget_month": int(round(discount_cost_day * 22)),
        "net_effect_month": int(round(net_day * 22)),
        "effective_shift_pct": round(effective_shift * 100, 1),
    }


def get_student_live_advice(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    current_time_str: str,
    tier_info: dict,
    is_friday: bool = False,
) -> dict:
    """Расчёт окна, скидки и права списания бонусов по правилу максимума (без стекинга)."""
    cur_m = str_to_min(current_time_str)
    is_stol_closed = cur_m >= STOLOVAYA_CLOSE_MIN

    wait_stol = None
    if not is_stol_closed and not caf_df.empty and "service_minutes" in caf_df.columns:
        win_caf = caf_df[(caf_df["minute_of_day"] >= cur_m - 15) & (caf_df["minute_of_day"] <= cur_m + 15)]
        if not win_caf.empty:
            avg_wait = win_caf["service_minutes"].mean()
            if not pd.isna(avg_wait):
                wait_stol = round(float(avg_wait), 1)

    if wait_stol is None:
        if is_stol_closed:
            wait_stol = 0.0
        elif 12 * 60 + 30 <= cur_m <= 13 * 60 + 45:
            wait_stol = 8.2
        elif 11 * 60 + 30 <= cur_m < 12 * 60 + 30:
            wait_stol = 4.2
        else:
            wait_stol = 2.2

    is_peak = (not is_stol_closed) and ((12 * 60 + 30 <= cur_m <= 13 * 60 + 45) or (wait_stol >= 5.0))
    is_buffer = (not is_stol_closed) and (not is_peak) and (13 * 60 + 45 < cur_m < 14 * 60 + 15)
    is_rescue_1 = (not is_stol_closed) and (14 * 60 + 15 <= cur_m < 14 * 60 + 40)
    is_rescue_2 = (not is_stol_closed) and (14 * 60 + 40 <= cur_m < STOLOVAYA_CLOSE_MIN)
    is_happy_hour = is_rescue_1 or is_rescue_2
    is_offpeak = (not is_stol_closed) and (not is_peak) and (cur_m < 12 * 60 + 30 or is_buffer)

    social_disc = tier_info["social_discount_pct"]
    fresh_discount_now = 0 if is_stol_closed else max(tier_info["offpeak_discount_pct"], social_disc)

    if is_stol_closed:
        discount_now = 0
        rescue_discount_now = 0
        bonus_spend_allowed = False
    elif is_rescue_2:
        rescue_disc = 45 if is_friday else 40
        rescue_discount_now = min(MAX_RESCUE_DISCOUNT_PCT, max(rescue_disc, social_disc))
        discount_now = rescue_discount_now
        bonus_spend_allowed = False
    elif is_rescue_1:
        rescue_disc = 25 if is_friday else 20
        rescue_discount_now = max(rescue_disc, social_disc)
        discount_now = rescue_discount_now
        bonus_spend_allowed = False
    elif is_offpeak:
        discount_now = fresh_discount_now
        rescue_discount_now = 0
        bonus_spend_allowed = True
    else:
        discount_now = social_disc
        rescue_discount_now = 0
        bonus_spend_allowed = False

    points_now = tier_info["points_per_offpeak"] if (is_offpeak or is_happy_hour) else 5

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
        "is_stol_closed": is_stol_closed,
        "is_peak": is_peak,
        "is_buffer": is_buffer,
        "is_offpeak": is_offpeak,
        "is_rescue_1": is_rescue_1,
        "is_rescue_2": is_rescue_2,
        "is_happy_hour": is_happy_hour,
        "discount_now": discount_now,
        "fresh_discount_now": fresh_discount_now,
        "rescue_discount_now": rescue_discount_now,
        "bonus_spend_allowed": bonus_spend_allowed,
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
        return "Задайте вопрос о блюдах, составе, аллергенах, калорийности, ценах, скидках, расписании пар или баллах «Кнут и пряник»."

    in_stock = [m for m in menu_items if m["stock"] > 0]

    if any(w in q for w in ["пар", "звонк", "распис"]):
        lines = ["**Расписание пар СГТУ (столовая 08:00–15:00, кафе до 19:30):**"]
        for p in PAIRS_SCHEDULE:
            lines.append(f"- **{p['pair']}**: {p['start']}–{p['end']} (перемена: {p['break']}) — {p['load']}")
        return "\n".join(lines)

    if any(w in q for w in ["скидк", "акци", "остат", "бонус"]):
        return (
            "**Политика скидок столовой (работает до 15:00):** "
            "• **08:00–12:30 (утро):** скидка 5–8% (до 10% за предзаказ) + кешбэк 5–10% баллами (потолок скидка+бонусы = 20%). "
            "• **12:30–13:45 (пик):** 0% скидок и без списания бонусов (соцльгота сохраняется). "
            "• **13:45–14:15 (буфер):** мягкая скидка 5–8% + кешбэк. "
            "• **14:15–14:40:** −20–25% только на скоропорт (от 5 порц.). "
            "• **14:40–15:00:** −40% (Пт −45%) на остатки к утилизации (без сложения с бонусами и льготами)."
        )

    if any(w in q for w in ["кнут", "пряник", "балл", "штраф"]):
        return (
            "**Система «Кнут и пряник»:** базовый старт — 60 баллов. "
            "**Пряник (+):** обед или предзаказ до 12:30 (+5 Б), предзаказ в Конструкторе (+5 Б), окно после 13:45 (+6 Б), серия 5 визитов (+15 Б). "
            "**Кнут (–):** поздняя отмена предзаказа (-8 Б), неубранный поднос (-10 Б), невыкуп (-12 Б), проход без очереди в пик (-15 Б). "
            "При падении ниже 55 баллов статус «Риск» временно отключает скидку и кешбэк."
        )

    if any(w in q for w in ["очеред", "когда", "пик", "быстр", "ждать"]):
        cafes_txt = ", ".join(f"{k} (~{v} мин)" for k, v in advice["cafe_waits"].items())
        stol_txt = "Столовая закрыта (работает до 15:00)" if advice["is_stol_closed"] else f"в Столовой ожидание ~**{advice['wait_stol']} мин**"
        return (
            f"Сейчас ({current_time}) {stol_txt}, в соседних точках: {cafes_txt}. "
            "Главный пик — **12:30–13:45**. Выгодные окна в столовой: **08:00–12:30** (кешбэк + скидка) и **14:15–15:00** (спасение остатков)."
        )

    filtered = list(in_stock)
    notes = []

    if "без глют" in q or "глютен" in q:
        filtered = [m for m in filtered if "Глютен" not in m["allergens"]]
        notes.append("без глютена")
    if "без молок" in q or "лактоз" in q or "молоч" in q:
        filtered = [m for m in filtered if "Молочное" not in m["allergens"]]
        notes.append("без молочных продуктов")
    if "без яиц" in q or "яйц" in q:
        filtered = [m for m in filtered if "Яйца" not in m["allergens"]]
        notes.append("без яиц")
    if "без орех" in q or "орех" in q:
        filtered = [m for m in filtered if "Орехи" not in m["allergens"]]
        notes.append("без орехов")
    if "халял" in q:
        filtered = [m for m in filtered if m["halal"]]
        notes.append("халяль")
    if "диабет" in q or "сахар" in q:
        filtered = [m for m in filtered if m["diabetic"]]
        notes.append("для диабетиков")
    if "спорт" in q or "белк" in q or "протеин" in q:
        filtered = [m for m in filtered if m["sport"]]
        filtered.sort(key=lambda x: -x["protein"])
        notes.append("для спортсменов")
    if "остр" in q:
        filtered = [m for m in filtered if m["spicy"]]
        notes.append("острое")
    if "дешев" in q or "бюджет" in q or "150" in q:
        filtered = [m for m in filtered if m["final_price"] <= 160]
        filtered.sort(key=lambda x: x["final_price"])
        notes.append("до 160 ₽")
    if "калор" in q or "легк" in q or "лёгк" in q:
        filtered.sort(key=lambda x: x["kcal"])
        notes.append("минимум калорий")

    exact = [m for m in menu_items if m["name"].lower() in q]
    if exact:
        m = exact[0]
        al = ", ".join(m["allergens"]) if m["allergens"] else "нет"
        st_txt = f"В наличии {m['stock']} шт." if m["stock"] > 0 else "Сейчас нет в наличии / точка закрыта"
        return (
            f"**{m['name']}** ({m['location']}) — **{m['final_price']} ₽** ({st_txt}). "
            f"Калорийность: **{m['kcal']} ккал**. "
            f"Состав: {', '.join(m['ingredients'])}. Аллергены: **{al}**. Время: ~**{m['total_min']} мин**."
        )

    if not filtered:
        return "По заданным условиям среди блюд в наличии ничего не найдено. Попробуйте изменить фильтры или Конструктор."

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
    txt_col = "#F5EFEA" if dark else "#4A4340"
    grid_col = "rgba(199,190,183,0.16)" if dark else "rgba(124,124,124,0.14)"
    hover_bg = "#2B2725" if dark else "#FFFFFF"
    hover_border = "#524A45" if dark else "#E3DBD4"
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=42, b=20),
        font=dict(family="Inter, sans-serif", color=txt_col, size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color=txt_col)),
        dragmode=False,
        hovermode="closest",
        hoverlabel=dict(bgcolor=hover_bg, bordercolor=hover_border, font=dict(color=txt_col, size=12)),
        clickmode="none",
    )
    fig.update_xaxes(fixedrange=True, gridcolor=grid_col, tickfont=dict(color=txt_col), title_font=dict(color=txt_col))
    fig.update_yaxes(fixedrange=True, gridcolor=grid_col, tickfont=dict(color=txt_col), title_font=dict(color=txt_col))
    return fig


def _render_static_chart(fig: go.Figure, height: int = 350) -> None:
    styled = _style_fig(fig, height)
    try:
        st.plotly_chart(styled, width="stretch", config=STATIC_PLOT_CONFIG)
    except TypeError:
        st.plotly_chart(styled, use_container_width=True, config=STATIC_PLOT_CONFIG)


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
            {"Время": "11:10", "Зачётка": "260101", "Корпус": "ИнПИТ", "Студент": "Соколов А.С.", "Событие": "П-1: Обед / предзаказ до 12:30", "Баллы": "+5 Б"},
            {"Время": "13:15", "Зачётка": "260110", "Корпус": "ИнПИТ", "Студент": "Захарова Ю.И.", "Событие": "К-1: Поздняя отмена в пик", "Баллы": "-8 Б"},
            {"Время": "14:25", "Зачётка": "260102", "Корпус": "СЭИ", "Студент": "Кузнецова А.П.", "Событие": "П-2: Выкуп остатков 14:15–15:00", "Баллы": "+6 Б"},
        ]


def _render_theme_toggle_corner() -> None:
    """Кнопка переключения Светлой и Тёмной темы в правом верхнем углу экрана."""
    dark = _is_dark()
    _c_left, c_right = st.columns([6.5, 1.5])
    with c_right:
        btn_lbl = "☀️ Светлая тема" if dark else "🌙 Тёмная тема"
        if st.button(btn_lbl, key="global_theme_toggle", use_container_width=True):
            st.session_state.ui_theme = "light" if dark else "dark"
            st.rerun()


def _apply_theme_css() -> None:
    dark = _is_dark()
    if dark:
        app_bg, side_bg, card_bg = "#1D1B1A", "#252220", "#2A2624"
        input_bg, border_c = "#332E2B", "#4B443F"
        text_c, muted_c = "#F5EFEA", "#C4BBB4"
        tab_bg, tab_txt = "#2A2624", "#C4BBB4"
        drop_bg = "#252220"
        btn_sec_bg, btn_sec_txt = "#36312E", "#F5EFEA"
        alert_bg, alert_border = "#28322F", BRAND_SAGE
        delta_bg, delta_txt = "#253631", "#A3D5C5"
        tab_active = BRAND_PEACH
    else:
        app_bg, side_bg, card_bg = "#F8F6F3", "#FFFFFF", "#FFFFFF"
        input_bg, border_c = "#FFFFFF", "#E4DDD6"
        text_c, muted_c = "#3F3A37", "#736C67"
        tab_bg, tab_txt = "#FAF8F6", "#6D6763"
        drop_bg = "#F5F9F7"
        btn_sec_bg, btn_sec_txt = "#FFFFFF", "#3F3A37"
        alert_bg, alert_border = BRAND_SAGE_SOFT, "#B7D3C9"
        delta_bg, delta_txt = BRAND_SAGE_SOFT, "#37695B"
        tab_active = BRAND_SAGE

    st.markdown(
        f"""
        <style>
        .stApp, [data-testid="stHeader"] {{ background-color: {app_bg} !important; color: {text_c} !important; }}
        [data-testid="stSidebar"] {{ background-color: {side_bg} !important; border-right: 1px solid {border_c}; }}

        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4,
        [data-testid="stMarkdownContainer"] li,
        [data-testid="stCaptionContainer"],
        [data-testid="stWidgetLabel"] p,
        .stRadio label p,
        .stSelectSlider label p,
        .stSlider label p {{ color: {text_c} !important; }}

        /* Уведомления: чистая одинарная рамка и мягкий второй цвет */
        [data-testid="stAlert"] {{
            background-color: {alert_bg} !important;
            border: 1px solid {alert_border} !important;
            border-left: 4px solid {BRAND_SAGE} !important;
            color: {text_c} !important;
            border-radius: 12px !important;
        }}
        [data-testid="stAlert"] > div {{
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: {text_c} !important;
        }}
        [data-testid="stAlert"] p,
        [data-testid="stAlert"] span,
        [data-testid="stAlert"] strong {{ color: {text_c} !important; }}

        /* Инпуты, селекты, мультиселекты и выпадающие меню */
        [data-baseweb="input"],
        [data-baseweb="base-input"],
        [data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            border-color: {border_c} !important;
            color: {text_c} !important;
        }}
        [data-baseweb="input"] input,
        [data-baseweb="select"] span,
        [data-baseweb="select"] div {{ color: {text_c} !important; }}
        [data-baseweb="tag"] {{
            background-color: {BRAND_SAGE_SOFT if not dark else "#2D423C"} !important;
            border: 1px solid {BRAND_SAGE} !important;
            color: {text_c} !important;
        }}
        [data-baseweb="tag"] span {{ color: {text_c} !important; }}
        [data-baseweb="popover"],
        [data-baseweb="menu"],
        ul[role="listbox"] {{
            background-color: {card_bg} !important;
            border: 1px solid {border_c} !important;
            color: {text_c} !important;
        }}
        ul[role="listbox"] li {{ color: {text_c} !important; }}
        ul[role="listbox"] li:hover {{ background-color: {input_bg} !important; }}

        /* Expander и загрузчик файлов */
        [data-testid="stExpander"] {{
            background-color: {card_bg} !important;
            border: 1px solid {border_c} !important;
            border-radius: 12px !important;
        }}
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {{ color: {text_c} !important; }}
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {drop_bg} !important;
            border: 1px dashed {BRAND_SAGE} !important;
            color: {text_c} !important;
        }}
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] small {{ color: {muted_c} !important; }}
        [data-testid="stFileUploaderDropzone"] button {{
            background-color: {btn_sec_bg} !important;
            color: {btn_sec_txt} !important;
            border: 1px solid {border_c} !important;
        }}

        /* Метрики и дельты с лёгким вторым цветом (шалфей) */
        [data-testid="stMetric"], [data-testid="stMetric"] * {{
            pointer-events: none !important;
            user-select: none !important;
            -webkit-user-select: none !important;
            cursor: default !important;
        }}
        [data-testid="stMetric"] {{
            background-color: {card_bg} !important;
            border: 1px solid {border_c};
            border-top: 3px solid {BRAND_SAGE};
            border-radius: 14px;
            padding: 14px 18px;
            box-shadow: 0 2px 8px rgba(30, 28, 27, 0.05);
        }}
        [data-testid="stMetricLabel"] p {{ color: {muted_c} !important; }}
        [data-testid="stMetricValue"] div {{ color: {text_c} !important; font-size: 1.4rem !important; }}
        [data-testid="stMetricDelta"] {{
            background-color: {delta_bg} !important;
            color: {delta_txt} !important;
            border-radius: 999px !important;
            padding: 2px 8px !important;
        }}
        [data-testid="stMetricDelta"] div,
        [data-testid="stMetricDelta"] svg {{ color: {delta_txt} !important; fill: {delta_txt} !important; }}

        .modebar-container, [data-testid="stElementToolbar"] {{ display: none !important; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {card_bg} !important;
            border-radius: 16px !important;
            border: 1px solid {border_c} !important;
            box-shadow: 0 2px 10px rgba(30, 28, 27, 0.04);
        }}

        /* Кнопки без двойных рамок: рамка только на button, на p — чистый текст */
        .stButton > button[kind="primary"] {{
            background-color: {BRAND_PEACH} !important;
            border: 1px solid {BRAND_TERRA} !important;
            border-radius: 10px !important;
            color: #3D3532 !important;
            font-weight: 700 !important;
        }}
        .stButton > button[kind="primary"] p {{
            background: transparent !important;
            border: none !important;
            color: #3D3532 !important;
            font-weight: 700 !important;
        }}
        .stButton > button[kind="primary"]:hover {{ background-color: #EBB795 !important; }}

        .stButton > button[kind="secondary"] {{
            background-color: {btn_sec_bg} !important;
            color: {btn_sec_txt} !important;
            border: 1px solid {border_c} !important;
            border-radius: 10px !important;
        }}
        .stButton > button[kind="secondary"] p {{
            background: transparent !important;
            border: none !important;
            color: {btn_sec_txt} !important;
        }}
        .stButton > button[kind="secondary"]:hover {{
            border-color: {BRAND_SAGE} !important;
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
        </style>
        """,
        unsafe_allow_html=True,
    )


def _highlight_ingredients_html(ingredients: List[str], allergens: List[str]) -> str:
    parts = []
    for ing in ingredients:
        low = ing.lower()
        is_allergen = any(any(k in low for k in ALLERGEN_KEYWORDS.get(al, [])) for al in allergens)
        is_spicy_ing = any(k in low for k in ["чили", "халапеньо", "шрирача", "имбир", "остр"])
        if is_allergen:
            parts.append(f'<span style="background:#FEE2E2;color:#B91C1C;padding:1px 5px;border-radius:4px;font-weight:600;">⚠ {ing}</span>')
        elif is_spicy_ing:
            parts.append(f'<span style="background:#FFEDD5;color:#C2410C;padding:1px 5px;border-radius:4px;font-weight:600;">🌶 {ing}</span>')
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
        raw_stock = st.session_state.menu_stock.get(name, base["stock"])
        is_stol = base["location"] == "Столовая"
        is_perishable = base["category"] in PERISHABLE_CATEGORIES

        # После 15:00 столовая закрыта — её блюда недоступны к заказу
        stock = 0 if (is_stol and advice["is_stol_closed"]) else raw_stock

        r_sum, r_cnt = st.session_state.menu_ratings.get(name, [base["rating_sum"], base["rating_cnt"]])
        rating = round(r_sum / max(1, r_cnt), 2)

        is_rescue_item = False
        if is_stol and not advice["is_stol_closed"]:
            if advice["is_rescue_2"] and is_perishable and stock > 0:
                disc_pct = advice["rescue_discount_now"]
                is_rescue_item = True
            elif advice["is_rescue_1"] and is_perishable and stock >= 5:
                disc_pct = advice["rescue_discount_now"]
                is_rescue_item = True
            elif advice["is_happy_hour"]:
                disc_pct = advice["fresh_discount_now"]
            else:
                disc_pct = advice["discount_now"]
        else:
            disc_pct = 0

        final_price = int(round(base["base_price"] * (1 - disc_pct / 100.0)))
        queue_min = advice["wait_stol"] if is_stol else advice["cafe_waits"].get(base["location"], 2.0)
        total_min = int(round(base["prep_min"] + queue_min))

        items.append(
            {
                **base,
                "stock": stock,
                "rating": rating,
                "rating_cnt": r_cnt,
                "disc_pct": disc_pct,
                "is_rescue_item": is_rescue_item,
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
    """Общий блок расписания всех пар СГТУ по времени (столовая до 15:00, кафе до 19:30)."""
    st.subheader("🕐 Расписание всех пар СГТУ и окон нагрузки (08:00–19:30)")
    st.info(f"**Сейчас ({current_time}):** {get_current_pair_status(current_time)} · Промежуток 19:30–00:00 исключён из модели.")
    df_pairs = pd.DataFrame(
        [
            {
                "Пара": p["pair"],
                "Время пары": f"{p['start']} – {p['end']}",
                "Перемена после пары": p["break"],
                "Оценка загруженности": p["load"],
                "Рекомендация фуд-хаба": p["advice"],
            }
            for p in PAIRS_SCHEDULE
        ]
    )
    _render_table(df_pairs)


def _render_campus_buildings_charts(slots_df: pd.DataFrame, bld_df: pd.DataFrame) -> None:
    """Две диаграммы: нагрузка по слотам (до 19:30, пик после 3-й пары) и вклад 8 корпусов."""
    c1, c2 = st.columns(2)
    with c1:
        colors = [ACCENT_RED if "ПИК" in s else (BRAND_SAGE if p <= 30 else BRAND_PEACH) for s, p in zip(slots_df["Этап учебного дня"], slots_df["Загрузка (%)"])]
        fig_s = go.Figure(
            go.Bar(
                x=slots_df["Временной слот"],
                y=slots_df["Всего (чел.)"],
                marker_color=colors,
                text=[f"{int(v)} ({int(round(p))}%)" for v, p in zip(slots_df["Всего (чел.)"], slots_df["Загрузка (%)"])],
                textposition="outside",
            )
        )
        fig_s.update_layout(title="Поток 8 корпусов по времени (08:00–19:30, пик после 3-й пары)")
        fig_s.update_yaxes(title="Человек за слот", range=[0, int(slots_df["Всего (чел.)"].max() * 1.18)])
        _render_static_chart(fig_s, 330)

    with c2:
        bld_sorted = bld_df.sort_values("Пик после 3-й пары", ascending=True)
        fig_b = go.Figure(
            go.Bar(
                y=bld_sorted["Кратко"],
                x=bld_sorted["Пик после 3-й пары"],
                orientation="h",
                marker_color=BRAND_TERRA,
                text=[f"{v} чел. ({s}%)" for v, s in zip(bld_sorted["Пик после 3-й пары"], bld_sorted["Доля в пике (%)"])],
                textposition="outside",
            )
        )
        fig_b.update_layout(title="Вклад 8 корпусов СГТУ в пик после 3-й пары (13:00–13:40)")
        fig_b.update_xaxes(title="Человек в пик", range=[0, int(bld_sorted["Пик после 3-й пары"].max() * 1.32)])
        _render_static_chart(fig_b, 330)


def _render_student_login() -> Optional[dict]:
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

    st.markdown("### 🎓 Вход в личный кабинет по номеру зачётной книжки")
    c1, c2 = st.columns([1.2, 1])

    with c1:
        with st.container(border=True):
            st.subheader("Авторизация студента СГТУ")
            z_input = st.text_input("Введите номер зачётной книжки:", placeholder="Например: 260101")
            if st.button("Войти по зачётке", type="primary", use_container_width=True):
                code = z_input.strip()
                found = next((s for s in students if s["zachetka"] == code), None)
                if found:
                    st.session_state.logged_zachetka = found["zachetka"]
                    st.toast(f"Добро пожаловать, {found['fio']}!")
                    st.rerun()
                else:
                    st.error("Зачётка не найдена. Проверьте номер или зарегистрируйте новую справа.")

            if st.button("👀 Быстрый просмотр очередей и меню без зачётки", key="guest_login_btn", use_container_width=True):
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
            st.subheader("➕ Регистрация новой зачётки")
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
                    st.toast(f"Зачётка № {zc} ({new_bld}) зарегистрирована!")
                    st.rerun()

    with st.expander("📋 Список действующих зачёток по корпусам"):
        demo_tbl = pd.DataFrame(
            [
                {"Зачётка": s["zachetka"], "ФИО": s["fio"], "Корпус": s["building"], "Группа": s["group"], "Балл": s["campus_score"], "Бонусы": s["bonuses"]}
                for s in students
            ]
        )
        _render_table(demo_tbl)

    return None


def _render_dish_card(item: dict, stu: dict, key_prefix: str) -> None:
    dark = _is_dark()
    out_of_stock = item["stock"] <= 0
    border_col = ACCENT_RED if out_of_stock else (BRAND_TERRA if item["is_fav"] else ("#524A45" if dark else "#E3DBD4"))
    bg_col = ("#25211F" if out_of_stock else "#2B2725") if dark else ("#FAF7F4" if out_of_stock else "#FFFFFF")
    title_col = "#F5EFEA" if dark else "#4A4340"
    sub_col = "#DDD5CE" if dark else "#5A524E"
    meta_col = "#B8AEA6" if dark else BRAND_GREY

    top_badges = []
    if item["is_fav"]:
        top_badges.append(f'<span style="background:{BRAND_PEACH};color:#3D3532;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">❤️ Избранное</span>')
    if item.get("is_rescue_item") and not out_of_stock:
        top_badges.append(f'<span style="background:#DCFCE7;color:#166534;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">♻️ Спасение остатков −{item["disc_pct"]}%</span>')
    if item["is_day_dish"] and not out_of_stock:
        top_badges.append(f'<span style="background:{BRAND_DARK};color:{BRAND_PEACH};padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">🔥 Товар дня</span>')
    if item["is_top_week"] and not out_of_stock:
        top_badges.append(f'<span style="background:#EFE7E0;color:#5A4E4A;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">📈 Топ недели ({item["week_sales"]} шт.)</span>')
    elif item["is_top_month"] and not out_of_stock:
        top_badges.append(f'<span style="background:#E7E2DE;color:#5A4E4A;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">🏆 Топ месяца ({item["month_sales"]} шт.)</span>')

    diet_badges = []
    if item["halal"]:
        diet_badges.append('<span style="background:#ECFDF5;color:#166534;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">☪ Халяль</span>')
    if item["spicy"]:
        diet_badges.append('<span style="background:#FFEDD5;color:#C2410C;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">🌶 Острое</span>')
    if item["diabetic"]:
        diet_badges.append('<span style="background:#EFF6FF;color:#1E40AF;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">💙 Для диабетиков</span>')
    if item["sport"]:
        diet_badges.append('<span style="background:#F5F3FF;color:#6B21A8;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">💪 Для спортсменов</span>')
    if item["allergens"]:
        diet_badges.append(f'<span style="background:#FEE2E2;color:#B91C1C;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:700;">⚠ Аллергены: {", ".join(item["allergens"])}</span>')
    else:
        diet_badges.append('<span style="background:#ECFDF5;color:#047857;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">✓ Без частых аллергенов</span>')

    if item["disc_pct"] > 0 and not out_of_stock:
        price_col = BRAND_PEACH if dark else BRAND_TERRA
        price_html = f'<span style="text-decoration:line-through;color:{meta_col};font-size:13px;margin-right:6px;">{item["base_price"]} ₽</span><span style="color:{price_col};font-size:19px;font-weight:800;">{item["final_price"]} ₽</span>'
    else:
        price_html = f'<span style="color:{title_col};font-size:19px;font-weight:800;">{item["final_price"]} ₽</span>'

    if out_of_stock:
        stock_right_html = '<span style="background:#FEE2E2;color:#B91C1C;padding:4px 10px;border-radius:8px;font-size:12px;font-weight:800;border:1px solid #FCA5A5;">НЕТ В НАЛИЧИИ</span>'
    elif dark:
        stock_right_html = f'<span style="background:#383330;color:#F5EFEA;padding:3px 9px;border-radius:8px;font-size:12px;font-weight:600;">В наличии: {item["stock"]} шт.</span>'
    else:
        stock_right_html = f'<span style="background:#F4EFEA;color:#4A4340;padding:3px 9px;border-radius:8px;font-size:12px;font-weight:600;">В наличии: {item["stock"]} шт.</span>'

    stars = "★" * int(round(item["rating"])) + "☆" * (5 - int(round(item["rating"])))
    ing_html = _highlight_ingredients_html(item["ingredients"], item["allergens"])

    with st.container(border=True):
        st.markdown(
            f"""
            <div style="background:{bg_col};border-left:4px solid {border_col};padding:6px 10px;border-radius:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                    <div>
                        <span style="font-size:17px;font-weight:700;color:{title_col};">{item['name']}</span>
                        <span style="font-size:12px;color:{meta_col};margin-left:8px;">{item['location']} · {item['category']}</span>
                    </div>
                    <div style="display:flex;align-items:center;gap:10px;">
                        {price_html}
                        {stock_right_html}
                    </div>
                </div>
                <div style="margin:6px 0;display:flex;gap:6px;flex-wrap:wrap;">{''.join(top_badges)}</div>
                <div style="font-size:13px;color:{sub_col};margin:6px 0;">
                    <b>Состав:</b> {ing_html}
                </div>
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:12.5px;color:{meta_col};margin:6px 0;">
                    <span><b>Калорийность:</b> {item['kcal']} ккал</span>
                    <span><b>⏱ Готовка и выдача:</b> ~{item['total_min']} мин (готовка {item['prep_min']} + очередь {item['queue_min']:.0f})</span>
                    <span style="color:{BRAND_TERRA};font-weight:700;">{stars} {item['rating']:.1f}/5 ({item['rating_cnt']})</span>
                </div>
                <div style="margin-top:6px;display:flex;gap:5px;flex-wrap:wrap;">{''.join(diet_badges)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        a1, a2, a3 = st.columns([1.1, 1.3, 1.2])
        with a1:
            fav_lbl = "💔 Убрать из избранного" if item["is_fav"] else "❤️ В избранное"
            if st.button(fav_lbl, key=f"{key_prefix}_fav_{item['name']}", use_container_width=True):
                if item["name"] in stu["favorites"]:
                    stu["favorites"].remove(item["name"])
                else:
                    stu["favorites"].append(item["name"])
                st.rerun()
        with a2:
            if out_of_stock:
                st.button("Нет в наличии", key=f"{key_prefix}_add_{item['name']}", disabled=True, use_container_width=True)
            else:
                if st.button("🛒 Добавить в заказ", key=f"{key_prefix}_add_{item['name']}", type="primary", use_container_width=True):
                    st.session_state.cart.append(
                        {
                            "name": item["name"], "location": item["location"], "price": item["final_price"],
                            "kcal": item["kcal"], "protein": item["protein"], "fat": item["fat"],
                            "carbs": item["carbs"], "prep_min": item["total_min"], "removed": [], "addons": [],
                        }
                    )
                    st.toast(f"«{item['name']}» добавлено в Конструктор заказа!")
                    st.rerun()
        with a3:
            with st.popover("⭐ Оценить (1–5)"):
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
                    st.toast(f"Оценка {new_rate}/5 сохранена (+2 Б по системе «Пряник»)!")
                    st.rerun()


def render_student_view(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    current_time: str,
    is_friday: bool = False,
) -> None:
    stu = _render_student_login()
    if stu is None:
        return

    tier_info = get_student_tier(stu["bonuses"], stu["benefit"], stu["campus_score"])
    advice = get_student_live_advice(caf_df, adj_df, current_time, tier_info, is_friday=is_friday)
    menu_items, dish_of_day = _build_enriched_menu(caf_df, adj_df, advice, stu)
    slots_df, bld_df = compute_campus_buildings_load()

    h1, h2 = st.columns([4, 1])
    with h1:
        st.markdown(f"### 🪪 Личный кабинет студента · Зачётка № {stu['zachetka']} · Корпус {stu['building']}")
    with h2:
        if st.button("🚪 Выйти из зачётки", use_container_width=True):
            st.session_state.logged_zachetka = None
            st.rerun()

    card_col, kpi_col = st.columns([1.25, 2])
    with card_col:
        card_grad = (
            "linear-gradient(135deg, #8F3A2B 0%, #B84A39 100%)"
            if tier_info["status_short"] == "Риск"
            else "linear-gradient(135deg, #4E6E64 0%, #6D6865 55%, #B87A56 100%)"
        )
        st.markdown(
            f"""
            <div style="
                background: {card_grad};
                color: #FFFFFF;
                border-radius: 18px;
                padding: 18px 20px;
                box-shadow: 0 10px 24px rgba(30, 28, 27, 0.22);
            ">
                <div style="display:flex; justify-content:space-between; font-size:12px; opacity:0.92;">
                    <span>ЗАЧЁТКА СГТУ · {stu['building'].upper()}</span>
                    <span>{tier_info['tier'].upper()}</span>
                </div>
                <div style="font-size:19px; font-weight:700; margin:10px 0 4px 0; color:#FFFFFF;">
                    {stu['fio']}
                </div>
                <div style="font-size:13px; opacity:0.92; margin-bottom:12px; color:#FFFFFF;">
                    Зачётка № <b>{stu['zachetka']}</b> · {stu['group']} · {stu['benefit']}
                </div>
                <div style="display:flex; justify-content:space-between; border-top:1px solid rgba(255,255,255,0.28); padding-top:10px; font-size:13px;">
                    <span>Рейтинг: <b>{stu['campus_score']}/100</b></span>
                    <span>Бонусы: <b>{stu['bonuses']} Б</b></span>
                    <span>Скидка: <b>{advice['discount_now']}%</b></span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with kpi_col:
        k1, k2, k3 = st.columns(3)
        if advice["is_stol_closed"]:
            k1.metric("Столовая", "Закрыта", "Работает 08:00–15:00")
        else:
            k1.metric("Очередь в Столовой", f"~{advice['wait_stol']} мин", "Пик после 3-й пары" if advice["is_peak"] else "Комфортное окно")
        k2.metric("Скидка по зачётке", f"{advice['discount_now']}%", f"Кешбэк: {tier_info['cashback_pct']}% · {tier_info['status_short']}")
        k3.metric("Товар дня", dish_of_day, f"В корзине: {len(st.session_state.cart)} поз.")

        st.caption(f"🕐 **Расписание ({current_time}):** {get_current_pair_status(current_time)}")
        if advice["is_stol_closed"]:
            st.info(
                f"🔒 **Столовая закрылась в 15:00 ({current_time}).** "
                "Заказы принимают Кафе у входа и Кофейня в корпусе Б (открыты до 19:30)."
            )
        elif advice["is_peak"]:
            st.warning(
                f"⏳ **Пик после 3-й пары ({current_time}, очередь ~{advice['wait_stol']} мин).** "
                "Скидки и списание бонусов отключены (соцльгота сохраняется). "
                "Оформите предзаказ до 12:30 (+5 Б) или на 13:45+ (+6 Б)."
            )
        elif advice["is_rescue_2"]:
            st.success(
                f"🔥 **Финальный слив остатков до 15:00 ({current_time})!** "
                f"Скидка **{advice['rescue_discount_now']}%** на скоропортящиеся блюда (супы, горячее, салаты). "
                "Бонусы поверх акции не списываются."
            )
        elif advice["is_rescue_1"]:
            st.success(
                f"♻️ **Окно спасения остатков ({current_time})!** "
                f"Скидка **{advice['rescue_discount_now']}%** на скоропорт с остатком от 5 порц. "
                "Бонусы поверх акции не списываются."
            )
        elif advice["is_buffer"]:
            st.info(
                f"🛡️ **Буферное окно после пика ({current_time}).** "
                f"Очередь ~**{advice['wait_stol']} мин**, действует базовая скидка **{advice['discount_now']}%** + кешбэк **{tier_info['cashback_pct']}%**. "
                "Скидки на остатки откроются в 14:15."
            )
        else:
            st.success(
                f"✅ **Утренний непик ({current_time})!** Очередь ~**{advice['wait_stol']} мин**, "
                f"скидка **{advice['discount_now']}%** (предзаказ до {tier_info['preorder_discount_pct']}%) + кешбэк **{tier_info['cashback_pct']}%** баллами."
            )

    with st.container(border=True):
        st.markdown(f"#### 🚦 Куда пойти прямо сейчас ({current_time})?")
        points = []
        if advice["is_stol_closed"]:
            points.append(("Столовая", None, "Закрыта с 15:00"))
        else:
            stol_note = f"Скидка {advice['discount_now']}%" if advice["discount_now"] > 0 else "Без скидок (пик)"
            points.append(("Столовая", advice["wait_stol"], stol_note))
        for loc, w in advice["cafe_waits"].items():
            points.append((loc, w, "Соседнее кафе (до 19:30)"))

        open_points = [p for p in points if p[1] is not None]
        best_loc = min(open_points, key=lambda x: x[1])[0] if open_points else ""

        p_cols = st.columns(len(points) + 1)
        for col, (p_name, p_wait, p_note) in zip(p_cols[:-1], points):
            if p_wait is None:
                col.markdown(f"**{p_name}** \n🔒 Закрыта \n*{p_note}*")
            else:
                badge = "🔴 Пик" if p_wait >= 5.0 else ("🟡 Умеренно" if p_wait >= 3.0 else "🟢 Свободно")
                fast_tag = " · **✅ Быстрее всех**" if p_name == best_loc else ""
                col.markdown(f"**{p_name}**{fast_tag} \n{badge} · **~{p_wait:.1f} мин** \n*{p_note}*")

        with p_cols[-1]:
            if st.button(
                "🍱 Комбо дня в 1 клик\n(Суп + Горячее)",
                key="btn_quick_combo",
                type="primary",
                disabled=advice["is_stol_closed"],
                use_container_width=True,
            ):
                soup = next(
                    (m for m in menu_items if m["location"] == "Столовая" and m["category"] == "Супы" and m["stock"] > 0),
                    None,
                )
                hot = next(
                    (m for m in menu_items if m["location"] == "Столовая" and m["category"] == "Горячее" and m["stock"] > 0),
                    None,
                )
                picked = [m for m in (soup, hot) if m is not None]
                if not picked:
                    st.warning("Позиции для комбо дня сейчас закончились.")
                else:
                    for pick in picked:
                        st.session_state.cart.append(
                            {
                                "name": pick["name"],
                                "location": pick["location"],
                                "price": pick["final_price"],
                                "kcal": pick["kcal"],
                                "protein": pick["protein"],
                                "fat": pick["fat"],
                                "carbs": pick["carbs"],
                                "prep_min": pick["total_min"],
                                "removed": [],
                                "addons": [],
                            }
                        )
                    names_txt = " + ".join(p["name"] for p in picked)
                    total_p = sum(p["final_price"] for p in picked)
                    st.toast(f"Добавлено: {names_txt} ({total_p} ₽). Перейдите в «Конструктор» для оплаты.")
                    st.rerun()

    st_tab1, st_tab2, st_tab3, st_tab4, st_tab_hm, st_tab5, st_tab6 = st.tabs(
        [
            "🍽️ Полное меню",
            f"❤️ Избранное ({len(stu['favorites'])})",
            f"🛒 Конструктор ({len(st.session_state.cart)})",
            "🕐 Расписание пар и корпуса",
            "🔥 Тепловые карты",
            "⚖️ Кнут и пряник",
            "🤖 Ассистент",
        ]
    )

    with st_tab1:
        with st.container(border=True):
            st.subheader("🔎 Поиск и фильтры меню")
            f1, f2, f3, f4 = st.columns([1.8, 1.1, 1.1, 1.2])
            search_q = f1.text_input("Поиск по названию или составу:", placeholder="курица, борщ, гречка, сыр...")
            cat_filter = f2.selectbox("Тип блюда:", ["Все", "Горячее", "Супы", "Салаты", "Закуски", "Напитки", "Выпечка"])
            avail_filter = f3.selectbox("Готовность / наличие:", ["Все (нет в наличии внизу)", "Только в наличии", "Быстро (до 6 мин)"])
            sort_mode = f4.selectbox(
                "Сортировка:",
                [
                    "Умная (Избранное → Товар дня → Популярные)",
                    "Популярные за неделю",
                    "Популярные за месяц",
                    "Высокий рейтинг",
                    "Сначала дешевле",
                    "Сначала легче (меньше ккал)",
                ],
            )

            g1, g2, g3 = st.columns([1.2, 1.3, 1.5])
            price_range = g1.slider("Ценовой диапазон (₽):", 50, 260, (50, 260), 10)
            excl_allergens = g2.multiselect("Исключить аллергены:", ["Глютен", "Молочное", "Яйца", "Орехи", "Кунжут", "Горчица"], placeholder="Выберите аллергены...")
            diet_tags = g3.multiselect("Особенности питания:", ["Халяль", "Для диабетиков", "Для спортсменов", "Острое", "До 300 ккал"], placeholder="Выберите особенности...")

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
            if not (price_range[0] <= m["final_price"] <= price_range[1]):
                continue
            if excl_allergens and any(al in m["allergens"] for al in excl_allergens):
                continue
            if "Халяль" in diet_tags and not m["halal"]:
                continue
            if "Для диабетиков" in diet_tags and not m["diabetic"]:
                continue
            if "Для спортсменов" in diet_tags and not m["sport"]:
                continue
            if "Острое" in diet_tags and not m["spicy"]:
                continue
            if "До 300 ккал" in diet_tags and m["kcal"] > 300:
                continue
            filtered.append(m)

        def _sort_key(x: dict):
            oos = 1 if x["stock"] <= 0 else 0
            if sort_mode == "Умная (Избранное → Товар дня → Популярные)":
                return (oos, 0 if x["is_fav"] else 1, 0 if x["is_day_dish"] else 1, -x["week_sales"], -x["month_sales"])
            if sort_mode == "Популярные за неделю":
                return (oos, -x["week_sales"], -x["rating"])
            if sort_mode == "Популярные за месяц":
                return (oos, -x["month_sales"], -x["rating"])
            if sort_mode == "Высокий рейтинг":
                return (oos, -x["rating"], -x["week_sales"])
            if sort_mode == "Сначала дешевле":
                return (oos, x["final_price"])
            return (oos, x["kcal"], x["final_price"])

        filtered.sort(key=_sort_key)
        st.caption(f"Найдено блюд: **{len(filtered)}** (наверху — избранные и «Товар дня», отсутствующие — внизу списка).")
        if not filtered:
            st.info("По выбранным фильтрам блюд не найдено.")
        else:
            for item in filtered:
                _render_dish_card(item, stu, "all")

    with st_tab2:
        fav_items = [m for m in menu_items if m["is_fav"]]
        fav_items.sort(key=lambda x: (1 if x["stock"] <= 0 else 0, -x["week_sales"]))
        if not fav_items:
            st.info("Список Избранного пуст. Нажмите «❤️ В избранное» на любом блюде.")
        else:
            for item in fav_items:
                _render_dish_card(item, stu, "fav")

    with st_tab3:
        c_build, c_cart = st.columns([1.25, 1])
        with c_build:
            with st.container(border=True):
                st.subheader("🛠️ Конструктор блюда (изменение состава)")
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
                    if st.button("➕ Добавить в корзину", type="primary", use_container_width=True):
                        st.session_state.cart.append(
                            {
                                "name": chosen["name"], "location": chosen["location"],
                                "price": chosen["final_price"] + add_p, "kcal": chosen["kcal"] + add_k,
                                "protein": chosen["protein"] + add_pr, "fat": chosen["fat"] + add_f,
                                "carbs": chosen["carbs"] + add_c, "prep_min": chosen["total_min"] + (1 if sel_addons else 0),
                                "removed": rem_opts, "addons": sel_addons,
                            }
                        )
                        st.toast(f"«{chosen['name']}» добавлено в корзину!")
                        st.rerun()

        with c_cart:
            with st.container(border=True):
                st.subheader("💳 Корзина и оплата по зачётке")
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
                        if r_r.button("✕", key=f"del_cart_{idx}"):
                            st.session_state.cart.pop(idx)
                            st.rerun()
                    st.divider()
                    pickup_slot = st.selectbox(
                        "Окно получения заказа:",
                        [
                            f"Сейчас ({current_time}, ~{max_wait} мин)",
                            "Предзаказ до 12:30 (утреннее окно, +5 Б «Пряник»)",
                            "Предзаказ до 3-й пары: 11:15 (непик, +5 Б «Пряник»)",
                            "Предзаказ после пика: 14:05 (буфер, кешбэк, +6 Б «Пряник»)",
                        ],
                    )
                    _pay_method = st.radio("Способ оплаты:", ["СБП / Карта Мир", "Зачётная карта + бонусы"], horizontal=True)

                    if not advice["bonus_spend_allowed"]:
                        max_b = 0
                        use_b = 0
                        st.caption("ℹ️ Списание бонусов отключено в пик и на акции спасения остатков (защита маржи).")
                    else:
                        # Потолок суммарной выгоды (скидка + бонусы) <= 20% на свежие блюда
                        remaining_bonus_share = max(0, MAX_FRESH_TOTAL_DISCOUNT_PCT - advice["discount_now"]) / 100.0
                        max_b = min(stu["bonuses"], int(total_sum * remaining_bonus_share))
                        if max_b >= 5:
                            use_b = st.slider(
                                f"Списать бонусы (лимит с учётом скидки — до {int(round(remaining_bonus_share * 100))}%):",
                                0,
                                max_b,
                                0,
                                5,
                            )
                        else:
                            use_b = 0
                            st.caption("ℹ️ Лимит суммарной скидки (20%) уже выбран или недостаточно бонусов.")

                    to_pay = max(0, total_sum - use_b)
                    st.markdown(f"**К оплате:** **{to_pay} ₽** ({total_kcal} ккал)")

                    if st.button("✅ Оплатить и оформить заказ", type="primary", use_container_width=True):
                        for ci in st.session_state.cart:
                            if st.session_state.menu_stock.get(ci["name"], 0) > 0:
                                st.session_state.menu_stock[ci["name"]] -= 1

                        cur_m = str_to_min(current_time)
                        is_preorder = "Предзаказ" in pickup_slot
                        is_before_1230 = ("до 12:30" in pickup_slot) or ("11:15" in pickup_slot) or (cur_m < 12 * 60 + 30)

                        if "14:05" in pickup_slot:
                            score_add = 6
                            event_lbl = "П-2/П-3: Предзаказ на 14:05"
                        elif is_preorder or is_before_1230:
                            score_add = 5
                            event_lbl = "П-1/П-3: Предзаказ / обед до пика"
                        else:
                            score_add = 2
                            event_lbl = "Обычный заказ"

                        is_rewarded = is_preorder or is_before_1230 or advice["is_offpeak"]
                        cashback_pts = int(round(to_pay * tier_info["cashback_pct"] / 100.0)) if is_rewarded else 0
                        earned_pts = max(cashback_pts, 5 if not advice["is_happy_hour"] else 0)

                        stu["bonuses"] = max(0, stu["bonuses"] - use_b) + earned_pts
                        stu["campus_score"] = min(100, stu["campus_score"] + score_add)
                        stu["last_reason"] = f"+{score_add} Б (Пряник): {event_lbl}"
                        if is_rewarded:
                            stu["offpeak_visits"] += 1

                        order_num = f"ЗК-{101 + len(st.session_state.orders_history)}"
                        st.session_state.orders_history.insert(
                            0,
                            {
                                "Заказ": order_num,
                                "Зачётка": stu["zachetka"],
                                "Корпус": stu["building"],
                                "Получение": pickup_slot,
                                "Оплачено (₽)": to_pay,
                                "Пряник": f"+{score_add} Б",
                            },
                        )
                        st.session_state.carrot_stick_log.insert(
                            0,
                            {
                                "Время": current_time,
                                "Зачётка": stu["zachetka"],
                                "Корпус": stu["building"],
                                "Студент": stu["fio"],
                                "Событие": f"{event_lbl} ({order_num})",
                                "Баллы": f"+{score_add} Б",
                            },
                        )
                        st.session_state.cart = []
                        st.toast(f"Заказ {order_num} оформлен! +{score_add} Б («Пряник») и +{earned_pts} кешбэк-бонусов.")
                        st.rerun()

                if st.session_state.orders_history:
                    st.markdown("**Последние заказы:**")
                    _render_table(pd.DataFrame(st.session_state.orders_history[:5]))

    with st_tab4:
        with st.container(border=True):
            _render_pairs_schedule_block(current_time)
        with st.container(border=True):
            st.subheader("🏫 Загруженность по 8 корпусам СГТУ и парам (08:00–19:30)")
            _render_campus_buildings_charts(slots_df, bld_df)
            st.markdown("**Сводная оценка по 8 корпусам СГТУ:**")
            _render_table(bld_df.drop(columns=["Кратко"]))
        with st.container(border=True):
            st.subheader("📅 Правила разгрузки на следующую неделю (30 ноя – 4 дек 2026)")
            _render_table(build_next_week_rules_table(caf_df))

    with st_tab_hm:
        all_tx = pd.concat([caf_df.drop(columns=["service_minutes"], errors="ignore"), adj_df], ignore_index=True)
        with st.container(border=True):
            st.subheader("🔥 Тепловые карты загруженности точек кампуса")
            metric = st.radio(
                "Метрика загруженности (нормировано на рабочие дни):",
                ["Чеки/час", "Позиции/час"],
                horizontal=True,
                key="student_hm_metric",
            )
            heatmaps = compute_heatmaps(all_tx, metric)
            locs = list(heatmaps.keys())
            hm_cols = st.columns(len(locs))
            for col, loc in zip(hm_cols, locs):
                with col:
                    st.markdown(f"**{loc}**")
                    fig = px.imshow(
                        heatmaps[loc],
                        text_auto=True,
                        color_continuous_scale=["#FDF6F0", BRAND_PEACH, BRAND_TERRA, BRAND_DARK],
                        aspect="auto",
                        labels=dict(x="Час", y="День", color=metric),
                    )
                    _render_static_chart(fig, 290)

        with st.container(border=True):
            st.subheader("⏱️ Тепловая карта очереди в Столовой (среднее ожидание, мин)")
            hm_svc = compute_service_heatmap(caf_df)
            fig_svc = px.imshow(
                hm_svc,
                text_auto=True,
                color_continuous_scale=["#FDF6F0", BRAND_PEACH, ACCENT_RED],
                aspect="auto",
                labels=dict(x="Час", y="День недели", color="Мин."),
            )
            _render_static_chart(fig_svc, 260)

    with st_tab5:
        with st.container(border=True):
            st.subheader("⚖️ Система мотивации «Кнут и пряник» — как получать и не терять баллы")
            st.info(f"**Ваш текущий рейтинг:** **{stu['campus_score']}/100** (статус: **{tier_info['status_short']}**). Последнее событие: {stu['last_reason']}.")
            _render_table(pd.DataFrame(CARROT_STICK_CRITERIA))
            st.markdown("**Последние начисления и списания в системе:**")
            _render_table(pd.DataFrame(st.session_state.carrot_stick_log[:6]))

    with st_tab6:
        with st.container(border=True):
            st.subheader("🤖 Ассистент по меню, расписанию пар и скидкам")
            q_cols = st.columns(4)
            preset_q = ""
            if q_cols[0].button("Расписание пар?", use_container_width=True):
                preset_q = "Покажи расписание пар"
            if q_cols[1].button("Как работают скидки?", use_container_width=True):
                preset_q = "Как работают скидки и остатки?"
            if q_cols[2].button("Без глютена?", use_container_width=True):
                preset_q = "Что есть без глютена?"
            if q_cols[3].button("Для спортсменов?", use_container_width=True):
                preset_q = "Что для спортсменов?"
            user_q = st.text_input("Ваш вопрос ассистенту:", value=preset_q, placeholder="Спросите про состав, калорийность, скидки, пары или баллы...")
            if user_q:
                st.success(answer_menu_assistant(user_q, menu_items, advice, current_time))


def render_admin_view(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    map_df: pd.DataFrame,
    _current_time: str,
) -> None:
    """Режим «Глубокая аналитика» — 3 чистые вкладки (остальные разделы перенесены к студенту)."""
    st.markdown("### 📊 Глубокая аналитика «Умного фуд-хаба» СГТУ")

    sp = compute_spillover_analysis(caf_df, adj_df)
    slots_df, _bld_df = compute_campus_buildings_load()

    peak_slot_row = slots_df.loc[slots_df["Всего (чел.)"].idxmax()]
    day_slots = slots_df.iloc[:6]
    best_slot_row = day_slots.loc[day_slots["Всего (чел.)"].idxmin()]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Контингент 8 корпусов", "~15 000 чел.", f"Пик: {int(peak_slot_row['Всего (чел.)'])} чел. ({int(round(peak_slot_row['Загрузка (%)']))}%)")
    k2.metric("Пик после 3-й пары", f"{peak_slot_row['Временной слот']}", f"Ожидание ~{peak_slot_row['Ожидание (мин)']} мин")
    k3.metric("Лучшее дневное окно", f"{best_slot_row['Временной слот']}", f"Загрузка {int(round(best_slot_row['Загрузка (%)']))}% (после 16:50 <12%)")
    k4.metric("Лаг перелива в кафе", f"+{sp['best_lag_all']} мин", f"Корреляция r = {sp['best_r_all']:.3f}")

    tab_lag, tab_sub, tab_rules = st.tabs(
        [
            "⏱️ 1. Лаг и перелив",
            "🔄 2. Замещение блюд",
            "📋 3. Рекомендации и симулятор",
        ]
    )

    with tab_lag:
        with st.container(border=True):
            st.subheader("Потоки чеков: Столовая и соседние кафе (шаг 5 мин, пик после 3-й пары)")
            sdf = sp["series_df"]
            fig_lag = go.Figure()
            fig_lag.add_trace(go.Scatter(x=sdf["minute"], y=sdf["Столовая"], name="Столовая", line=dict(color=BRAND_TERRA, width=3.5)))
            colors = [BRAND_SAGE, BRAND_GREY, ACCENT_PURPLE]
            for idx, loc in enumerate(sp["cafe_locs"]):
                fig_lag.add_trace(go.Scatter(x=sdf["minute"], y=sdf[loc], name=loc, line=dict(color=colors[idx % len(colors)], width=2.5)))
            fig_lag.add_vline(x=sp["peak_stol_min"], line_dash="dash", line_color=BRAND_TERRA, annotation_text=f"Пик Столовой: {sp['peak_stol_str']}")
            fig_lag.add_vline(x=sp["peak_cafes_min"], line_dash="dash", line_color=BRAND_GREY, annotation_text=f"Пик кафе: {sp['peak_cafes_str']}", annotation_position="bottom right")
            _apply_time_xaxis(fig_lag)
            fig_lag.update_yaxes(title="Среднее чеков / 5 мин")
            _render_static_chart(fig_lag, 340)

            st.warning(
                f"**Эффект перелива после 3-й пары:** пик столовой приходится на **{sp['peak_stol_str']}**, "
                f"после чего волна ушедших студентов накрывает соседние кафе с суммарным лагом **+{sp['best_lag_all']} мин** "
                f"(корреляция **{sp['best_r_all']:.3f}**)."
            )

        c1, c2 = st.columns([1.2, 1])
        with c1:
            with st.container(border=True):
                st.subheader("Кросс-корреляция (Столовая → Оба кафе)")
                fig_cc = px.area(sp["corr_df"], x="Лаг (мин)", y="Корреляция", color_discrete_sequence=[BRAND_TERRA])
                fig_cc.add_vline(x=sp["best_lag_all"], line_dash="dot", line_color=ACCENT_RED, annotation_text=f"+{sp['best_lag_all']} мин")
                _render_static_chart(fig_cc, 270)
        with c2:
            with st.container(border=True):
                st.subheader("Разбивка лага по каждой точке")
                _render_table(sp["per_cafe_df"])

    with tab_sub:
        with st.container(border=True):
            st.subheader("Таблица соответствия блюд столовой и соседних кафе")
            _render_table(map_df.rename(columns={"cafeteria_dish": "Блюдо в столовой", "cafe_dish": "Аналог в соседних кафе"}))
            sub_df = compute_substitution_analysis(caf_df, adj_df, map_df)
            st.subheader("Переток спроса и переплата студентов в соседних кафе")
            _render_table(sub_df)

            if not sub_df.empty:
                c1, c2 = st.columns(2)
                with c1:
                    top_sub = sub_df.sort_values("Ушло в кафе (аналог)", ascending=True)
                    max_x = max(1.0, float(top_sub["Ушло в кафе (аналог)"].max()))
                    fig_top = go.Figure(
                        go.Bar(
                            y=top_sub["Аналог в кафе"] + " ← " + top_sub["Блюдо столовой"],
                            x=top_sub["Ушло в кафе (аналог)"],
                            orientation="h",
                            marker_color=BRAND_TERRA,
                            text=[
                                f"{int(q)} порц. (r={r:.2f}, лаг {int(lg):+d} мин)"
                                for q, r, lg in zip(
                                    top_sub["Ушло в кафе (аналог)"],
                                    top_sub["Корр. с загрузкой столовой"],
                                    top_sub["Лаг от нагрузки (мин)"],
                                )
                            ],
                            textposition="outside",
                        )
                    )
                    fig_top.update_layout(title="🏆 Топ блюд-заместителей (переток и корреляция)")
                    fig_top.update_xaxes(title="Продано в кафе (порций)", range=[0, max_x * 1.45])
                    _render_static_chart(fig_top, 310)
                with c2:
                    fig_pr = go.Figure()
                    fig_pr.add_trace(go.Bar(name="Столовая (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Цена столовая (₽)"], marker_color=BRAND_PEACH, marker_line_color=BRAND_TERRA, marker_line_width=1))
                    fig_pr.add_trace(go.Bar(name="Аналог в кафе (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Цена кафе (₽)"], marker_color=BRAND_SAGE))
                    fig_pr.update_layout(barmode="group", title="Разница в цене: переплата студентов из-за очереди")
                    _render_static_chart(fig_pr, 310)

    with tab_rules:
        with st.container(border=True):
            st.subheader("🧪 Тест алгоритма балансировки (проверка правил)")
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
                options=["11:15", "12:30", "13:15", "14:00", "14:25", "14:45", "15:05"],
                value="13:15",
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
                f"- **Прогноз эффекта:** {res['effect']}"
            )
            getattr(st, res["severity"])(msg)

        with st.container(border=True):
            st.subheader("📋 Таблица правил разгрузки столовой на 30 ноя – 4 дек 2026")
            rules_df = build_next_week_rules_table(caf_df)
            _render_table(rules_df)
            st.download_button(
                "⬇️ Скачать таблицу правил разгрузки",
                data=rules_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
                file_name="pravila_razgruzki_sgtu.csv",
                mime="text/csv",
                type="primary",
            )

        with st.container(border=True):
            st.subheader("🪪 Симулятор экономического эффекта (новая политика + спасение остатков до 15:00)")
            p1, p2, p3, p4, p5 = st.columns(5)
            adoption = p1.slider("Охват студентов (%)", 20, 100, 75, 5)
            shift_rate = p2.slider("Сдвиг из пика (%)", 10, 60, 35, 5)
            avg_disc = p3.slider("Скидка в непик (%)", 3, 15, 7, 1)
            waste_rescue = p4.slider("Выкуп остатков 14:15–15:00 (%)", 20, 95, 65, 5)
            rescue_disc = p5.slider("Скидка на остатки (%)", 20, 45, 35, 5)

            sim = simulate_student_card_impact(
                caf_df, adj_df, map_df, adoption, shift_rate, avg_disc, waste_rescue, rescue_disc
            )
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Очередь в пик", f"{sim['new_peak_wait']} мин", f"-{sim['wait_reduction_pct']}% (было {sim['base_peak_wait']} мин)")
            r2.metric("Возврат из кафе", f"+{sim['returned_orders_day']} чек/день", f"Выручка: +{sim['added_revenue_month']:,} ₽/мес".replace(",", " "))
            r3.metric("Спасено остатков", f"+{sim['rescue_revenue_month']:,} ₽/мес".replace(",", " "), f"{sim['rescued_portions_day']} порц./день (вместо утиля)")
            r4.metric("Чистый эффект", f"{sim['net_effect_month']:+,} ₽/мес".replace(",", " "), f"Бюджет утр. скидок: {sim['discount_budget_month']:,} ₽".replace(",", " "))


# ==========================================
# 6. ТОЧКА ВХОДА
# ==========================================
def main() -> None:
    ensure_light_theme_config()

    st.set_page_config(
        page_title="СГТУ | Умный фуд-хаб (Корпуса и пары)",
        page_icon="🍽️",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _init_app_state()
    _apply_theme_css()

    with st.sidebar:
        st.markdown("## 🍽️ Умный фуд-хаб СГТУ")
        st.caption("8 корпусов · Столовая до 15:00 · Кафе до 19:30")
        st.divider()

        role = st.radio(
            "Режим работы:",
            ["🎓 Студент (вход по зачётке)", "📊 Глубокая аналитика"],
            index=0,
        )

        demo_times = ["08:30", "11:20", "12:30", "13:15", "14:00", "14:25", "14:45", "15:05", "17:15"]
        current_time = st.select_slider("Демо-время кампуса (до 19:30):", options=demo_times, value="13:15")
        is_friday = st.toggle("Пятница (скидки на остатки до 45%)", value=False)
        st.caption(get_current_pair_status(current_time))

        st.divider()
        with st.expander("📂 Загрузить / заменить таблицы данных", expanded=False):
            f_caf = st.file_uploader("Транзакции столовой", type=["csv"])
            f_adj = st.file_uploader("Транзакции соседних кафе", type=["csv"])
            f_map = st.file_uploader("Соответствие блюд меню", type=["csv"])

        caf_df, adj_df, map_df, src_label = load_all_datasets(
            f_caf.getvalue() if f_caf else None,
            f_adj.getvalue() if f_adj else None,
            f_map.getvalue() if f_map else None,
        )

    with st.sidebar:
        st.success(src_label)

    _render_theme_toggle_corner()

    if role == "🎓 Студент (вход по зачётке)":
        render_student_view(caf_df, adj_df, current_time, is_friday=is_friday)
    else:
        render_admin_view(caf_df, adj_df, map_df, current_time)


if __name__ == "__main__":
    main()
