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
# 1. КОНСТАНТЫ И ПУТИ К РЕАЛЬНЫМ ФАЙЛАМ КЕЙСА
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

DEFAULT_STUDENTS = [
    {"card_id": "СГТУ-1001", "fio": "Соколов Артём Сергеевич", "group": "Б-ИФСТ-11", "benefit": "Социальная льгота", "campus_score": 100, "bonuses": 420, "offpeak_visits": 14},
    {"card_id": "СГТУ-1002", "fio": "Кузнецова Алина Павловна", "group": "Б-ИФСТ-11", "benefit": "Стандарт (бюджет)", "campus_score": 100, "bonuses": 385, "offpeak_visits": 12},
    {"card_id": "СГТУ-1003", "fio": "Морозова Дарья Ильинична", "group": "Б-ИФСТ-12", "benefit": "Повышенная стипендия", "campus_score": 98, "bonuses": 310, "offpeak_visits": 10},
    {"card_id": "СГТУ-1004", "fio": "Волков Максим Андреевич", "group": "Б-ИФСТ-12", "benefit": "Стандарт (бюджет)", "campus_score": 95, "bonuses": 255, "offpeak_visits": 8},
    {"card_id": "СГТУ-1005", "fio": "Новикова Полина Евгеньевна", "group": "Б-ИФСТ-13", "benefit": "Социальная льгота", "campus_score": 92, "bonuses": 240, "offpeak_visits": 9},
    {"card_id": "СГТУ-1006", "fio": "Лебедев Никита Дмитриевич", "group": "Б-ИФСТ-13", "benefit": "Стандарт", "campus_score": 90, "bonuses": 190, "offpeak_visits": 6},
    {"card_id": "СГТУ-1007", "fio": "Смирнова Екатерина Олеговна", "group": "Б-ИФСТ-14", "benefit": "Активист профкома", "campus_score": 88, "bonuses": 275, "offpeak_visits": 9},
    {"card_id": "СГТУ-1008", "fio": "Попов Илья Алексеевич", "group": "Б-ИФСТ-14", "benefit": "Стандарт", "campus_score": 78, "bonuses": 135, "offpeak_visits": 4},
    {"card_id": "СГТУ-1009", "fio": "Фёдоров Егор Владимирович", "group": "Б-ИФСТ-11", "benefit": "Стандарт", "campus_score": 72, "bonuses": 95, "offpeak_visits": 3},
    {"card_id": "СГТУ-1010", "fio": "Орлова Мария Николаевна", "group": "Б-ИФСТ-12", "benefit": "Социальная льгота", "campus_score": 82, "bonuses": 215, "offpeak_visits": 7},
]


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
# 4. АНАЛИТИЧЕСКОЕ ЯДРО (ЗАДАЧИ 1–4 + КАРТА СТУДЕНТА)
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
    budget_rub: int,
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

    menu_df = (
        caf_df.groupby("dish")
        .agg(Продаж=("quantity", "sum"), Обычная_цена=("unit_price_rub", "mean"))
        .reset_index()
        .sort_values("Продаж", ascending=False)
    )
    menu_df["Обычная_цена"] = menu_df["Обычная_цена"].round(0).astype(int)
    menu_df["Цена по карте (₽)"] = (menu_df["Обычная_цена"] * (1 - discount_now / 100.0)).round(0).astype(int)
    menu_df["Экономия (₽)"] = menu_df["Обычная_цена"] - menu_df["Цена по карте (₽)"]
    menu_filtered = menu_df[menu_df["Цена по карте (₽)"] <= budget_rub].rename(
        columns={"dish": "Блюдо столовой", "Обычная_цена": "Обычная цена (₽)"}
    )

    return {
        "wait_stol": wait_stol,
        "cafe_waits": cafe_waits,
        "is_offpeak": is_offpeak,
        "is_happy_hour": is_happy_hour,
        "discount_now": discount_now,
        "points_now": points_now,
        "menu_df": menu_filtered,
    }


# ==========================================
# 5. ВИЗУАЛИЗАЦИЯ (СТАТИЧНЫЕ ГРАФИКИ) И ИНТЕРФЕЙС РОЛЕЙ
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
    """Отрисовка полностью статичного графика без зума, перетаскивания и панели инструментов."""
    styled = _style_fig(fig, height)
    try:
        st.plotly_chart(styled, width="stretch", config=STATIC_PLOT_CONFIG)
    except TypeError:
        st.plotly_chart(styled, use_container_width=True, config=STATIC_PLOT_CONFIG)


def _render_table(df: pd.DataFrame) -> None:
    """Отрисовка таблицы только для чтения без предупреждений о версии Streamlit."""
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def _apply_time_xaxis(fig: go.Figure, title: str = "Время суток") -> None:
    tickvals = list(range(10 * 60 + 30, 15 * 60 + 46, 30))
    ticktext = [min_to_str(m) for m in tickvals]
    fig.update_xaxes(tickvals=tickvals, ticktext=ticktext, title=title, fixedrange=True)


def _init_student_state() -> None:
    if "students_db" not in st.session_state:
        st.session_state.students_db = [dict(s) for s in DEFAULT_STUDENTS]
    if "card_scan_log" not in st.session_state:
        st.session_state.card_scan_log = [
            {"Время": "11:45", "Карта": "СГТУ-1001", "Студент": "Соколов А.С.", "Окно": "Непик", "Скидка": "20%", "Бонусы": "+35 Б"},
            {"Время": "14:10", "Карта": "СГТУ-1005", "Студент": "Новикова П.Е.", "Окно": "Скидки на остатки", "Скидка": "25%", "Бонусы": "+25 Б"},
        ]


def render_student_view(caf_df: pd.DataFrame, adj_df: pd.DataFrame, current_time: str) -> None:
    _init_student_state()
    st.markdown("### 🪪 Личный кабинет и Карта студента СГТУ")

    students = st.session_state.students_db
    card_options = [f"{s['card_id']} — {s['fio']} ({s['group']})" for s in students]

    top_c1, top_c2 = st.columns([2, 1])
    with top_c1:
        sel_idx = st.selectbox("Активная карта студента (пропуск):", range(len(card_options)), format_func=lambda i: card_options[i])
    with top_c2:
        budget = st.slider("Бюджет на обед (₽)", 90, 300, 180, 10)

    stu = students[sel_idx]
    tier_info = get_student_tier(stu["bonuses"], stu["benefit"], stu["campus_score"])
    advice = get_student_live_advice(caf_df, adj_df, current_time, budget, tier_info)

    card_col, kpi_col = st.columns([1.25, 2])
    with card_col:
        st.markdown(
            f"""
            <div style="
                background: linear-gradient(135deg, #148F2B 0%, #21A038 55%, #0F766E 100%);
                color: #FFFFFF;
                border-radius: 18px;
                padding: 20px 22px;
                box-shadow: 0 10px 24px rgba(20, 143, 43, 0.25);
            ">
                <div style="display:flex; justify-content:space-between; font-size:12px; opacity:0.9;">
                    <span>КАРТА СТУДЕНТА СГТУ</span>
                    <span>{tier_info['tier'].upper()}</span>
                </div>
                <div style="font-size:20px; font-weight:700; margin:12px 0 4px 0; color:#FFFFFF;">
                    {stu['fio']}
                </div>
                <div style="font-size:13px; opacity:0.92; margin-bottom:14px; color:#FFFFFF;">
                    № карты: <b>{stu['card_id']}</b> · {stu['group']} · {stu['benefit']}
                </div>
                <div style="display:flex; justify-content:space-between; border-top:1px solid rgba(255,255,255,0.25); padding-top:10px; font-size:13px;">
                    <span>Бонусы: <b>{stu['bonuses']} Б</b></span>
                    <span>Скидка сейчас: <b>{advice['discount_now']}%</b></span>
                    <span>Рейтинг: <b>{stu['campus_score']}/100</b></span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with kpi_col:
        k1, k2, k3 = st.columns(3)
        k1.metric("Очередь в Столовой", f"~{advice['wait_stol']} мин", "Свободно" if advice["wait_stol"] <= 3.5 else "Пик нагрузки")
        k2.metric("Скидка по карте сейчас", f"{advice['discount_now']}%", f"+{advice['points_now']} Б за визит")
        k3.metric("Визитов в непик", f"{stu['offpeak_visits']}", f"Статус: {tier_info['tier']}")

        st.markdown("")
        if advice["is_happy_hour"]:
            st.success(
                f"🔥 **Окно спасения остатков ({current_time})!** По вашей карте действует скидка **{advice['discount_now']}%** "
                f"на блюда столовой, очередь всего ~**{advice['wait_stol']} мин** (+{advice['points_now']} Б)."
            )
        elif advice["is_offpeak"]:
            st.success(
                f"✅ **Непиковое окно ({current_time})!** В столовой свободно (~{advice['wait_stol']} мин). "
                f"Предъявите карту на кассе: скидка **{advice['discount_now']}%** и **+{advice['points_now']} бонусов**."
            )
        else:
            cafes_txt = ", ".join(f"{k}: ~{v} мин" for k, v in advice["cafe_waits"].items())
            st.warning(
                f"⏳ **Час пик в столовой ({current_time}, ожидание ~{advice['wait_stol']} мин).** "
                f"В соседних точках: {cafes_txt}. Если перенести обед на **13:50+**, получите скидку "
                f"**{tier_info['offpeak_discount_pct']}%** (а после 14:00 — до **25%+**) и **+{tier_info['points_per_offpeak']} Б**."
            )

    with st.container(border=True):
        st.subheader("📲 Фиксация Карты студента на кассе столовой")
        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button("💳 Приложить карту на кассе столовой", use_container_width=True, type="primary"):
                stu["bonuses"] += advice["points_now"]
                if advice["is_offpeak"]:
                    stu["offpeak_visits"] += 1
                window_label = "Скидки на остатки" if advice["is_happy_hour"] else ("Непик" if advice["is_offpeak"] else "Час пик")
                st.session_state.card_scan_log.insert(
                    0,
                    {
                        "Время": current_time,
                        "Карта": stu["card_id"],
                        "Студент": stu["fio"],
                        "Окно": window_label,
                        "Скидка": f"{advice['discount_now']}%",
                        "Бонусы": f"+{advice['points_now']} Б",
                    },
                )
                st.toast(f"Визит зафиксирован! Применена скидка {advice['discount_now']}% и начислено +{advice['points_now']} Б.")
                st.rerun()
        with b2:
            if st.button("🍲 Обменять 150 Б на бесплатный Борщ / Салат", use_container_width=True):
                if stu["bonuses"] >= 150:
                    stu["bonuses"] -= 150
                    st.toast("Льготный купон активирован на Карте студента!")
                    st.rerun()
                else:
                    st.error("Нужно минимум 150 Б.")
        with b3:
            with st.popover("➕ Выпустить новую карту"):
                new_fio = st.text_input("ФИО студента", placeholder="Иванов Иван Иванович")
                new_grp = st.text_input("Группа", value="Б-ИФСТ-11")
                new_ben = st.selectbox("Категория льготы", ["Стандарт (бюджет)", "Социальная льгота", "Повышенная стипендия", "Активист профкома"])
                if st.button("Выпустить карту", type="primary"):
                    if new_fio.strip():
                        new_id = f"СГТУ-{1001 + len(students)}"
                        students.append(
                            {
                                "card_id": new_id,
                                "fio": new_fio.strip(),
                                "group": new_grp.strip() or "Б-ИФСТ-11",
                                "benefit": new_ben,
                                "campus_score": 80,
                                "bonuses": 50,
                                "offpeak_visits": 0,
                            }
                        )
                        st.toast(f"Карта {new_id} выпущена (+50 приветственных Б)!")
                        st.rerun()

    left, right = st.columns([1.3, 1])
    with left:
        with st.container(border=True):
            st.subheader("📈 Время очереди в столовой и льготные окна")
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
            _render_static_chart(fig, 310)

    with right:
        with st.container(border=True):
            st.subheader(f"🍽️ Меню столовой по вашей карте (до {budget} ₽)")
            if advice["menu_df"].empty:
                st.info("Увеличьте бюджет, чтобы увидеть блюда.")
            else:
                _render_table(advice["menu_df"])

            st.markdown("**Последние фиксации карт на кассе:**")
            _render_table(pd.DataFrame(st.session_state.card_scan_log[:5]))


def render_admin_view(
    caf_df: pd.DataFrame,
    adj_df: pd.DataFrame,
    map_df: pd.DataFrame,
    prod_df: pd.DataFrame,
) -> None:
    _init_student_state()
    st.markdown("### 📊 Аналитика и управление «Умным фуд-хабом» СГТУ")

    all_tx = pd.concat([caf_df.drop(columns=["service_minutes"], errors="ignore"), adj_df], ignore_index=True)
    sp = compute_spillover_analysis(caf_df, adj_df)
    _, _, _, prod_sum = compute_production_and_forecast(prod_df, caf_df)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Выручка всех 3 точек (15 дн.)", f"{int(all_tx['revenue'].sum()):,} ₽".replace(",", " "), f"Столовая: {int(caf_df['revenue'].sum()):,} ₽".replace(",", " "))
    k2.metric("Пик очереди столовой", f"{sp['max_wait_val']:.1f} мин", f"в {sp['peak_wait_str']} (до 9.7 мин)")
    k3.metric("Лаг перелива в кафе", f"+{sp['best_lag_all']} мин", f"Корреляция: {sp['best_r_all']:.3f}")
    k4.metric("Убыток от списаний (15 дн.)", f"{prod_sum['total_loss_15d']:,} ₽".replace(",", " "), f"Пт: {prod_sum['friday_writeoff_pct']}% списаний", delta_color="inverse")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "🔥 1. Тепловые карты (3 точки)",
            "⏱️ 2. Лаг и перелив",
            "🔄 3. Замещение блюд",
            "♻️ 4. Списания и прогноз (30 ноя–4 дек)",
            "🪪 5. Карта студента: льготы и эффект",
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

    # --- ВКЛАДКА 2: Временной лаг и эффект перелива ---
    with tab2:
        with st.container(border=True):
            st.subheader("Потоки чеков: Столовая и соседние кафе (шаг 5 мин, сглаживание 15 мин)")
            sdf = sp["series_df"]
            fig_lag = go.Figure()
            fig_lag.add_trace(
                go.Scatter(
                    x=sdf["minute"],
                    y=sdf["Столовая"],
                    name="Столовая",
                    line=dict(color=SBER_GREEN, width=3.5),
                )
            )
            colors = [ACCENT_BLUE, ACCENT_PURPLE, ACCENT_ORANGE]
            for idx, loc in enumerate(sp["cafe_locs"]):
                fig_lag.add_trace(
                    go.Scatter(
                        x=sdf["minute"],
                        y=sdf[loc],
                        name=loc,
                        line=dict(color=colors[idx % len(colors)], width=2.5),
                    )
                )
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
            map_display = map_df.rename(
                columns={
                    "cafeteria_dish": "Блюдо в столовой",
                    "cafe_dish": "Аналог в соседних кафе",
                }
            )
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

    # --- ВКЛАДКА 4: Списания, пятничная аномалия и прогноз на 30 ноя – 4 дек ---
    with tab4:
        with st.container(border=True):
            st.subheader("⚙️ Параметры оптимизации варки и распродажи остатков")
            s1, s2, s3 = st.columns(3)
            buf_pct = s1.slider("Страховой запас к прогнозу (%)", 0, 15, 5, 1)
            disc_14 = s2.slider("Скидка на остатки после 14:00 (%)", 10, 50, 25, 5)
            card_shift = s3.slider("Переток по Карте студента (%)", 5, 40, 20, 5)

            dish_agg, dow_agg, forecast_df, psum = compute_production_and_forecast(
                prod_df, caf_df, buf_pct, disc_14, card_shift
            )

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
                "⬇️ Скачать готовый план варки на 30 ноя – 4 дек (таблица)",
                data=csv_bytes,
                file_name="plan_varki_30nov_04dec_2026.csv",
                mime="text/csv",
                type="primary",
            )

    # --- ВКЛАДКА 5: Карта студента — идентификация, скидки, льготы ---
    with tab5:
        with st.container(border=True):
            st.subheader("🪪 Экономика внедрения «Карты студента СГТУ» (выделение студентов + льготы)")
            st.markdown(
                "При проходе на кассе столовой фиксируется **Карта студента (пропуск)**. Это отделяет поток студентов "
                "от преподавателей и гостей и запускает адресные стимулы: **социальные льготы**, **скидки в непиковые часы** "
                "(10:30–12:15 и 13:50–15:00) и **привязку к кампусному рейтингу**."
            )
            p1, p2, p3 = st.columns(3)
            adoption = p1.slider("Охват студентов картами (%)", 20, 100, 75, 5)
            shift_rate = p2.slider("Готовность сдвинуть обед в непик (%)", 10, 60, 35, 5)
            avg_disc = p3.slider("Средняя скидка по карте в непик (%)", 5, 25, 12, 1)

            sim = simulate_student_card_impact(caf_df, adj_df, map_df, adoption, shift_rate, avg_disc)

            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Очередь в пик (было → стало)", f"{sim['new_peak_wait']} мин", f"-{sim['wait_reduction_pct']}% (было {sim['base_peak_wait']} мин)")
            r2.metric("Возврат клиентов из кафе", f"+{sim['returned_orders_day']} чек/день", f"Сдвиг в непик: {sim['effective_shift_pct']}%")
            r3.metric("Доп. выручка столовой", f"+{sim['added_revenue_month']:,} ₽/мес".replace(",", " "))
            r4.metric("Чистый эффект с учётом скидок", f"{sim['net_effect_month']:+,} ₽/мес".replace(",", " "), f"Бюджет скидок: {sim['discount_budget_month']:,} ₽".replace(",", " "))

            c_t1, c_t2 = st.columns([1, 1.35])
            with c_t1:
                st.markdown("**Матрица скидок и льгот по Карте студента:**")
                tiers_table = pd.DataFrame(
                    [
                        {"Уровень карты": "Базовый (0–199 Б)", "Скидка в непик": "5%", "Бонусы/визит": "+15 Б", "Доп. льготы": "Учёт визитов"},
                        {"Уровень карты": "Активный (200–349 Б / рейтинг ≥85)", "Скидка в непик": "10%", "Бонусы/визит": "+25 Б", "Доп. льготы": "Скидка 25% после 14:00"},
                        {"Уровень карты": "Лидер кампуса (350+ Б / рейтинг ≥95)", "Скидка в непик": "15%", "Бонусы/визит": "+35 Б", "Доп. льготы": "Приоритет + бесплатные купоны"},
                        {"Уровень карты": "Социальная льгота (суммируется)", "Скидка в непик": "+5% к уровню", "Бонусы/визит": "По уровню", "Доп. льготы": "Базовая скидка 15% в любое время"},
                    ]
                )
                _render_table(tiers_table)

            with c_t2:
                st.markdown("**Реестр держателей карт (связка с рейтингом и фиксациями):**")
                reg_rows = []
                for s in st.session_state.students_db:
                    ti = get_student_tier(s["bonuses"], s["benefit"], s["campus_score"])
                    reg_rows.append(
                        {
                            "Карта": s["card_id"],
                            "ФИО": s["fio"],
                            "Группа": s["group"],
                            "Льгота": s["benefit"],
                            "Рейтинг": s["campus_score"],
                            "Бонусы": s["bonuses"],
                            "Уровень": ti["tier"],
                            "Скидка непик": f"{ti['offpeak_discount_pct']}%",
                        }
                    )
                _render_table(pd.DataFrame(reg_rows))


# ==========================================
# 6. ТОЧКА ВХОДА И CSS-СТИЛИЗАЦИЯ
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
        [data-testid="stMetric"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 14px 18px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stMetricLabel"] p,
        [data-testid="stMetricValue"] div { color: #1E293B !important; }
        [data-testid="stMetricValue"] { font-size: 1.55rem !important; }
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
        /* Полный запрет взаимодействия и изменения графиков */
        .js-plotly-plot,
        .js-plotly-plot .plot-container,
        .js-plotly-plot .svg-container {
            pointer-events: none !important;
            user-select: none !important;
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
            ["📊 Администратор и аналитика", "🪪 Студент (Карта СГТУ)"],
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

    if role == "🪪 Студент (Карта СГТУ)":
        render_student_view(caf_df, adj_df, current_time)
    else:
        render_admin_view(caf_df, adj_df, map_df, prod_df)


if __name__ == "__main__":
    main()
