from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ==========================================
# 0. АВТОНАСТРОЙКА СВЕТЛОЙ ТЕМЫ STREAMLIT
# ==========================================
def ensure_light_theme_config() -> None:
    cfg_dir = Path(".streamlit")
    cfg_file = cfg_dir / "config.toml"
    if not cfg_file.exists():
        try:
            cfg_dir.mkdir(parents=True, exist_ok=True)
            cfg_file.write_text(
                '[theme]\n'
                'base = "light"\n'
                'primaryColor = "#21A038"\n'
                'backgroundColor = "#F4F6F8"\n'
                'secondaryBackgroundColor = "#FFFFFF"\n'
                'textColor = "#1E293B"\n',
                encoding="utf-8",
            )
        except OSError:
            pass


# ==========================================
# 1. КОНСТАНТЫ, БАЗА ЗАЧЁТОК И КАТАЛОГ МЕНЮ
# ==========================================
CAFETERIA_TX_PATH = Path("cafeteria_transactions.csv")
CAFES_TX_PATH = Path("adjacent_cafes_transactions.csv")
MAPPING_PATH = Path("menu_mapping.csv")
PRODUCTION_PATH = Path("cafeteria_production.csv")

DOW_LABELS = {0: "Пн", 1: "Вт", 2: "Ср", 3: "Чт", 4: "Пт"}
HOURS_GRID = [10, 11, 12, 13, 14, 15]
FORECAST_DATES = [
    ("2026-11-30", 0, "Пн, 30 ноя"),
    ("2026-12-01", 1, "Вт, 1 дек"),
    ("2026-12-02", 2, "Ср, 2 дек"),
    ("2026-12-03", 3, "Чт, 3 дек"),
    ("2026-12-04", 4, "Пт, 4 дек"),
]

SBER_GREEN = "#21A038"
SBER_DARK = "#148F2B"
ACCENT_BLUE = "#1F6FEB"
ACCENT_PURPLE = "#7C3AED"
ACCENT_ORANGE = "#F59E0B"
ACCENT_RED = "#E53935"

STATIC_PLOT_CONFIG = {
    "staticPlot": True,
    "displayModeBar": False,
    "scrollZoom": False,
    "doubleClick": False,
    "editable": False,
    "showTips": False,
}

# База студентов (вход по номеру зачётной книжки)
DEFAULT_STUDENTS = [
    {"zachetka": "260101", "fio": "Соколов Артём Сергеевич", "group": "Б-ИФСТ-11", "benefit": "Социальная льгота", "campus_score": 100, "bonuses": 420, "offpeak_visits": 14, "favorites": ["Борщ", "Котлета с пюре"]},
    {"zachetka": "260102", "fio": "Кузнецова Алина Павловна", "group": "Б-ИФСТ-11", "benefit": "Стандарт (бюджет)", "campus_score": 100, "bonuses": 385, "offpeak_visits": 12, "favorites": ["Паста с курицей", "Овощной салат"]},
    {"zachetka": "260103", "fio": "Морозова Дарья Ильинична", "group": "Б-ИФСТ-12", "benefit": "Повышенная стипендия", "campus_score": 98, "bonuses": 310, "offpeak_visits": 10, "favorites": ["Капучино", "Сэндвич с курицей"]},
    {"zachetka": "260104", "fio": "Волков Максим Андреевич", "group": "Б-ИФСТ-12", "benefit": "Стандарт (бюджет)", "campus_score": 95, "bonuses": 255, "offpeak_visits": 8, "favorites": ["Куриная грудка гриль с гречкой", "Борщ"]},
    {"zachetka": "260105", "fio": "Новикова Полина Евгеньевна", "group": "Б-ИФСТ-13", "benefit": "Социальная льгота", "campus_score": 92, "bonuses": 240, "offpeak_visits": 9, "favorites": ["Овощной салат", "Суп дня"]},
    {"zachetka": "260106", "fio": "Лебедев Никита Дмитриевич", "group": "Б-ИФСТ-13", "benefit": "Стандарт", "campus_score": 90, "bonuses": 190, "offpeak_visits": 6, "favorites": ["Ролл с курицей"]},
    {"zachetka": "260107", "fio": "Смирнова Екатерина Олеговна", "group": "Б-ИФСТ-14", "benefit": "Активист профкома", "campus_score": 88, "bonuses": 275, "offpeak_visits": 9, "favorites": ["Паста с курицей", "Булочка с корицей"]},
    {"zachetka": "260108", "fio": "Попов Илья Алексеевич", "group": "Б-ИФСТ-14", "benefit": "Стандарт", "campus_score": 78, "bonuses": 135, "offpeak_visits": 4, "favorites": ["Котлета с пюре"]},
    {"zachetka": "260109", "fio": "Фёдоров Егор Владимирович", "group": "Б-ИФСТ-11", "benefit": "Стандарт", "campus_score": 72, "bonuses": 95, "offpeak_visits": 3, "favorites": ["Острая шаурма с курицей"]},
    {"zachetka": "260110", "fio": "Орлова Мария Николаевна", "group": "Б-ИФСТ-12", "benefit": "Социальная льгота", "campus_score": 82, "bonuses": 215, "offpeak_visits": 7, "favorites": ["Борщ", "Салат с овощами"]},
]

# Полный каталог меню с составом, БЖУ, аллергенами, тегами, временем готовки и опциями конструктора
MENU_CATALOG = [
    {
        "name": "Котлета с пюре",
        "location": "Столовая",
        "category": "Горячее",
        "base_price": 179,
        "stock": 14,
        "prep_min": 3,
        "kcal": 465, "protein": 24, "fat": 22, "carbs": 42,
        "ingredients": ["Куриный фарш", "Картофель", "Сливочное масло", "Молоко", "Пшеничные сухари", "Лук репчатый", "Яйцо"],
        "allergens": ["Глютен", "Молочное", "Яйца"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 182.4, "rating_cnt": 38,
        "removable": ["Лук репчатый", "Сливочное масло", "Подлива"],
        "addons": {"Двойная котлета": (75, 190, 18, 11, 5), "Зелень свежая": (10, 5, 0, 0, 1), "Соус томатный": (15, 25, 0, 0, 6)},
    },
    {
        "name": "Борщ",
        "location": "Столовая",
        "category": "Супы",
        "base_price": 125,
        "stock": 18,
        "prep_min": 2,
        "kcal": 195, "protein": 11, "fat": 8, "carbs": 19,
        "ingredients": ["Говяжий бульон", "Свёкла", "Капуста", "Картофель", "Морковь", "Томатная паста", "Сметана", "Зелень"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": True, "sport": False,
        "rating_sum": 216.0, "rating_cnt": 45,
        "removable": ["Сметана", "Зелень", "Чеснок"],
        "addons": {"Пампушка с чесноком": (25, 120, 3, 2, 22), "Доп. порция сметаны": (20, 60, 1, 6, 1), "Хлеб ржаной": (12, 65, 2, 0, 13)},
    },
    {
        "name": "Паста с курицей",
        "location": "Столовая",
        "category": "Горячее",
        "base_price": 195,
        "stock": 11,
        "prep_min": 4,
        "kcal": 510, "protein": 29, "fat": 16, "carbs": 61,
        "ingredients": ["Макароны из твёрдых сортов пшеницы", "Куриное филе", "Сливки 10%", "Сыр твёрдый", "Чеснок", "Итальянские травы"],
        "allergens": ["Глютен", "Молочное"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 173.9, "rating_cnt": 37,
        "removable": ["Сыр твёрдый", "Чеснок", "Сливочный соус"],
        "addons": {"Доп. куриное филе": (60, 110, 22, 2, 0), "Перец халапеньо": (15, 5, 0, 0, 1), "Сыр пармезан": (30, 80, 7, 5, 0)},
    },
    {
        "name": "Овощной салат",
        "location": "Столовая",
        "category": "Салаты",
        "base_price": 99,
        "stock": 9,
        "prep_min": 1,
        "kcal": 115, "protein": 3, "fat": 7, "carbs": 10,
        "ingredients": ["Огурцы свежие", "Томаты", "Перец болгарский", "Лист салата", "Оливковое масло", "Кунжут"],
        "allergens": ["Кунжут"],
        "halal": True, "spicy": False, "diabetic": True, "sport": True,
        "rating_sum": 133.4, "rating_cnt": 29,
        "removable": ["Кунжут", "Перец болгарский", "Оливковое масло"],
        "addons": {"Отварная куриная грудка": (55, 110, 23, 2, 0), "Сыр фета": (35, 90, 5, 7, 1), "Тыквенные семечки": (20, 70, 4, 6, 1)},
    },
    {
        "name": "Куриная грудка гриль с гречкой",
        "location": "Столовая",
        "category": "Горячее",
        "base_price": 210,
        "stock": 7,
        "prep_min": 6,
        "kcal": 380, "protein": 39, "fat": 7, "carbs": 38,
        "ingredients": ["Филе куриной грудки", "Гречневая крупа", "Оливковое масло", "Брокколи на пару", "Специи без соли"],
        "allergens": [],
        "halal": True, "spicy": False, "diabetic": True, "sport": True,
        "rating_sum": 147.0, "rating_cnt": 30,
        "removable": ["Брокколи на пару", "Специи"],
        "addons": {"Яйцо пашот": (30, 75, 6, 5, 1), "Доп. порция гречки": (35, 110, 4, 1, 21), "Овощи гриль": (45, 55, 2, 2, 7)},
    },
    {
        "name": "Сэндвич с курицей",
        "location": "Кафе у входа",
        "category": "Закуски",
        "base_price": 207,
        "stock": 12,
        "prep_min": 3,
        "kcal": 420, "protein": 22, "fat": 17, "carbs": 44,
        "ingredients": ["Тостовый хлеб пшеничный", "Куриное филе", "Сыр чеддер", "Томаты", "Лист салата", "Горчичный соус"],
        "allergens": ["Глютен", "Молочное", "Горчица"],
        "halal": True, "spicy": False, "diabetic": False, "sport": False,
        "rating_sum": 135.0, "rating_cnt": 30,
        "removable": ["Горчичный соус", "Томаты", "Сыр чеддер"],
        "addons": {"Халапеньо (острое)": (15, 5, 0, 0, 1), "Доп. сыр": (25, 70, 5, 5, 0)},
    },
    {
        "name": "Ролл с курицей",
        "location": "Кафе у входа",
        "category": "Закуски",
        "base_price": 224,
        "stock": 8,
        "prep_min": 4,
        "kcal": 445, "protein": 24, "fat": 18, "carbs": 46,
        "ingredients": ["Тортилья пшеничная", "Курица гриль", "Огурец", "Пекинская капуста", "Соус цезарь", "Сыр"],
        "allergens": ["Глютен", "Молочное", "Яйца"],
        "halal": True, "spicy": False, "diabetic": False, "sport": True,
        "rating_sum": 128.8, "rating_cnt": 28,
        "removable": ["Соус цезарь", "Сыр", "Огурец"],
        "addons": {"Острый соус чили": (15, 20, 0, 0, 5), "Доп. курица": (55, 110, 22, 2, 0)},
    },
    {
        "name": "Острая шаурма с курицей",
        "location": "Кафе у входа",
        "category": "Закуски",
        "base_price": 215,
        "stock": 5,
        "prep_min": 7,
        "kcal": 495, "protein": 27, "fat": 19, "carbs": 52,
        "ingredients": ["Лаваш пшеничный", "Курица на вертеле", "Капуста", "Томаты", "Перец чили", "Соус шрирача", "Чесночный соус"],
        "allergens": ["Глютен", "Яйца"],
        "halal": True, "spicy": True, "diabetic": False, "sport": True,
        "rating_sum": 112.8, "rating_cnt": 24,
        "removable": ["Перец чили", "Чесночный соус", "Томаты"],
        "addons": {"Сыр моцарелла": (30, 80, 6, 6, 1), "Двойной чили": (15, 5, 0, 0, 1)},
    },
    {
        "name": "Суп дня",
        "location": "Кофейня в корпусе Б",
        "category": "Супы",
        "base_price": 160,
        "stock": 6,
        "prep_min": 3,
        "kcal": 210, "protein": 8, "fat": 10, "carbs": 21,
        "ingredients": ["Тыква", "Сливки", "Морковь", "Овощной бульон", "Сухарики пшеничные", "Имбирь острый"],
        "allergens": ["Глютен", "Молочное"],
        "halal": True, "spicy": True, "diabetic": True, "sport": False,
        "rating_sum": 94.5, "rating_cnt": 21,
        "removable": ["Сухарики пшеничные", "Имбирь острый", "Сливки"],
        "addons": {"Тыквенные семечки": (20, 70, 4, 6, 1), "Гренки ржаные": (15, 60, 2, 1, 11)},
    },
    {
        "name": "Салат с овощами",
        "location": "Кафе у входа",
        "category": "Салаты",
        "base_price": 164,
        "stock": 4,
        "prep_min": 2,
        "kcal": 140, "protein": 4, "fat": 9, "carbs": 11,
        "ingredients": ["Микс салатов", "Томаты черри", "Огурец", "Грецкий орех", "Оливковое масло", "Лимонный сок"],
        "allergens": ["Орехи"],
        "halal": True, "spicy": False, "diabetic": True, "sport": True,
        "rating_sum": 84.6, "rating_cnt": 18,
        "removable": ["Грецкий орех", "Лимонный сок"],
        "addons": {"Куриное филе": (55, 110, 22, 2, 0), "Авокадо": (50, 80, 1, 7, 4)},
    },
    {
        "name": "Капучино",
        "location": "Кофейня в корпусе Б",
        "category": "Напитки",
        "base_price": 154,
        "stock": 25,
        "prep_min": 3,
        "kcal": 125, "protein": 6, "fat": 6, "carbs": 11,
        "ingredients": ["Эспрессо 100% арабика", "Молоко 3.2%"],
        "allergens": ["Молочное"],
        "halal": True, "spicy": False, "diabetic": True, "sport": False,
        "rating_sum": 196.0, "rating_cnt": 40,
        "removable": ["Сахар (подаётся без сахара)"],
        "addons": {"Безлактозное / овсяное молоко": (35, 10, 0, 0, 2), "Сироп без сахара": (25, 0, 0, 0, 0), "Двойной эспрессо": (40, 5, 0, 0, 1)},
    },
    {
        "name": "Булочка с корицей",
        "location": "Кофейня в корпусе Б",
        "category": "Выпечка",
        "base_price": 105,
        "stock": 9,
        "prep_min": 1,
        "kcal": 340, "protein": 7, "fat": 13, "carbs": 49,
        "ingredients": ["Пшеничная мука", "Сливочное масло", "Яйцо", "Сахар тростниковый", "Корица", "Сливочная глазурь"],
        "allergens": ["Глютен", "Молочное", "Яйца"],
        "halal": True, "spicy": False, "diabetic": False, "sport": False,
        "rating_sum": 119.6, "rating_cnt": 26,
        "removable": ["Сливочная глазурь"],
        "addons": {"Подогреть": (0, 0, 0, 0, 0)},
    },
    # Позиции с остатком 0 — демонстрация «Нет в наличии» справа и размещения в самом низу списка
    {
        "name": "Плов с говядиной (халяль)",
        "location": "Столовая",
        "category": "Горячее",
        "base_price": 189,
        "stock": 0,
        "prep_min": 4,
        "kcal": 485, "protein": 23, "fat": 19, "carbs": 55,
        "ingredients": ["Говядина халяль", "Рис длиннозёрный", "Морковь", "Лук", "Зира", "Барбарис", "Чеснок"],
        "allergens": [],
        "halal": True, "spicy": True, "diabetic": False, "sport": True,
        "rating_sum": 161.5, "rating_cnt": 33,
        "removable": ["Чеснок", "Барбарис"],
        "addons": {"Салат ачичук": (40, 45, 1, 1, 8)},
    },
    {
        "name": "Сырники со сметаной",
        "location": "Столовая",
        "category": "Выпечка",
        "base_price": 135,
        "stock": 0,
        "prep_min": 5,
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


def get_student_tier(bonuses: int, benefit: str, campus_score: int) -> dict:
    """Расчёт уровня Карты студента, скидок и льгот."""
    social_bonus = 5 if "Социальная" in benefit else 0
    if bonuses >= 350 or campus_score >= 95:
        tier = "Лидер кампуса"
        base_offpeak_disc = 15
        points_per_visit = 35
        early_writeoff_access = True
    elif bonuses >= 200 or campus_score >= 85:
        tier = "Активный"
        base_offpeak_disc = 10
        points_per_visit = 25
        early_writeoff_access = True
    else:
        tier = "Базовый"
        base_offpeak_disc = 5
        points_per_visit = 15
        early_writeoff_access = False

    return {
        "tier": tier,
        "offpeak_discount_pct": base_offpeak_disc + social_bonus,
        "social_discount_pct": 15 if "Социальная" in benefit else 0,
        "points_per_offpeak": points_per_visit,
        "early_writeoff_access": early_writeoff_access,
    }


# ==========================================
# 2. РЕЗЕРВНЫЙ ГЕНЕРАТОР (ЕСЛИ 4 ТАБЛИЦЫ НЕ НАЙДЕНЫ)
# ==========================================
def _generate_fallback_datasets(seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    start_date = datetime(2026, 11, 9)
    workdays = [start_date + timedelta(days=w * 7 + d) for w in range(3) for d in range(5)]

    caf_menu = {
        "Котлета с пюре": (179, 93),
        "Борщ": (125, 57),
        "Паста с курицей": (195, 98),
        "Овощной салат": (99, 49),
    }
    cafe_menu = {
        "Сэндвич с курицей": 207,
        "Суп дня": 160,
        "Ролл с курицей": 224,
        "Салат с овощами": 164,
        "Капучино": 154,
        "Булочка с корицей": 105,
    }
    mapping_df = pd.DataFrame(
        [
            ("Котлета с пюре", "Сэндвич с курицей"),
            ("Борщ", "Суп дня"),
            ("Паста с курицей", "Ролл с курицей"),
            ("Овощной салат", "Салат с овощами"),
        ],
        columns=["cafeteria_dish", "cafe_dish"],
    )

    dow_mult = {0: 0.92, 1: 1.03, 2: 1.06, 3: 1.12, 4: 0.70}
    caf_rows, adj_rows, prod_rows = [], [], []
    st_id, cf_id = 1, 1

    for day in workdays:
        mult = dow_mult[day.weekday()]
        n_st = int(round(72 * mult))
        peak_m = rng.normal(12 * 60 + 45, 22, int(n_st * 0.80))
        bg_m = rng.uniform(10 * 60 + 30, 14 * 60 + 50, n_st - len(peak_m))
        mins = np.clip(np.concatenate([peak_m, bg_m]), 10 * 60 + 30, 14 * 60 + 58)

        sold_today = {d: 0 for d in caf_menu}
        for m in mins:
            rid = f"ST{st_id:04d}"
            st_id += 1
            ts = day.replace(hour=int(m // 60), minute=int(m % 60), second=0)
            in_peak = 12 * 60 + 15 <= m <= 13 * 60 + 20
            svc = float(np.clip(rng.normal(6.3 if in_peak else 2.3, 1.1), 1.0, 9.7))
            dish = str(rng.choice(list(caf_menu.keys()), p=[0.29, 0.28, 0.27, 0.16]))
            qty = int(rng.choice([1, 2], p=[0.96, 0.04]))
            sold_today[dish] += qty
            caf_rows.append((rid, ts.strftime("%Y-%m-%d %H:%M:%S"), dish, qty, caf_menu[dish][0], round(svc, 1)))

        base_prep = {"Котлета с пюре": 35, "Борщ": 30, "Паста с курицей": 28, "Овощной салат": 19}
        for d, (_price, cost) in caf_menu.items():
            prep = max(sold_today[d], int(base_prep[d] + rng.integers(-2, 3)))
            prod_rows.append((day.strftime("%Y-%m-%d"), "15:00", d, prep, prep - sold_today[d], cost))

        for loc, lag_shift, base_n in [("Кафе у входа", 15, 36), ("Кофейня в корпусе Б", 20, 31)]:
            n_cf = int(round(base_n * mult))
            pm = rng.normal(12 * 60 + 45 + lag_shift, 24, int(n_cf * 0.78))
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
        pd.DataFrame(prod_rows, columns=["date", "writeoff_time", "dish", "prepared_portions", "written_off_portions", "unit_cost_rub"]),
    )


# ==========================================
# 3. ЗАГРУЗКА И ПОДГОТОВКА ВСЕХ 4 ТАБЛИЦ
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
    up_prod: Optional[bytes] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, str]:
    has_local = all(p.exists() for p in [CAFETERIA_TX_PATH, CAFES_TX_PATH, MAPPING_PATH, PRODUCTION_PATH])

    if up_caf or up_adj or up_map or up_prod:
        fb_caf, fb_adj, fb_map, fb_prod = _generate_fallback_datasets()
        caf_raw = pd.read_csv(BytesIO(up_caf)) if up_caf else (pd.read_csv(CAFETERIA_TX_PATH) if CAFETERIA_TX_PATH.exists() else fb_caf)
        adj_raw = pd.read_csv(BytesIO(up_adj)) if up_adj else (pd.read_csv(CAFES_TX_PATH) if CAFES_TX_PATH.exists() else fb_adj)
        map_raw = pd.read_csv(BytesIO(up_map)) if up_map else (pd.read_csv(MAPPING_PATH) if MAPPING_PATH.exists() else fb_map)
        prod_raw = pd.read_csv(BytesIO(up_prod)) if up_prod else (pd.read_csv(PRODUCTION_PATH) if PRODUCTION_PATH.exists() else fb_prod)
        source_label = "Загруженные таблицы пользователя"
    elif has_local:
        caf_raw = pd.read_csv(CAFETERIA_TX_PATH)
        adj_raw = pd.read_csv(CAFES_TX_PATH)
        map_raw = pd.read_csv(MAPPING_PATH)
        prod_raw = pd.read_csv(PRODUCTION_PATH)
        source_label = "Официальные данные кейса загружены"
    else:
        caf_raw, adj_raw, map_raw, prod_raw = _generate_fallback_datasets()
        source_label = "Встроенная симуляция (добавьте 4 таблицы данных в папку проекта)"

    caf_df = _prep_tx(caf_raw, default_location="Столовая")
    adj_df = _prep_tx(adj_raw)

    map_df = map_raw.copy()
    map_df["cafeteria_dish"] = map_df["cafeteria_dish"].astype(str).str.strip()
    map_df["cafe_dish"] = map_df["cafe_dish"].astype(str).str.strip()

    prod_df = prod_raw.copy()
    prod_df["date"] = pd.to_datetime(prod_df["date"]).dt.date
    prod_df["dow"] = pd.to_datetime(prod_df["date"]).dt.dayofweek
    prod_df["dish"] = prod_df["dish"].astype(str).str.strip()
    prod_df["prepared_portions"] = pd.to_numeric(prod_df["prepared_portions"], errors="coerce").fillna(0).astype(int)
    prod_df["written_off_portions"] = pd.to_numeric(prod_df["written_off_portions"], errors="coerce").fillna(0).astype(int)
    prod_df["unit_cost_rub"] = pd.to_numeric(prod_df["unit_cost_rub"], errors="coerce").fillna(0.0)
    prod_df["sold_portions"] = (prod_df["prepared_portions"] - prod_df["written_off_portions"]).clip(lower=0)
    prod_df["loss_rub"] = prod_df["written_off_portions"] * prod_df["unit_cost_rub"]

    return caf_df, adj_df, map_df, prod_df, source_label


def min_to_str(minutes: int) -> str:
    return f"{int(minutes // 60):02d}:{int(minutes % 60):02d}"


def str_to_min(time_str: str) -> int:
    h, m = map(int, time_str.split(":"))
    return h * 60 + m


# ==========================================
# 4. АНАЛИТИЧЕСКОЕ ЯДРО, ПРАВИЛА РАЗГРУЗКИ И МЕНЮ
# ==========================================
def compute_heatmaps(all_tx: pd.DataFrame, metric: str) -> Dict[str, pd.DataFrame]:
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
            elif metric == "Позиции/час":
                agg = sub.groupby(["dow", "hour"])["quantity"].sum()
            else:
                agg = sub.groupby(["dow", "hour"])["revenue"].sum()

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
    prod_df: pd.DataFrame,
    bin_minutes: int = 5,
) -> pd.DataFrame:
    start_m, end_m = 10 * 60 + 30, 15 * 60 + 45
    grid = np.arange(start_m, end_m + 1, bin_minutes)

    c_sub = caf_df[(caf_df["minute_of_day"] >= start_m) & (caf_df["minute_of_day"] <= end_m)].copy()
    c_sub["bin"] = ((c_sub["minute_of_day"] - start_m) // bin_minutes) * bin_minutes + start_m

    a_sub = adj_df[(adj_df["minute_of_day"] >= start_m) & (adj_df["minute_of_day"] <= end_m)].copy()
    a_sub["bin"] = ((a_sub["minute_of_day"] - start_m) // bin_minutes) * bin_minutes + start_m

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

        qty_caf = int(caf_df[caf_df["dish"] == cd]["quantity"].sum())
        qty_adj = int(adj_df[adj_df["dish"] == ad]["quantity"].sum())
        raw_p_caf = caf_df[caf_df["dish"] == cd]["unit_price_rub"].mean()
        raw_p_adj = adj_df[adj_df["dish"] == ad]["unit_price_rub"].mean()
        price_caf = 0.0 if pd.isna(raw_p_caf) else float(raw_p_caf)
        price_adj = 0.0 if pd.isna(raw_p_adj) else float(raw_p_adj)
        wo_qty = int(prod_df[prod_df["dish"] == cd]["written_off_portions"].sum())
        wo_loss = int(prod_df[prod_df["dish"] == cd]["loss_rub"].sum())

        peak_mask = (grid >= 12 * 60 + 45) & (grid <= 13 * 60 + 40)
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
                "Списано в столовой": wo_qty,
                "Убыток списаний (₽)": wo_loss,
                "Лаг (мин)": blag,
                "Корреляция": round(bcorr, 3),
                "Доля кафе в пик (%)": round(cafe_share_peak, 1),
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=[
                "Блюдо столовой", "Аналог в кафе", "Цена столовая (₽)", "Цена кафе (₽)",
                "Переплата студента (₽)", "Продано в столовой", "Ушло в кафе (аналог)",
                "Списано в столовой", "Убыток списаний (₽)", "Лаг (мин)", "Корреляция",
                "Доля кафе в пик (%)",
            ]
        )

    return pd.DataFrame(rows).sort_values("Убыток списаний (₽)", ascending=False)


def compute_production_and_forecast(
    prod_df: pd.DataFrame,
    caf_df: pd.DataFrame,
    safety_buffer_pct: int = 5,
    discount_after_14: int = 25,
    card_shift_pct: int = 20,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    dish_prices = caf_df.groupby("dish")["unit_price_rub"].mean().to_dict()

    dish_agg = (
        prod_df.groupby("dish")
        .agg(
            Приготовлено=("prepared_portions", "sum"),
            Продано=("sold_portions", "sum"),
            Списано=("written_off_portions", "sum"),
            Себестоимость=("unit_cost_rub", "mean"),
            Убыток=("loss_rub", "sum"),
        )
        .reset_index()
        .rename(columns={"dish": "Блюдо"})
    )
    dish_agg["Цена"] = dish_agg["Блюдо"].map(dish_prices).fillna(150.0)
    dish_agg["Доля списаний (%)"] = (
        dish_agg["Списано"] / dish_agg["Приготовлено"].replace(0, np.nan) * 100
    ).fillna(0.0).round(1)
    dish_agg = dish_agg.sort_values("Доля списаний (%)", ascending=False)

    dow_agg = (
        prod_df.groupby("dow")
        .agg(
            Приготовлено_в_день=("prepared_portions", "mean"),
            Продано_в_день=("sold_portions", "mean"),
            Списано_в_день=("written_off_portions", "mean"),
            Убыток_в_день=("loss_rub", "mean"),
        )
        .reindex(list(DOW_LABELS.keys()))
        .fillna(0.0)
        .reset_index()
    )
    dow_agg["День"] = dow_agg["dow"].map(DOW_LABELS)
    dow_agg["Доля списаний (%)"] = (
        dow_agg["Списано_в_день"] / dow_agg["Приготовлено_в_день"].replace(0, np.nan) * 100
    ).fillna(0.0).round(1)

    fc_rows = []
    for date_str, dow, label in FORECAST_DATES:
        for dish in sorted(prod_df["dish"].unique()):
            sub = prod_df[(prod_df["dow"] == dow) & (prod_df["dish"] == dish)].sort_values("date")
            if sub.empty:
                continue
            weights = np.linspace(0.7, 1.3, len(sub))
            weights /= weights.sum()
            base_sold = float(np.dot(sub["sold_portions"].to_numpy(), weights))
            hist_prep = float(sub["prepared_portions"].mean())
            unit_cost = float(sub["unit_cost_rub"].mean())

            opt_prep = int(np.ceil(base_sold * (1 + safety_buffer_pct / 100.0)))
            saved_portions = max(0, round(hist_prep) - opt_prep)
            fc_rows.append(
                {
                    "Дата": date_str,
                    "День": label,
                    "Блюдо": dish,
                    "Исторический план": int(round(hist_prep)),
                    "Прогноз спроса": round(base_sold, 1),
                    "Рекомендуемая варка": opt_prep,
                    "Снижение избытка (порц.)": saved_portions,
                    "Экономия себест. (₽)": int(round(saved_portions * unit_cost)),
                }
            )

    forecast_df = pd.DataFrame(fc_rows)

    total_loss_15d = int(prod_df["loss_rub"].sum())
    avg_daily_loss = total_loss_15d / max(1, prod_df["date"].nunique())
    weekly_plan_saving = int(forecast_df["Экономия себест. (₽)"].sum()) if not forecast_df.empty else 0

    residual_wo_week = max(0.0, avg_daily_loss * 5 - weekly_plan_saving)
    discount_recovery_rate = min(0.80, 0.25 + discount_after_14 * 0.012 + card_shift_pct * 0.008)
    weekly_discount_saving = int(round(residual_wo_week * discount_recovery_rate))

    total_prep = max(1, int(prod_df["prepared_portions"].sum()))
    fri_series = dow_agg.loc[dow_agg["dow"] == 4, "Доля списаний (%)"]
    friday_wo = float(fri_series.iloc[0]) if not fri_series.empty else 0.0

    summary = {
        "total_loss_15d": total_loss_15d,
        "avg_daily_loss": int(round(avg_daily_loss)),
        "total_writeoff_pct": round(prod_df["written_off_portions"].sum() / total_prep * 100, 1),
        "friday_writeoff_pct": friday_wo,
        "weekly_plan_saving": weekly_plan_saving,
        "weekly_discount_saving": weekly_discount_saving,
        "monthly_total_saving": int(round((weekly_plan_saving + weekly_discount_saving) * 4.4)),
    }
    return dish_agg, dow_agg, forecast_df, summary


def build_next_week_rules_table(caf_df: pd.DataFrame, prod_df: pd.DataFrame) -> pd.DataFrame:
    """Система рекомендаций на основе правил: таблица правил разгрузки на 30 ноя – 4 дек 2026."""
    hm_svc = compute_service_heatmap(caf_df)
    dow_wo = prod_df.groupby("dow")["written_off_portions"].mean().to_dict()
    dow_prep = prod_df.groupby("dow")["prepared_portions"].mean().to_dict()

    rows = []
    for date_str, dow, label in FORECAST_DATES:
        day_name = DOW_LABELS[dow]
        peak_12 = float(hm_svc.loc[day_name, "12:00"]) if day_name in hm_svc.index else 6.0
        peak_13 = float(hm_svc.loc[day_name, "13:00"]) if day_name in hm_svc.index else 5.5
        wo_pct = round(dow_wo.get(dow, 0) / max(1.0, dow_prep.get(dow, 1)) * 100, 1)

        # Утреннее правило (непик)
        rows.append(
            {
                "Дата и день": label,
                "Временное окно": "10:30–12:15",
                "Условие (ЕСЛИ)": "Очередь < 3 мин, свободные кассы",
                "Правило рекомендации (ТО)": "Уведомление студентам: «Ранний обед без очереди — скидка 10–20% и +35 Б по зачётке»",
                "Канал / действие": "Карта студента + баннер на сайте",
                "Ожидаемый эффект": "Перенос 12–15% пиковых гостей на раннее окно",
            }
        )

        # Пиковое правило (разгрузка очереди)
        if dow in (1, 2, 3):  # Вт–Чт — максимальная нагрузка
            rule_peak = (
                "Усиленный режим: открыть доп. раздачу, включить предзаказ через Конструктор на 13:50+, "
                "при очереди > 6 мин рекомендовать быстрые блюда (Борщ, Салат) или Кафе у входа"
            )
            eff_peak = f"Снижение очереди с {max(peak_12, peak_13):.1f} до ~3.8 мин (-35%)"
        elif dow == 0:
            rule_peak = "Запустить предзаказ в Конструкторе на 13:45+, рекомендовать сдвиг обеда за +25 Б"
            eff_peak = f"Сглаживание пика ({max(peak_12, peak_13):.1f} → 4.1 мин)"
        else:  # Пятница
            rule_peak = "Очередь умеренная: акцент на комбо «Суп + Горячее» по цене столовой, чтобы удержать поток от ухода в кафе"
            eff_peak = "Удержание 10–15 чеков из кафе"

        rows.append(
            {
                "Дата и день": label,
                "Временное окно": "12:15–13:45 (Пик)",
                "Условие (ЕСЛИ)": f"Прогноз очереди {max(peak_12, peak_13):.1f} мин (критично > 5 мин)",
                "Правило рекомендации (ТО)": rule_peak,
                "Канал / действие": "Правила очереди + Конструктор заказа",
                "Ожидаемый эффект": eff_peak,
            }
        )

        # Вечернее правило (спасение остатков + пятничная аномалия)
        if dow == 4:
            rule_eve = f"Пятничное правило (списания {wo_pct}%): сократить варку на 35% с утра и включить скидку 30% с 13:45 на все горячие блюда"
            eff_eve = "Сокращение списаний пятницы с 47.7% до < 12%"
        else:
            rule_eve = f"Автоматическая скидка 25% после 14:00 на «Товар дня» и позиции с остатком > 5 порц. (ср. списание {wo_pct}%)"
            eff_eve = "Распродажа 65–75% остатков до закрытия"

        rows.append(
            {
                "Дата и день": label,
                "Временное окно": "13:50–15:00 (Непик)",
                "Условие (ЕСЛИ)": f"Спад потока и риск списаний ({wo_pct}%)",
                "Правило рекомендации (ТО)": rule_eve,
                "Канал / действие": "Скидки на остатки + уведомление «Лидерам»",
                "Ожидаемый эффект": eff_eve,
            }
        )

    return pd.DataFrame(rows)


def compute_menu_popularity(caf_df: pd.DataFrame, adj_df: pd.DataFrame) -> Tuple[Dict[str, int], Dict[str, int], str]:
    """Считает реальную популярность блюд за последнюю неделю и за весь месяц + выбирает Товар дня."""
    all_tx = pd.concat([caf_df[["date", "dish", "quantity"]], adj_df[["date", "dish", "quantity"]]], ignore_index=True)
    if all_tx.empty:
        return {}, {}, "Котлета с пюре"

    max_dt = all_tx["date"].max()
    week_start = max_dt - timedelta(days=6)
    month_pop = all_tx.groupby("dish")["quantity"].sum().to_dict()
    week_pop = all_tx[all_tx["date"] >= week_start].groupby("dish")["quantity"].sum().to_dict()

    # Товар дня — самое популярное блюдо столовой за последнюю неделю (или с макс. маржой/остатком)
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
    """Экономическая модель внедрения Карты студента СГТУ."""
    n_days = max(1, caf_df["date"].nunique())

    peak_caf = caf_df[(caf_df["minute_of_day"] >= 12 * 60 + 15) & (caf_df["minute_of_day"] <= 13 * 60 + 20)]
    raw_wait = peak_caf["service_minutes"].mean() if not peak_caf.empty else 6.0
    base_peak_wait = 6.0 if pd.isna(raw_wait) or raw_wait <= 0 else float(raw_wait)

    effective_shift = (card_adoption_pct / 100.0) * (offpeak_shift_pct / 100.0)
    new_peak_wait = max(2.1, base_peak_wait * (1.0 - effective_shift * 1.45))

    mapped_cafe_dishes = set(map_df["cafe_dish"].unique())
    spillover_adj = adj_df[adj_df["dish"].isin(mapped_cafe_dishes)]
    raw_check = caf_df.groupby("receipt_id")["revenue"].sum().mean() if not caf_df.empty else 160.0
    avg_caf_check = 160.0 if pd.isna(raw_check) else float(raw_check)
    avg_caf_margin_rate = 0.51

    daily_spillover_orders = spillover_adj["receipt_id"].nunique() / n_days
    return_rate = min(0.65, effective_shift * 1.8)
    returned_orders_day = daily_spillover_orders * return_rate
    added_revenue_day = returned_orders_day * avg_caf_check
    added_gross_profit_day = added_revenue_day * avg_caf_margin_rate

    daily_caf_revenue = caf_df["revenue"].sum() / n_days
    discounted_revenue_day = daily_caf_revenue * (effective_shift + 0.12 * (card_adoption_pct / 100.0))
    discount_cost_day = discounted_revenue_day * (avg_card_discount_pct / 100.0)

    return {
        "base_peak_wait": round(base_peak_wait, 2),
        "new_peak_wait": round(new_peak_wait, 2),
        "wait_reduction_pct": int(round((1 - new_peak_wait / base_peak_wait) * 100)),
        "returned_orders_day": round(returned_orders_day, 1),
        "added_revenue_month": int(round(added_revenue_day * 22)),
        "discount_budget_month": int(round(discount_cost_day * 22)),
        "net_effect_month": int(round((added_gross_profit_day - discount_cost_day) * 22)),
        "effective_shift_pct": round(effective_shift * 100, 1),
    }


def get_student_live_advice(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    current_time_str: str,
    tier_info: dict,
) -> dict:
    cur_m = str_to_min(current_time_str)
    win_caf = caf_df[(caf_df["minute_of_day"] >= cur_m - 12) & (caf_df["minute_of_day"] <= cur_m + 12)]

    if not win_caf.empty and not pd.isna(win_caf["service_minutes"].mean()):
        wait_stol = round(float(win_caf["service_minutes"].mean()), 1)
    else:
        wait_stol = 2.2

    is_offpeak = (cur_m < 12 * 60 + 15) or (cur_m >= 13 * 60 + 50)
    is_happy_hour = cur_m >= 14 * 60

    if is_happy_hour and tier_info["early_writeoff_access"]:
        discount_now = max(25, tier_info["offpeak_discount_pct"] + 10)
    elif is_offpeak:
        discount_now = tier_info["offpeak_discount_pct"]
    else:
        discount_now = tier_info["social_discount_pct"]

    points_now = tier_info["points_per_offpeak"] if is_offpeak else 5

    win_adj = adj_df[(adj_df["minute_of_day"] >= cur_m - 12) & (adj_df["minute_of_day"] <= cur_m + 12)]
    n_days = max(1, adj_df["date"].nunique())
    cafe_waits = {}
    for loc in sorted(adj_df["location"].unique()):
        cnt = win_adj[win_adj["location"] == loc]["receipt_id"].nunique() / n_days
        cafe_waits[loc] = round(max(1.5, cnt * 0.65), 1)

    return {
        "wait_stol": wait_stol,
        "cafe_waits": cafe_waits,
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
    """Локальный ассистент меню: отвечает по БЖУ, аллергенам, ценам, халяль, очереди и наличию."""
    q = question.lower().strip()
    if not q:
        return "Задайте вопрос о блюдах, составе, аллергенах, БЖУ, ценах или очереди."

    in_stock = [m for m in menu_items if m["stock"] > 0]

    if any(w in q for w in ["очеред", "когда", "пик", "быстр", "ждать"]):
        cafes_txt = ", ".join(f"{k} (~{v} мин)" for k, v in advice["cafe_waits"].items())
        return (
            f"Сейчас ({current_time}) в Столовой ожидание ~**{advice['wait_stol']} мин**, "
            f"в соседних точках: {cafes_txt}. Лучшие окна без очереди и со скидкой по зачётке: "
            f"**10:30–12:15** и **13:50–15:00** (после 14:00 скидка на остатки до 25–30%)."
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
        notes.append("подходит для диабетиков")
    if "спорт" in q or "белк" in q or "протеин" in q:
        filtered = [m for m in filtered if m["sport"]]
        filtered.sort(key=lambda x: -x["protein"])
        notes.append("высокий белок для спортсменов")
    if "остр" in q:
        filtered = [m for m in filtered if m["spicy"]]
        notes.append("острые блюда")
    if "дешев" in q or "бюджет" in q or "150" in q:
        filtered = [m for m in filtered if m["final_price"] <= 160]
        filtered.sort(key=lambda x: x["final_price"])
        notes.append("до 160 ₽")
    if "калор" in q or "легк" in q or "лёгк" in q or "похуд" in q:
        filtered.sort(key=lambda x: x["kcal"])
        notes.append("минимум калорий")

    # Поиск по конкретному названию блюда
    exact = [m for m in menu_items if m["name"].lower() in q]
    if exact:
        m = exact[0]
        al = ", ".join(m["allergens"]) if m["allergens"] else "нет"
        st_txt = f"В наличии {m['stock']} шт." if m["stock"] > 0 else "Сейчас нет в наличии"
        return (
            f"**{m['name']}** ({m['location']}) — **{m['final_price']} ₽** ({st_txt}). "
            f"КБЖУ: **{m['kcal']} ккал** (Б {m['protein']}г / Ж {m['fat']}г / У {m['carbs']}г). "
            f"Состав: {', '.join(m['ingredients'])}. Аллергены: **{al}**. "
            f"Расчётное время получения: ~**{m['total_min']} мин**."
        )

    if not filtered:
        return "По заданным условиям среди блюд в наличии ничего не найдено. Попробуйте смягчить ограничения или собрать индивидуальное блюдо в Конструкторе заказа."

    top = filtered[:4]
    title = f"Подборка ({', '.join(notes)})" if notes else "Рекомендуемые блюда в наличии"
    lines = [f"**{title}:**"]
    for m in top:
        lines.append(
            f"- **{m['name']}** ({m['location']}) — **{m['final_price']} ₽**, "
            f"{m['kcal']} ккал (Б:{m['protein']} Ж:{m['fat']} У:{m['carbs']}), ~{m['total_min']} мин"
        )
    return "\n".join(lines)


# ==========================================
# 5. ВИЗУАЛИЗАЦИЯ (БЛОКИРОВКА ГРАФИКОВ И МЕТРИК) И ИНТЕРФЕЙС
# ==========================================
def _style_fig(fig: go.Figure, height: int = 350) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=42, b=20),
        font=dict(family="Inter, sans-serif", color="#1E293B", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        dragmode=False,
        hovermode=False,
        clickmode="none",
    )
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _render_static_chart(fig: go.Figure, height: int = 350) -> None:
    """Полностью статичный график: запрещены зум, перетаскивание, клики и подсказки."""
    styled = _style_fig(fig, height)
    try:
        st.plotly_chart(styled, width="stretch", config=STATIC_PLOT_CONFIG)
    except TypeError:
        st.plotly_chart(styled, use_container_width=True, config=STATIC_PLOT_CONFIG)


def _render_table(df: pd.DataFrame) -> None:
    """Таблица только для чтения."""
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def _apply_time_xaxis(fig: go.Figure, title: str = "Время суток") -> None:
    tickvals = list(range(10 * 60 + 30, 15 * 60 + 46, 30))
    ticktext = [min_to_str(m) for m in tickvals]
    fig.update_xaxes(tickvals=tickvals, ticktext=ticktext, title=title, fixedrange=True)


def _init_app_state() -> None:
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
    if "card_scan_log" not in st.session_state:
        st.session_state.card_scan_log = [
            {"Время": "11:45", "Зачётка": "260101", "Студент": "Соколов А.С.", "Окно": "Непик", "Скидка": "20%", "Бонусы": "+35 Б"},
            {"Время": "14:10", "Зачётка": "260105", "Студент": "Новикова П.Е.", "Окно": "Скидки на остатки", "Скидка": "25%", "Бонусы": "+25 Б"},
        ]


def _highlight_ingredients_html(ingredients: List[str], allergens: List[str]) -> str:
    """Подсвечивает аллергены и острые компоненты ярким цветом прямо в тексте состава."""
    parts = []
    for ing in ingredients:
        low = ing.lower()
        is_allergen = False
        for al in allergens:
            kws = ALLERGEN_KEYWORDS.get(al, [])
            if any(k in low for k in kws):
                is_allergen = True
                break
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
    top_week = sorted(week_pop.items(), key=lambda x: -x[1])[:3]
    top_month = sorted(month_pop.items(), key=lambda x: -x[1])[:3]
    top_week_names = {k for k, _ in top_week}
    top_month_names = {k for k, _ in top_month}
    favs = set(student.get("favorites", []))

    items = []
    for base in MENU_CATALOG:
        name = base["name"]
        stock = st.session_state.menu_stock.get(name, base["stock"])
        r_sum, r_cnt = st.session_state.menu_ratings.get(name, [base["rating_sum"], base["rating_cnt"]])
        rating = round(r_sum / max(1, r_cnt), 2)

        # Цена со скидкой действует в столовой (в кафе — базовая)
        disc_pct = advice["discount_now"] if base["location"] == "Столовая" else 0
        final_price = int(round(base["base_price"] * (1 - disc_pct / 100.0)))

        # Расчёт времени готовки с учётом текущей очереди точки
        if base["location"] == "Столовая":
            queue_min = advice["wait_stol"]
        else:
            queue_min = advice["cafe_waits"].get(base["location"], 2.0)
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


def _render_student_login() -> Optional[dict]:
    """Экран входа по номеру зачётной книжки."""
    students = st.session_state.students_db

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
            b_in, b_reg = st.columns(2)
            with b_in:
                if st.button("Войти по зачётке", type="primary", use_container_width=True):
                    code = z_input.strip()
                    found = next((s for s in students if s["zachetka"] == code), None)
                    if found:
                        st.session_state.logged_zachetka = found["zachetka"]
                        st.toast(f"Добро пожаловать, {found['fio']}!")
                        st.rerun()
                    else:
                        st.error("Зачётка не найдена. Проверьте номер или зарегистрируйте новую справа.")

            st.caption("Быстрый вход для демонстрации (выберите тестовую зачётку):")
            demo_cols = st.columns(3)
            for i, demo_s in enumerate(students[:3]):
                with demo_cols[i]:
                    if st.button(f"№ {demo_s['zachetka']}\n({demo_s['fio'].split()[0]})", use_container_width=True):
                        st.session_state.logged_zachetka = demo_s["zachetka"]
                        st.rerun()

    with c2:
        with st.container(border=True):
            st.subheader("➕ Регистрация новой зачётки")
            new_z = st.text_input("Новый номер зачётки", value=f"2601{11 + len(students) - len(DEFAULT_STUDENTS):02d}")
            new_fio = st.text_input("ФИО студента", placeholder="Иванов Иван Иванович")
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
                            "group": new_grp.strip() or "Б-ИФСТ-11",
                            "benefit": new_ben,
                            "campus_score": 80,
                            "bonuses": 50,
                            "offpeak_visits": 0,
                            "favorites": ["Борщ"],
                        }
                    )
                    st.session_state.logged_zachetka = zc
                    st.toast(f"Зачётка № {zc} зарегистрирована (+50 приветственных Б)!")
                    st.rerun()

    with st.expander("📋 Список действующих зачёток для проверки"):
        demo_tbl = pd.DataFrame(
            [
                {"Зачётка": s["zachetka"], "ФИО": s["fio"], "Группа": s["group"], "Льгота": s["benefit"], "Бонусы": s["bonuses"]}
                for s in students
            ]
        )
        _render_table(demo_tbl)

    return None


def _render_dish_card(item: dict, stu: dict, key_prefix: str) -> None:
    """Отрисовка одной карточки блюда по всем пунктам ТЗ."""
    out_of_stock = item["stock"] <= 0
    border_col = "#FCA5A5" if out_of_stock else ("#21A038" if item["is_fav"] else "#E2E8F0")
    bg_col = "#FAFAFA" if out_of_stock else "#FFFFFF"

    # Бейджи статуса
    top_badges = []
    if item["is_fav"]:
        top_badges.append('<span style="background:#DCFCE7;color:#15803D;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">❤️ Избранное</span>')
    if item["is_day_dish"] and not out_of_stock:
        top_badges.append('<span style="background:#FEF3C7;color:#B45309;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">🔥 Товар дня</span>')
    if item["is_top_week"] and not out_of_stock:
        top_badges.append(f'<span style="background:#DBEAFE;color:#1D4ED8;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">📈 Топ недели ({item["week_sales"]} шт.)</span>')
    elif item["is_top_month"] and not out_of_stock:
        top_badges.append(f'<span style="background:#EDE9FE;color:#6D28D9;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;">🏆 Топ месяца ({item["month_sales"]} шт.)</span>')

    # Диетические и специальные метки
    diet_badges = []
    if item["halal"]:
        diet_badges.append('<span style="background:#DCFCE7;color:#166534;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">☪ Халяль</span>')
    if item["spicy"]:
        diet_badges.append('<span style="background:#FFEDD5;color:#C2410C;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">🌶 Острое</span>')
    if item["diabetic"]:
        diet_badges.append('<span style="background:#DBEAFE;color:#1E40AF;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">💙 Для диабетиков</span>')
    if item["sport"]:
        diet_badges.append('<span style="background:#F3E8FF;color:#6B21A8;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">💪 Для спортсменов</span>')
    if item["allergens"]:
        diet_badges.append(f'<span style="background:#FEE2E2;color:#B91C1C;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:700;">⚠ Аллергены: {", ".join(item["allergens"])}</span>')
    else:
        diet_badges.append('<span style="background:#ECFDF5;color:#047857;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:600;">✓ Без частых аллергенов</span>')

    # Цена и статус наличия справа
    if item["disc_pct"] > 0 and not out_of_stock:
        price_html = f'<span style="text-decoration:line-through;color:#94A3B8;font-size:13px;margin-right:6px;">{item["base_price"]} ₽</span><span style="color:#15803D;font-size:19px;font-weight:800;">{item["final_price"]} ₽</span>'
    else:
        price_html = f'<span style="color:#0F172A;font-size:19px;font-weight:800;">{item["final_price"]} ₽</span>'

    if out_of_stock:
        stock_right_html = '<span style="background:#FEE2E2;color:#B91C1C;padding:4px 10px;border-radius:8px;font-size:12px;font-weight:800;border:1px solid #FCA5A5;">НЕТ В НАЛИЧИИ</span>'
    else:
        stock_right_html = f'<span style="background:#F1F5F9;color:#334155;padding:3px 9px;border-radius:8px;font-size:12px;font-weight:600;">В наличии: {item["stock"]} шт.</span>'

    stars = "★" * int(round(item["rating"])) + "☆" * (5 - int(round(item["rating"])))
    ing_html = _highlight_ingredients_html(item["ingredients"], item["allergens"])

    with st.container(border=True):
        st.markdown(
            f"""
            <div style="background:{bg_col};border-left:4px solid {border_col};padding:6px 10px;border-radius:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                    <div>
                        <span style="font-size:17px;font-weight:700;color:#0F172A;">{item['name']}</span>
                        <span style="font-size:12px;color:#64748B;margin-left:8px;">{item['location']} · {item['category']}</span>
                    </div>
                    <div style="display:flex;align-items:center;gap:10px;">
                        {price_html}
                        {stock_right_html}
                    </div>
                </div>
                <div style="margin:6px 0;display:flex;gap:6px;flex-wrap:wrap;">{''.join(top_badges)}</div>
                <div style="font-size:13px;color:#334155;margin:6px 0;">
                    <b>Состав:</b> {ing_html}
                </div>
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:12.5px;color:#475569;margin:6px 0;">
                    <span><b>КБЖУ:</b> {item['kcal']} ккал · Б {item['protein']} г · Ж {item['fat']} г · У {item['carbs']} г</span>
                    <span><b>⏱ Готовка и выдача:</b> ~{item['total_min']} мин (готовка {item['prep_min']} + очередь {item['queue_min']:.0f})</span>
                    <span style="color:#D97706;font-weight:700;">{stars} {item['rating']:.1f}/5 ({item['rating_cnt']})</span>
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
                            "name": item["name"],
                            "location": item["location"],
                            "price": item["final_price"],
                            "kcal": item["kcal"],
                            "protein": item["protein"],
                            "fat": item["fat"],
                            "carbs": item["carbs"],
                            "prep_min": item["total_min"],
                            "removed": [],
                            "addons": [],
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
                    st.session_state.menu_ratings[item["name"]] = [r_sum, r_cnt]
                    st.session_state.user_rated[rate_key] = new_rate
                    st.toast(f"Оценка {new_rate}/5 для «{item['name']}» сохранена!")
                    st.rerun()


def render_student_view(caf_df: pd.DataFrame, adj_df: pd.DataFrame, prod_df: pd.DataFrame, current_time: str) -> None:
    _init_app_state()

    stu = _render_student_login()
    if stu is None:
        return

    tier_info = get_student_tier(stu["bonuses"], stu["benefit"], stu["campus_score"])
    advice = get_student_live_advice(caf_df, adj_df, current_time, tier_info)
    menu_items, dish_of_day = _build_enriched_menu(caf_df, adj_df, advice, stu)

    # Шапка личного кабинета с кнопкой выхода из зачётки
    h1, h2 = st.columns([4, 1])
    with h1:
        st.markdown(f"### 🪪 Личный кабинет студента (Зачётка № {stu['zachetka']})")
    with h2:
        if st.button("🚪 Выйти из зачётки", use_container_width=True):
            st.session_state.logged_zachetka = None
            st.rerun()

    # Карта студента + заблокированные KPI
    card_col, kpi_col = st.columns([1.25, 2])
    with card_col:
        st.markdown(
            f"""
            <div style="
                background: linear-gradient(135deg, #148F2B 0%, #21A038 55%, #0F766E 100%);
                color: #FFFFFF;
                border-radius: 18px;
                padding: 18px 20px;
                box-shadow: 0 10px 24px rgba(20, 143, 43, 0.25);
            ">
                <div style="display:flex; justify-content:space-between; font-size:12px; opacity:0.9;">
                    <span>ЗАЧЁТНАЯ КАРТА СГТУ</span>
                    <span>{tier_info['tier'].upper()}</span>
                </div>
                <div style="font-size:19px; font-weight:700; margin:10px 0 4px 0; color:#FFFFFF;">
                    {stu['fio']}
                </div>
                <div style="font-size:13px; opacity:0.92; margin-bottom:12px; color:#FFFFFF;">
                    Зачётка № <b>{stu['zachetka']}</b> · {stu['group']} · {stu['benefit']}
                </div>
                <div style="display:flex; justify-content:space-between; border-top:1px solid rgba(255,255,255,0.25); padding-top:10px; font-size:13px;">
                    <span>Бонусы: <b>{stu['bonuses']} Б</b></span>
                    <span>Скидка сейчас: <b>{advice['discount_now']}%</b></span>
                    <span>Избранное: <b>{len(stu['favorites'])}</b></span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with kpi_col:
        k1, k2, k3 = st.columns(3)
        k1.metric("Очередь в Столовой", f"~{advice['wait_stol']} мин", "Свободно" if advice["wait_stol"] <= 3.5 else "Пик нагрузки")
        k2.metric("Скидка по зачётке", f"{advice['discount_now']}%", f"+{advice['points_now']} Б за визит")
        k3.metric("Товар дня", dish_of_day, f"В корзине: {len(st.session_state.cart)} поз.")

        st.markdown("")
        if advice["is_happy_hour"]:
            st.success(
                f"🔥 **Окно спасения остатков ({current_time})!** По вашей зачётке действует скидка **{advice['discount_now']}%** "
                f"в столовой, очередь всего ~**{advice['wait_stol']} мин** (+{advice['points_now']} Б)."
            )
        elif advice["is_offpeak"]:
            st.success(
                f"✅ **Непиковое окно ({current_time})!** В столовой свободно (~{advice['wait_stol']} мин). "
                f"Заказывайте сейчас со скидкой **{advice['discount_now']}%** и **+{advice['points_now']} Б**."
            )
        else:
            cafes_txt = ", ".join(f"{k}: ~{v} мин" for k, v in advice["cafe_waits"].items())
            st.warning(
                f"⏳ **Час пик в столовой ({current_time}, ожидание ~{advice['wait_stol']} мин).** "
                f"Правило разгрузки: оформите предзаказ в Конструкторе на **13:50+** со скидкой **{tier_info['offpeak_discount_pct']}%** "
                f"или выберите быстрые позиции в соседних точках ({cafes_txt})."
            )

    # Вкладки личного кабинета студента
    st_tab1, st_tab2, st_tab3, st_tab4, st_tab5 = st.tabs(
        [
            "🍽️ Полное меню",
            f"❤️ Избранное ({len(stu['favorites'])})",
            f"🛒 Конструктор заказа ({len(st.session_state.cart)})",
            "🤖 Ассистент питания",
            "📈 Очередь и правила недели",
        ]
    )

    # --- СТУДЕНТ 1: Полное меню блоками с фильтрами и поиском ---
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
                    "Больше белка (БЖУ)",
                ],
            )

            g1, g2, g3 = st.columns([1.2, 1.3, 1.5])
            price_range = g1.slider("Ценовой диапазон (₽):", 80, 260, (80, 260), 10)
            excl_allergens = g2.multiselect("Исключить аллергены:", ["Глютен", "Молочное", "Яйца", "Орехи", "Кунжут", "Горчица"])
            diet_tags = g3.multiselect("Особенности и БЖУ:", ["Халяль", "Для диабетиков", "Для спортсменов", "Острое", "До 300 ккал"])

        # Применение фильтров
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

        # Строгая сортировка по ТЗ: отсутствующие ВСЕГДА внизу, наверху любимые -> Товар дня -> популярные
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
            return (oos, -x["protein"], x["kcal"])

        filtered.sort(key=_sort_key)

        st.caption(f"Найдено блюд: **{len(filtered)}** (наверху — ваши избранные и «Товар дня», отсутствующие позиции автоматически перенесены в конец списка).")
        if not filtered:
            st.info("По выбранным фильтрам блюд не найдено. Сбросьте часть ограничений.")
        else:
            for item in filtered:
                _render_dish_card(item, stu, "all")

    # --- СТУДЕНТ 2: Список Избранного ---
    with st_tab2:
        fav_items = [m for m in menu_items if m["is_fav"]]
        fav_items.sort(key=lambda x: (1 if x["stock"] <= 0 else 0, -x["week_sales"]))
        if not fav_items:
            st.info("Ваш список Избранного пуст. Нажмите «❤️ В избранное» на любом блюде во вкладке «Полное меню».")
        else:
            st.caption("Ваши любимые блюда — они также всегда отображаются в самом верху общего меню.")
            for item in fav_items:
                _render_dish_card(item, stu, "fav")

    # --- СТУДЕНТ 3: Конструктор заказа и оплата ---
    with st_tab3:
        c_build, c_cart = st.columns([1.25, 1])

        with c_build:
            with st.container(border=True):
                st.subheader("🛠️ Конструктор блюда (изменение состава)")
                avail_items = [m for m in menu_items if m["stock"] > 0]
                if not avail_items:
                    st.warning("Нет блюд в наличии для сборки заказа.")
                else:
                    sel_name = st.selectbox("Выберите блюдо для настройки:", [m["name"] for m in avail_items])
                    chosen = next(m for m in avail_items if m["name"] == sel_name)

                    rem_opts = st.multiselect("Убрать из состава:", chosen["removable"])
                    addon_names = list(chosen["addons"].keys())
                    sel_addons = st.multiselect(
                        "Добавить в блюдо:",
                        addon_names,
                        format_func=lambda a: f"{a} (+{chosen['addons'][a][0]} ₽, +{chosen['addons'][a][1]} ккал)",
                    )

                    add_price = sum(chosen["addons"][a][0] for a in sel_addons)
                    add_kcal = sum(chosen["addons"][a][1] for a in sel_addons)
                    add_p = sum(chosen["addons"][a][2] for a in sel_addons)
                    add_f = sum(chosen["addons"][a][3] for a in sel_addons)
                    add_c = sum(chosen["addons"][a][4] for a in sel_addons)

                    custom_price = chosen["final_price"] + add_price
                    custom_kcal = chosen["kcal"] + add_kcal
                    custom_p = chosen["protein"] + add_p
                    custom_f = chosen["fat"] + add_f
                    custom_c = chosen["carbs"] + add_c
                    custom_min = chosen["total_min"] + (1 if sel_addons else 0)

                    st.info(
                        f"**Итог по блюду:** **{custom_price} ₽** · "
                        f"КБЖУ: {custom_kcal} ккал (Б:{custom_p} Ж:{custom_f} У:{custom_c}) · "
                        f"Готовность ~**{custom_min} мин**"
                    )
                    if st.button("➕ Добавить собранное блюдо в корзину", type="primary", use_container_width=True):
                        st.session_state.cart.append(
                            {
                                "name": chosen["name"],
                                "location": chosen["location"],
                                "price": custom_price,
                                "kcal": custom_kcal,
                                "protein": custom_p,
                                "fat": custom_f,
                                "carbs": custom_c,
                                "prep_min": custom_min,
                                "removed": rem_opts,
                                "addons": sel_addons,
                            }
                        )
                        st.toast(f"Индивидуальное блюдо «{chosen['name']}» добавлено в корзину!")
                        st.rerun()

        with c_cart:
            with st.container(border=True):
                st.subheader("💳 Корзина и оплата по зачётке")
                if not st.session_state.cart:
                    st.info("Корзина пуста. Добавьте блюда из меню или соберите в Конструкторе слева.")
                else:
                    total_sum = 0
                    total_kcal = 0
                    max_wait = 0
                    for idx, ci in enumerate(st.session_state.cart):
                        total_sum += ci["price"]
                        total_kcal += ci["kcal"]
                        max_wait = max(max_wait, ci["prep_min"])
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
                            "Предзаказ на 11:45 (непик, без очереди)",
                            "Предзаказ на 14:05 (непик, скидка на остатки)",
                        ],
                    )
                    pay_method = st.radio("Способ оплаты:", ["СБП / Карта Мир", "Карта студента + бонусы"], horizontal=True)
                    max_bonus_use = min(stu["bonuses"], int(total_sum * 0.30))
                    use_bonuses = st.slider("Списать бонусы (до 30% заказа):", 0, max_bonus_use, 0, 5) if max_bonus_use >= 5 else 0
                    to_pay = max(0, total_sum - use_bonuses)

                    st.markdown(f"**К оплате:** **{to_pay} ₽** (калорийность заказа: {total_kcal} ккал)")

                    if st.button("✅ Оплатить и оформить заказ", type="primary", use_container_width=True):
                        # Списание остатков и обновление бонусов
                        for ci in st.session_state.cart:
                            if st.session_state.menu_stock.get(ci["name"], 0) > 0:
                                st.session_state.menu_stock[ci["name"]] -= 1
                        is_preorder_offpeak = "непик" in pickup_slot
                        earned_pts = tier_info["points_per_offpeak"] if (is_preorder_offpeak or advice["is_offpeak"]) else 5
                        stu["bonuses"] = max(0, stu["bonuses"] - use_bonuses) + earned_pts
                        if is_preorder_offpeak or advice["is_offpeak"]:
                            stu["offpeak_visits"] += 1

                        order_num = f"ЗК-{101 + len(st.session_state.orders_history)}"
                        st.session_state.orders_history.insert(
                            0,
                            {
                                "Заказ": order_num,
                                "Зачётка": stu["zachetka"],
                                "Получение": pickup_slot,
                                "Позиций": len(st.session_state.cart),
                                "Оплачено (₽)": to_pay,
                                "Способ": pay_method,
                                "Начислено Б": f"+{earned_pts}",
                            },
                        )
                        st.session_state.card_scan_log.insert(
                            0,
                            {
                                "Время": current_time,
                                "Зачётка": stu["zachetka"],
                                "Студент": stu["fio"],
                                "Окно": "Предзаказ непик" if is_preorder_offpeak else ("Непик" if advice["is_offpeak"] else "Час пик"),
                                "Скидка": f"{advice['discount_now']}%",
                                "Бонусы": f"+{earned_pts} Б",
                            },
                        )
                        st.session_state.cart = []
                        st.toast(f"Заказ {order_num} оплачен! Начислено +{earned_pts} Б.")
                        st.rerun()

                if st.session_state.orders_history:
                    st.markdown("**Последние оформленные заказы:**")
                    _render_table(pd.DataFrame(st.session_state.orders_history[:5]))

    # --- СТУДЕНТ 4: Встроенный ассистент питания ---
    with st_tab4:
        with st.container(border=True):
            st.subheader("🤖 Ассистент по меню, БЖУ и очередям")
            st.caption("Задайте вопрос или нажмите на быструю подсказку ниже:")
            q_cols = st.columns(4)
            preset_q = ""
            if q_cols[0].button("Без глютена?", use_container_width=True):
                preset_q = "Что есть без глютена?"
            if q_cols[1].button("Для спортсменов?", use_container_width=True):
                preset_q = "Что подойдёт для спортсменов с высоким белком?"
            if q_cols[2].button("Для диабетиков?", use_container_width=True):
                preset_q = "Какие блюда подходят для диабетиков?"
            if q_cols[3].button("Когда нет очереди?", use_container_width=True):
                preset_q = "Когда лучше прийти без очереди?"

            user_q = st.text_input("Ваш вопрос ассистенту:", value=preset_q, placeholder="Например: Что острое и халяль до 220 ₽? Или расскажи про Борщ")
            if user_q:
                ans = answer_menu_assistant(user_q, menu_items, advice, current_time)
                st.success(ans)

    # --- СТУДЕНТ 5: Статичный график очереди + правила на следующую неделю ---
    with st_tab5:
        with st.container(border=True):
            st.subheader("📈 График очереди в столовой и льготные окна (просмотр)")
            sp = compute_spillover_analysis(caf_df, adj_df)
            sdf = sp["series_df"]
            fig = go.Figure()
            fig.add_vrect(x0=10 * 60 + 30, x1=12 * 60 + 15, fillcolor=SBER_GREEN, opacity=0.12, line_width=0, annotation_text="Непик: скидка + Б")
            fig.add_vrect(x0=13 * 60 + 50, x1=15 * 60 + 0, fillcolor=SBER_GREEN, opacity=0.15, line_width=0, annotation_text="Скидки до 25–30%")
            fig.add_trace(
                go.Scatter(
                    x=sdf["minute"],
                    y=sdf["Очередь столовой (мин)"],
                    name="Среднее время обслуживания (мин)",
                    line=dict(color=ACCENT_RED, width=3),
                    fill="tozeroy",
                    fillcolor="rgba(229,57,53,0.08)",
                )
            )
            _apply_time_xaxis(fig, "Время")
            fig.update_yaxes(title="Минут в очереди")
            _render_static_chart(fig, 290)

        with st.container(border=True):
            st.subheader("📅 Правила разгрузки столовой на следующую неделю (30 ноя – 4 дек 2026)")
            rules_df = build_next_week_rules_table(caf_df, prod_df)
            _render_table(rules_df)


def render_admin_view(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    map_df: pd.DataFrame,
    prod_df: pd.DataFrame,
) -> None:
    _init_app_state()
    st.markdown("### 📊 Аналитика и управление «Умным фуд-хабом» СГТУ")

    all_tx = pd.concat([caf_df.drop(columns=["service_minutes"], errors="ignore"), adj_df], ignore_index=True)
    sp = compute_spillover_analysis(caf_df, adj_df)
    _, _, _, prod_sum = compute_production_and_forecast(prod_df, caf_df)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Выручка всех 3 точек (15 дн.)", f"{int(all_tx['revenue'].sum()):,} ₽".replace(",", " "), f"Столовая: {int(caf_df['revenue'].sum()):,} ₽".replace(",", " "))
    k2.metric("Пик очереди столовой", f"{sp['max_wait_val']:.1f} мин", f"в {sp['peak_wait_str']} (до 9.7 мин)")
    k3.metric("Лаг перелива в кафе", f"+{sp['best_lag_all']} мин", f"Корреляция: {sp['best_r_all']:.3f}")
    k4.metric("Убыток от списаний (15 дн.)", f"{prod_sum['total_loss_15d']:,} ₽".replace(",", " "), f"Пт: {prod_sum['friday_writeoff_pct']}% списаний", delta_color="inverse")

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        [
            "🔥 1. Тепловые карты",
            "⏱️ 2. Лаг и перелив",
            "🔄 3. Замещение блюд",
            "♻️ 4. Списания и прогноз",
            "📋 5. Правила разгрузки (неделя)",
            "🪪 6. Зачётная карта и эффект",
        ]
    )

    # --- ВКЛАДКА 1: Тепловые карты ---
    with tab1:
        with st.container(border=True):
            metric = st.radio(
                "Метрика загруженности (нормировано на число рабочих дней):",
                ["Чеки/час", "Позиции/час", "Выручка/час (₽)"],
                horizontal=True,
            )
            heatmaps = compute_heatmaps(all_tx, metric)
            locs = list(heatmaps.keys())
            cols = st.columns(len(locs))
            for col, loc in zip(cols, locs):
                with col:
                    st.markdown(f"**{loc}**")
                    fig = px.imshow(
                        heatmaps[loc],
                        text_auto=True,
                        color_continuous_scale="YlGn",
                        aspect="auto",
                        labels=dict(x="Час", y="День", color=metric),
                    )
                    _render_static_chart(fig, 290)

        with st.container(border=True):
            st.subheader("⏱️ Тепловая карта очереди в Столовой (среднее время обслуживания, мин)")
            hm_svc = compute_service_heatmap(caf_df)
            fig_svc = px.imshow(
                hm_svc,
                text_auto=True,
                color_continuous_scale="YlOrRd",
                aspect="auto",
                labels=dict(x="Час", y="День недели", color="Мин."),
            )
            _render_static_chart(fig_svc, 270)
            st.info(
                "**Инсайт по очередям:** в 10:00–11:59 и после 14:00 обслуживание в столовой занимает всего **2.2–2.4 мин**, "
                "а в 12:00–13:59 подскакивает в **2.8 раза (до 6.1 мин в среднем и 9.7 мин на пике)**. В пятницу поток падает на треть."
            )

    # --- ВКЛАДКА 2: Лаг и перелив ---
    with tab2:
        with st.container(border=True):
            st.subheader("Потоки чеков: Столовая и соседние кафе (шаг 5 мин, сглаживание 15 мин)")
            sdf = sp["series_df"]
            fig_lag = go.Figure()
            fig_lag.add_trace(go.Scatter(x=sdf["minute"], y=sdf["Столовая"], name="Столовая", line=dict(color=SBER_GREEN, width=3.5)))
            colors = [ACCENT_BLUE, ACCENT_PURPLE, ACCENT_ORANGE]
            for idx, loc in enumerate(sp["cafe_locs"]):
                fig_lag.add_trace(go.Scatter(x=sdf["minute"], y=sdf[loc], name=loc, line=dict(color=colors[idx % len(colors)], width=2.5)))
            fig_lag.add_vline(x=sp["peak_stol_min"], line_dash="dash", line_color=SBER_GREEN, annotation_text=f"Пик Столовой: {sp['peak_stol_str']}")
            fig_lag.add_vline(x=sp["peak_cafes_min"], line_dash="dash", line_color=ACCENT_BLUE, annotation_text=f"Пик кафе: {sp['peak_cafes_str']}", annotation_position="bottom right")
            _apply_time_xaxis(fig_lag)
            fig_lag.update_yaxes(title="Среднее чеков / 5 мин")
            _render_static_chart(fig_lag, 340)

            st.warning(
                f"**Эффект перелива доказан на реальных данных:** пик столовой приходится на **{sp['peak_stol_str']}** "
                f"(пик очереди **{sp['max_wait_val']:.1f} мин** в **{sp['peak_wait_str']}**), после чего волна ушедших студентов "
                f"накрывает «Кафе у входа» через **+15 мин** и «Кофейню в корпусе Б» через **+20 мин** "
                f"(кросс-корреляция **{sp['best_r_all']:.3f}**; связь между временем очереди и потоком кафе: лаг **+{sp['best_lag_wait']} мин**, корреляция **{sp['best_r_wait']:.3f}**)."
            )

        c1, c2 = st.columns([1.2, 1])
        with c1:
            with st.container(border=True):
                st.subheader("Кросс-корреляция (Столовая → Оба кафе, от -120 до +120 мин)")
                fig_cc = px.area(
                    sp["corr_df"],
                    x="Лаг (мин)",
                    y="Корреляция",
                    color_discrete_sequence=[SBER_GREEN],
                    labels={"Лаг (мин)": "Лаг (мин, >0 — кафе отстают от столовой)", "Корреляция": "Корреляция Пирсона"},
                )
                fig_cc.add_vline(x=sp["best_lag_all"], line_dash="dot", line_color=ACCENT_RED, annotation_text=f"+{sp['best_lag_all']} мин")
                _render_static_chart(fig_cc, 270)
        with c2:
            with st.container(border=True):
                st.subheader("Разбивка лага по каждой точке")
                _render_table(sp["per_cafe_df"])

    # --- ВКЛАДКА 3: Замещение спроса ---
    with tab3:
        with st.container(border=True):
            st.subheader("Таблица соответствия блюд столовой и соседних кафе")
            map_display = map_df.rename(columns={"cafeteria_dish": "Блюдо в столовой", "cafe_dish": "Аналог в соседних кафе"})
            _render_table(map_display)

            sub_df = compute_substitution_analysis(caf_df, adj_df, map_df, prod_df)
            st.subheader("Переток спроса, переплата студентов и одновременные списания в столовой")
            _render_table(sub_df)

            if not sub_df.empty:
                c1, c2 = st.columns(2)
                with c1:
                    fig_sub = go.Figure()
                    fig_sub.add_trace(go.Bar(name="Ушло в кафе (аналог)", x=sub_df["Блюдо столовой"], y=sub_df["Ушло в кафе (аналог)"], marker_color=ACCENT_BLUE))
                    fig_sub.add_trace(go.Bar(name="Списано в столовой", x=sub_df["Блюдо столовой"], y=sub_df["Списано в столовой"], marker_color=ACCENT_RED))
                    fig_sub.update_layout(barmode="group", title="Парадокс кампуса: уход в кафе и списания в столовой (порций за 15 дн.)")
                    _render_static_chart(fig_sub, 310)
                with c2:
                    fig_pr = go.Figure()
                    fig_pr.add_trace(go.Bar(name="Столовая (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Цена столовая (₽)"], marker_color=SBER_GREEN))
                    fig_pr.add_trace(go.Bar(name="Аналог в кафе (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Цена кафе (₽)"], marker_color=ACCENT_ORANGE))
                    fig_pr.update_layout(barmode="group", title="Разница в цене: студенты переплачивают 28–65 ₽ из-за очереди")
                    _render_static_chart(fig_pr, 310)

                top_row = sub_df.iloc[0]
                st.info(
                    f"**Главный парадокс данных:** за 15 дней студенты купили **{int(sub_df['Ушло в кафе (аналог)'].sum())} порций** "
                    f"более дорогих аналогов в кафе (переплачивая от 28 до 65 ₽), в то время как столовая списала **{int(sub_df['Списано в столовой'].sum())} порций** "
                    f"своих блюд на **{int(sub_df['Убыток списаний (₽)'].sum()):,} ₽**! Лидер потерь — **«{top_row['Блюдо столовой']}»** "
                    f"(списано {top_row['Списано в столовой']} порц., тогда как в кафе купили {top_row['Ушло в кафе (аналог)']} шт. «{top_row['Аналог в кафе']}»)."
                    .replace(",", " ")
                )

    # --- ВКЛАДКА 4: Списания и прогноз ---
    with tab4:
        with st.container(border=True):
            st.subheader("⚙️ Параметры оптимизации варки и распродажи остатков")
            s1, s2, s3 = st.columns(3)
            buf_pct = s1.slider("Страховой запас к прогнозу (%)", 0, 15, 5, 1)
            disc_14 = s2.slider("Скидка на остатки после 14:00 (%)", 10, 50, 25, 5)
            card_shift = s3.slider("Переток по Карте студента (%)", 5, 40, 20, 5)

            dish_agg, dow_agg, forecast_df, psum = compute_production_and_forecast(prod_df, caf_df, buf_pct, disc_14, card_shift)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Списания за 15 дней", f"{psum['total_loss_15d']:,} ₽".replace(",", " "), f"{psum['total_writeoff_pct']}% выпуска")
            m2.metric("Аномалия пятницы", f"{psum['friday_writeoff_pct']}%", "План не снижают в Пт", delta_color="inverse")
            m3.metric("Экономия умной варки", f"+{psum['weekly_plan_saving']:,} ₽/нед".replace(",", " "), "на 30 ноя – 4 дек")
            m4.metric("Общий эффект (варка + скидки)", f"+{psum['monthly_total_saving']:,} ₽/мес".replace(",", " "))

            c_l, c_r = st.columns(2)
            with c_l:
                fig_dow = go.Figure()
                fig_dow.add_trace(go.Bar(name="Приготовлено/день", x=dow_agg["День"], y=dow_agg["Приготовлено_в_день"], marker_color="#CBD5E1"))
                fig_dow.add_trace(go.Bar(name="Продано/день", x=dow_agg["День"], y=dow_agg["Продано_в_день"], marker_color=SBER_GREEN))
                fig_dow.add_trace(go.Bar(name="Списано/день", x=dow_agg["День"], y=dow_agg["Списано_в_день"], marker_color=ACCENT_RED))
                fig_dow.update_layout(barmode="group", title="Пятничная аномалия: выпуск стабилен, спрос падает на 35%")
                _render_static_chart(fig_dow, 320)
            with c_r:
                fig_d = px.bar(
                    dish_agg,
                    x="Блюдо",
                    y="Доля списаний (%)",
                    text="Доля списаний (%)",
                    color="Убыток",
                    color_continuous_scale=[[0, ACCENT_ORANGE], [1, ACCENT_RED]],
                    labels={"Блюдо": "Блюдо", "Доля списаний (%)": "Доля списаний (%)", "Убыток": "Убыток (₽)"},
                    title="Списания по блюдам столовой (15 дней)",
                )
                fig_d.update_traces(texttemplate="%{text}%", textposition="outside")
                _render_static_chart(fig_d, 320)

            st.subheader("📅 План варки и прогноз спроса на 30 ноября – 4 декабря 2026")
            _render_table(forecast_df)

            csv_bytes = forecast_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
            st.download_button(
                "⬇️ Скачать план варки на 30 ноя – 4 дек (таблица)",
                data=csv_bytes,
                file_name="plan_varki_30nov_04dec_2026.csv",
                mime="text/csv",
                type="primary",
            )

    # --- ВКЛАДКА 5: Система рекомендаций на основе правил (таблица на неделю) ---
    with tab5:
        with st.container(border=True):
            st.subheader("📋 Система рекомендаций на основе правил: разгрузка столовой на 30 ноя – 4 дек 2026")
            st.markdown(
                "Правила автоматически формируются по прогнозу очереди (`12:00–13:59`) и рискам списаний каждого дня недели "
                "и передаются в личный кабинет студента (уведомления, скидки по зачётке и предзаказ в Конструкторе)."
            )
            rules_df = build_next_week_rules_table(caf_df, prod_df)
            _render_table(rules_df)

            rules_bytes = rules_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
            st.download_button(
                "⬇️ Скачать таблицу правил разгрузки на неделю",
                data=rules_bytes,
                file_name="pravila_razgruzki_30nov_04dec_2026.csv",
                mime="text/csv",
                type="primary",
            )

    # --- ВКЛАДКА 6: Карта студента (зачётка) и экономический эффект ---
    with tab6:
        with st.container(border=True):
            st.subheader("🪪 Экономика внедрения системы входа по зачётным книжкам")
            st.markdown(
                "Идентификация по номеру зачётной книжки отделяет поток студентов от гостей и запускает адресные стимулы: "
                "**социальные льготы**, **скидки в непиковые часы** (10:30–12:15 и 13:50–15:00) и **предзаказ в Конструкторе**."
            )
            p1, p2, p3 = st.columns(3)
            adoption = p1.slider("Охват студентов зачётными картами (%)", 20, 100, 75, 5)
            shift_rate = p2.slider("Готовность сдвинуть обед в непик (%)", 10, 60, 35, 5)
            avg_disc = p3.slider("Средняя скидка в непик (%)", 5, 25, 12, 1)

            sim = simulate_student_card_impact(caf_df, adj_df, map_df, adoption, shift_rate, avg_disc)

            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Очередь в пик (было → стало)", f"{sim['new_peak_wait']} мин", f"-{sim['wait_reduction_pct']}% (было {sim['base_peak_wait']} мин)")
            r2.metric("Возврат клиентов из кафе", f"+{sim['returned_orders_day']} чек/день", f"Сдвиг в непик: {sim['effective_shift_pct']}%")
            r3.metric("Доп. выручка столовой", f"+{sim['added_revenue_month']:,} ₽/мес".replace(",", " "))
            r4.metric("Чистый эффект с учётом скидок", f"{sim['net_effect_month']:+,} ₽/мес".replace(",", " "), f"Бюджет скидок: {sim['discount_budget_month']:,} ₽".replace(",", " "))

            c_t1, c_t2 = st.columns([1, 1.35])
            with c_t1:
                st.markdown("**Матрица скидок и льгот:**")
                tiers_table = pd.DataFrame(
                    [
                        {"Уровень": "Базовый (0–199 Б)", "Скидка в непик": "5%", "Бонусы/визит": "+15 Б", "Доп. льготы": "Учёт визитов"},
                        {"Уровень": "Активный (200–349 Б / рейтинг ≥85)", "Скидка в непик": "10%", "Бонусы/визит": "+25 Б", "Доп. льготы": "Скидка 25% после 14:00"},
                        {"Уровень": "Лидер кампуса (350+ Б / рейтинг ≥95)", "Скидка в непик": "15%", "Бонусы/визит": "+35 Б", "Доп. льготы": "Приоритет + купоны"},
                        {"Уровень": "Социальная льгота (суммируется)", "Скидка в непик": "+5% к уровню", "Бонусы/визит": "По уровню", "Доп. льготы": "15% в любое время"},
                    ]
                )
                _render_table(tiers_table)

            with c_t2:
                st.markdown("**Реестр студентов (по номерам зачёток):**")
                reg_rows = []
                for s in st.session_state.students_db:
                    ti = get_student_tier(s["bonuses"], s["benefit"], s["campus_score"])
                    reg_rows.append(
                        {
                            "Зачётка": s["zachetka"],
                            "ФИО": s["fio"],
                            "Группа": s["group"],
                            "Льгота": s["benefit"],
                            "Бонусы": s["bonuses"],
                            "Уровень": ti["tier"],
                            "Скидка непик": f"{ti['offpeak_discount_pct']}%",
                        }
                    )
                _render_table(pd.DataFrame(reg_rows))


# ==========================================
# 6. ТОЧКА ВХОДА И CSS-СТИЛИЗАЦИЯ (ЗАПРЕТ ВЗАИМОДЕЙСТВИЯ)
# ==========================================
def main() -> None:
    ensure_light_theme_config()

    st.set_page_config(
        page_title="СГТУ | Умный фуд-хаб (Кейс 2)",
        page_icon="🍽️",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        """
        <style>
        .stApp { background-color: #F4F6F8 !important; color: #1E293B !important; }
        [data-testid="stHeader"] { background-color: #F4F6F8 !important; }
        [data-testid="stSidebar"] { background-color: #FFFFFF !important; border-right: 1px solid #E2E8F0; }
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3,
        [data-testid="stMarkdownContainer"] h4,
        [data-testid="stCaptionContainer"],
        [data-testid="stWidgetLabel"] p,
        .stRadio label p,
        .stSelectSlider label p,
        .stSlider label p { color: #1E293B !important; }

        /* Метрики: оформление + полный запрет взаимодействия в режиме просмотра */
        [data-testid="stMetric"],
        [data-testid="stMetric"] * {
            pointer-events: none !important;
            user-select: none !important;
            -webkit-user-select: none !important;
            cursor: default !important;
        }
        [data-testid="stMetric"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 14px 18px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stMetricLabel"] p,
        [data-testid="stMetricValue"] div { color: #1E293B !important; }
        [data-testid="stMetricValue"] { font-size: 1.45rem !important; }

        /* Графики: полный запрет взаимодействия, масштабирования и панелей */
        [data-testid="stPlotlyChart"],
        [data-testid="stPlotlyChart"] *,
        .js-plotly-plot,
        .js-plotly-plot *,
        .modebar-container {
            pointer-events: none !important;
            user-select: none !important;
            -webkit-user-select: none !important;
            cursor: default !important;
        }
        .modebar-container,
        [data-testid="stElementToolbar"] {
            display: none !important;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important;
            border-radius: 16px !important;
            border: 1px solid #E2E8F0 !important;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stFileUploaderDropzone"] {
            background-color: #F8FAFC !important;
            border: 1px dashed #94A3B8 !important;
            color: #1E293B !important;
        }
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] small { color: #334155 !important; }
        [data-testid="stFileUploaderDropzone"] button {
            background-color: #FFFFFF !important;
            color: #1E293B !important;
            border: 1px solid #CBD5E1 !important;
        }
        .stButton > button[kind="primary"],
        .stButton > button[kind="primary"] p {
            background-color: #21A038 !important;
            border: none;
            border-radius: 10px;
            color: #FFFFFF !important;
            font-weight: 600;
        }
        .stButton > button[kind="primary"]:hover { background-color: #148F2B !important; }
        .stButton > button[kind="secondary"],
        .stButton > button[kind="secondary"] p {
            background-color: #FFFFFF !important;
            color: #1E293B !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px;
        }
        .stTabs [data-baseweb="tab-list"] { gap: 6px; }
        .stTabs [data-baseweb="tab"] {
            background-color: #FFFFFF !important;
            color: #475569 !important;
            border-radius: 10px 10px 0 0;
            padding: 8px 14px;
            border: 1px solid #E2E8F0;
        }
        .stTabs [aria-selected="true"] {
            border-bottom: 3px solid #21A038 !important;
            color: #148F2B !important;
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown("## 🍽️ Умный фуд-хаб")
        st.caption("Кейс 2 · СГТУ · Единая система")
        st.divider()

        role = st.radio(
            "Режим работы:",
            ["🎓 Студент (вход по зачётке)", "📊 Администратор и аналитика"],
            index=0,
        )

        demo_times = ["11:00", "11:45", "12:30", "12:50", "13:10", "14:10", "14:45"]
        current_time = st.select_slider("Демо-время кампуса:", options=demo_times, value="12:50")

        st.divider()
        with st.expander("📂 Загрузить / заменить 4 таблицы данных", expanded=False):
            f_caf = st.file_uploader("Транзакции столовой", type=["csv"])
            f_adj = st.file_uploader("Транзакции соседних кафе", type=["csv"])
            f_map = st.file_uploader("Соответствие блюд меню", type=["csv"])
            f_prod = st.file_uploader("Производство и списания столовой", type=["csv"])

    caf_df, adj_df, map_df, prod_df, src_label = load_all_datasets(
        f_caf.getvalue() if f_caf else None,
        f_adj.getvalue() if f_adj else None,
        f_map.getvalue() if f_map else None,
        f_prod.getvalue() if f_prod else None,
    )

    with st.sidebar:
        st.success(src_label)

    if role == "🎓 Студент (вход по зачётке)":
        render_student_view(caf_df, adj_df, prod_df, current_time)
    else:
        render_admin_view(caf_df, adj_df, map_df, prod_df)


if __name__ == "__main__":
    main()
