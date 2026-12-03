from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from typing import Dict, Optional, Tuple
import inspect

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==========================================
# 0. КОНСТАНТЫ, ГРАФИК СТОЛОВОЙ (08:30–15:00) И ПАЛИТРА
# ==========================================
CAFETERIA_TX_PATH = Path("cafeteria_transactions.csv")
CAFES_TX_PATH = Path("adjacent_cafes_transactions.csv")
MAPPING_PATH = Path("menu_mapping.csv")
PRODUCTION_PATH = Path("cafeteria_production.csv")

OPEN_MIN, PEAK_START, CUTOFF_MIN, PEAK_END, RESCUE_START, CLOSE_MIN = (
    8 * 60 + 30, 13 * 60, 13 * 60 + 15, 13 * 60 + 40, 13 * 60 + 45, 15 * 60
)
DOW_LABELS = {0: "Пн", 1: "Вт", 2: "Ср", 3: "Чт", 4: "Пт"}
MONTH_RU = {1: "янв", 2: "фев", 3: "мар", 4: "апр", 5: "май", 6: "июн", 7: "июл", 8: "авг", 9: "сен", 10: "окт", 11: "ноя", 12: "дек"}
DEMO_TIMES = ["09:35", "11:20", "12:30", "13:10", "13:20", "13:50", "14:30", "15:05"]

C_GREEN, C_PEACH, C_TERRA, C_BRICK, C_BLUE, C_SLATE = "#2E7D5B", "#F8CBAD", "#9A5532", "#C0392B", "#2B6CB0", "#64748B"
PLOT_CONFIG = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False}

DEMO_STUDENTS = [
    {"zachetka": "260101", "fio": "Соколов Артём", "group": "Б-ИФСТ-11", "bonuses": 360, "offpeak_visits": 12},
    {"zachetka": "260102", "fio": "Кузнецова Алина", "group": "Б-ЭКОН-21", "bonuses": 225, "offpeak_visits": 7},
    {"zachetka": "260103", "fio": "Морозова Дарья", "group": "Б-АРХ-12", "bonuses": 95, "offpeak_visits": 3},
]
EXPRESS_COMBOS = [
    {"name": "Комбо №1: Котлета с пюре + Борщ", "price": 265, "prep_min": 2},
    {"name": "Комбо №2: Паста с курицей + Салат", "price": 255, "prep_min": 2},
    {"name": "Комбо №3: Борщ + Овощной салат", "price": 195, "prep_min": 1},
    {"name": "Комбо №4: Лёгкий (Салат + горячее)", "price": 215, "prep_min": 2},
]


def min_to_str(m: int) -> str:
    return f"{int(m // 60):02d}:{int(m % 60):02d}"


def str_to_min(s: str) -> int:
    h, m = map(int, s.split(":"))
    return h * 60 + m


def get_loyalty(bonuses: int) -> Tuple[str, int, int]:
    """Позитивная программа лояльности: (статус, скидка в предпик %, бонусы за непик)."""
    if bonuses >= 350:
        return "Лидер кампуса", 15, 30
    if bonuses >= 200:
        return "Активный", 12, 20
    return "Базовый", 10, 15


def _has_width(fn) -> bool:
    try:
        return "width" in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


_CH_W, _DF_W = _has_width(st.plotly_chart), _has_width(st.dataframe)


def show_chart(fig: go.Figure) -> None:
    if _CH_W:
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
    else:
        st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)


def show_df(df: pd.DataFrame) -> None:
    if _DF_W:
        st.dataframe(df, width="stretch", hide_index=True)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)


# ==========================================
# 1. ЗАГРУЗКА ДАННЫХ И FALLBACK-ГЕНЕРАТОР
# ==========================================
def _generate_fallback_datasets(seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Синтетический датасет: столовая 08:30–15:00, пик 13:00–13:40, лаг кафе +12..+20 мин, спад Пт ~35%."""
    rng = np.random.default_rng(seed)
    workdays = [datetime(2026, 11, 9) + timedelta(days=w * 7 + d) for w in range(3) for d in range(5)]
    caf_menu = {"Котлета с пюре": (179.0, 93.0), "Борщ": (125.0, 57.0), "Паста с курицей": (195.0, 98.0), "Овощной салат": (99.0, 49.0)}
    cafe_menu = {"Сэндвич с курицей": 207.0, "Суп дня": 160.0, "Ролл с курицей": 224.0, "Салат с овощами": 164.0, "Капучино": 154.0, "Булочка с корицей": 105.0}
    mapping_df = pd.DataFrame([
        ("Котлета с пюре", "Сэндвич с курицей"), ("Борщ", "Суп дня"),
        ("Паста с курицей", "Ролл с курицей"), ("Овощной салат", "Салат с овощами"),
    ], columns=["cafeteria_dish", "cafe_dish"])

    dow_mult = {0: 0.96, 1: 1.04, 2: 1.08, 3: 1.12, 4: 0.65}
    base_prep = {"Котлета с пюре": 36, "Борщ": 32, "Паста с курицей": 29, "Овощной салат": 20}
    caf_rows, adj_rows, prod_rows, st_id, cf_id = [], [], [], 1, 1

    for day in workdays:
        mult = dow_mult[day.weekday()]
        n_st = int(round(78 * mult))
        n_pk, n_pre = int(round(n_st * 0.68)), int(round(n_st * 0.22))
        mins = np.concatenate([
            rng.uniform(OPEN_MIN, PEAK_START - 2, n_pre),
            np.clip(rng.normal(13 * 60 + 18, 12, n_pk), PEAK_START, PEAK_END),
            rng.uniform(RESCUE_START, CLOSE_MIN - 2, max(1, n_st - n_pk - n_pre)),
        ])
        sold = {d: 0 for d in caf_menu}
        for m in mins:
            ts = day.replace(hour=int(m // 60), minute=int(m % 60), second=0)
            in_pk = PEAK_START <= m <= PEAK_END
            svc = float(np.clip(rng.normal(7.6 if in_pk else 2.2, 1.0 if in_pk else 0.5), 1.1, 10.5))
            dish = str(rng.choice(list(caf_menu), p=[0.30, 0.28, 0.26, 0.16]))
            qty = int(rng.choice([1, 2], p=[0.95, 0.05]))
            sold[dish] += qty
            caf_rows.append((f"ST{st_id:04d}", ts.strftime("%Y-%m-%d %H:%M:%S"), dish, qty, caf_menu[dish][0], round(svc, 1)))
            st_id += 1

        for d, (_p, cost) in caf_menu.items():
            prep = max(sold[d], int(base_prep[d] + rng.integers(-2, 3)))
            prod_rows.append((day.strftime("%Y-%m-%d"), "15:00", d, prep, max(0, prep - sold[d]), cost))

        for loc, shift, base_n in [("Кафе у входа", 14, 38), ("Кофейня в корпусе Б", 19, 32)]:
            n_cf = int(round(base_n * mult))
            n_cp = int(round(n_cf * 0.72))
            cmins = np.concatenate([
                np.clip(rng.normal(13 * 60 + 18 + shift, 14, n_cp), 12 * 60 + 45, 15 * 60 + 25),
                rng.uniform(9 * 60 + 30, 15 * 60 + 40, max(1, n_cf - n_cp)),
            ])
            for m in cmins:
                ts = day.replace(hour=int(m // 60), minute=int(m % 60), second=0)
                dish = str(rng.choice(list(cafe_menu), p=[0.26, 0.13, 0.18, 0.07, 0.22, 0.14]))
                qty = int(rng.choice([1, 2], p=[0.96, 0.04]))
                adj_rows.append((f"CF{cf_id:04d}", ts.strftime("%Y-%m-%d %H:%M:%S"), loc, dish, qty, cafe_menu[dish]))
                cf_id += 1

    return (
        pd.DataFrame(caf_rows, columns=["receipt_id", "datetime", "dish", "quantity", "unit_price_rub", "service_minutes"]),
        pd.DataFrame(adj_rows, columns=["receipt_id", "datetime", "location", "dish", "quantity", "unit_price_rub"]),
        mapping_df,
        pd.DataFrame(prod_rows, columns=["date", "writeoff_time", "dish", "prepared_portions", "written_off_portions", "unit_cost_rub"]),
    )


def _prep_tx(df: pd.DataFrame, default_loc: Optional[str] = None, clip_caf: bool = False) -> pd.DataFrame:
    cols = ["receipt_id", "datetime", "location", "dish", "quantity", "unit_price_rub", "service_minutes", "revenue", "date", "dow", "hour", "minute_of_day"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    aliases = {
        "dish": ("dish_name", "item_name", "item", "product", "блюдо"),
        "quantity": ("qty", "count", "amount", "количество"),
        "unit_price_rub": ("price", "unit_price", "цена"),
        "datetime": ("timestamp", "time", "date_time"),
        "service_minutes": ("wait_minutes", "wait_time", "service_time"),
    }
    df = df.rename(columns={c: t for c in df.columns for t, ks in aliases.items() if str(c).lower().strip() in ks}).copy()
    if default_loc is not None and "location" not in df.columns:
        df["location"] = default_loc
    if "receipt_id" not in df.columns:
        df["receipt_id"] = [f"R{i}" for i in range(len(df))]
    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
    df = df.dropna(subset=["datetime", "dish"]).copy()
    df["location"], df["dish"] = df["location"].astype(str).str.strip(), df["dish"].astype(str).str.strip()
    df["quantity"] = pd.to_numeric(df.get("quantity", 1), errors="coerce").fillna(1).clip(lower=1).astype(int)
    df["unit_price_rub"] = pd.to_numeric(df.get("unit_price_rub", 0.0), errors="coerce").fillna(0.0)
    if "service_minutes" in df.columns:
        df["service_minutes"] = pd.to_numeric(df["service_minutes"], errors="coerce")
    df["revenue"] = df["quantity"] * df["unit_price_rub"]
    df["date"], df["dow"], df["hour"] = df["datetime"].dt.date, df["datetime"].dt.dayofweek, df["datetime"].dt.hour
    df["minute_of_day"] = df["hour"] * 60 + df["datetime"].dt.minute
    return df[(df["minute_of_day"] >= OPEN_MIN) & (df["minute_of_day"] <= CLOSE_MIN)].copy() if clip_caf else df


@st.cache_data(show_spinner=False)
def load_all_datasets(
    up_caf: Optional[bytes] = None, up_adj: Optional[bytes] = None,
    up_map: Optional[bytes] = None, up_prod: Optional[bytes] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, str]:
    paths = (CAFETERIA_TX_PATH, CAFES_TX_PATH, MAPPING_PATH, PRODUCTION_PATH)
    uploads = (up_caf, up_adj, up_map, up_prod)
    if any(uploads):
        fb = _generate_fallback_datasets()
        raws = [pd.read_csv(BytesIO(u)) if u else (pd.read_csv(p) if p.exists() else fb[i]) for i, (u, p) in enumerate(zip(uploads, paths))]
        src = "Загруженные CSV пользователя"
    elif all(p.exists() for p in paths):
        raws, src = [pd.read_csv(p) for p in paths], "Официальные 4 CSV из папки проекта"
    else:
        raws, src = list(_generate_fallback_datasets()), "Демо-симуляция (загрузите 4 CSV в сайдбаре)"

    caf_df, adj_df = _prep_tx(raws[0], "Столовая", clip_caf=True), _prep_tx(raws[1])
    map_df = raws[2].copy()
    if {"cafeteria_dish", "cafe_dish"}.issubset(map_df.columns):
        map_df["cafeteria_dish"] = map_df["cafeteria_dish"].astype(str).str.strip()
        map_df["cafe_dish"] = map_df["cafe_dish"].astype(str).str.strip()
    else:
        map_df = pd.DataFrame(columns=["cafeteria_dish", "cafe_dish"])

    prod_df = raws[3].copy()
    if not prod_df.empty:
        prod_df["date"] = pd.to_datetime(prod_df["date"], errors="coerce").dt.date
        prod_df = prod_df.dropna(subset=["date", "dish"]).copy()
        prod_df["dow"], prod_df["dish"] = pd.to_datetime(prod_df["date"]).dt.dayofweek, prod_df["dish"].astype(str).str.strip()
        for col in ("prepared_portions", "written_off_portions"):
            prod_df[col] = pd.to_numeric(prod_df[col], errors="coerce").fillna(0).clip(lower=0).astype(int)
        prod_df["unit_cost_rub"] = pd.to_numeric(prod_df["unit_cost_rub"], errors="coerce").fillna(0.0)
        prod_df["sold_portions"] = (prod_df["prepared_portions"] - prod_df["written_off_portions"]).clip(lower=0)
        prod_df["loss_rub"] = prod_df["written_off_portions"] * prod_df["unit_cost_rub"]
    return caf_df, adj_df, map_df, prod_df, src


# ==========================================
# 2. АНАЛИТИЧЕСКОЕ ЯДРО (БЕЗ ХАРДКОДА)
# ==========================================
def _assign_slots(df: pd.DataFrame, granularity: str, include_15h: bool = True) -> Tuple[pd.DataFrame, list, list]:
    work = df[df["dow"].isin(DOW_LABELS)].copy()
    if granularity == "15 минут":
        slots = list(range(10 * 60 + 30, CLOSE_MIN, 15))
        work = work[(work["minute_of_day"] >= slots[0]) & (work["minute_of_day"] < CLOSE_MIN)].copy()
        work["slot"] = ((work["minute_of_day"] - slots[0]) // 15) * 15 + slots[0]
        return work, slots, [min_to_str(s) for s in slots]
    slots = [9, 10, 11, 12, 13, 14, 15] if include_15h else [9, 10, 11, 12, 13, 14]
    work = work[work["hour"].isin(slots)].copy()
    work["slot"] = work["hour"]
    return work, slots, [f"{h:02d}:00" for h in slots]


def compute_heatmaps(all_tx: pd.DataFrame, metric: str, granularity: str) -> Dict[str, pd.DataFrame]:
    if all_tx.empty:
        return {}
    work, slots, labels = _assign_slots(all_tx, granularity, True)
    locs = ["Столовая"] + [l for l in sorted(all_tx["location"].unique()) if l != "Столовая"]
    res = {}
    for loc in locs:
        sub = work[work["location"] == loc]
        days = sub.groupby("dow")["date"].nunique().to_dict()
        if sub.empty:
            piv = pd.DataFrame(0.0, index=list(DOW_LABELS), columns=slots)
        else:
            agg = sub.groupby(["dow", "slot"])["receipt_id"].nunique() if metric == "Чеки" else (sub.groupby(["dow", "slot"])["quantity"].sum() if metric == "Позиции" else sub.groupby(["dow", "slot"])["revenue"].sum())
            piv = agg.unstack(fill_value=0).reindex(index=list(DOW_LABELS), columns=slots, fill_value=0).astype(float)
            for d in piv.index:
                piv.loc[d] /= max(1, days.get(d, 1))
        piv.index, piv.columns = [DOW_LABELS[d] for d in piv.index], labels
        res[loc] = piv.round(1)
    return res


def compute_service_heatmap(caf_df: pd.DataFrame, granularity: str) -> pd.DataFrame:
    if caf_df.empty or "service_minutes" not in caf_df.columns:
        return pd.DataFrame()
    work, slots, labels = _assign_slots(caf_df, granularity, False)
    piv = work.groupby(["dow", "slot"])["service_minutes"].mean().unstack().reindex(index=list(DOW_LABELS), columns=slots).astype(float).round(1)
    piv.index, piv.columns = [DOW_LABELS[d] for d in piv.index], labels
    return piv


def _cross_corr(a: np.ndarray, b: np.ndarray, step: int = 5) -> Tuple[pd.DataFrame, int, float, float]:
    lags = np.arange(-90, 91, step)
    corrs = []
    for lag in lags:
        k = int(lag // step)
        a_s, b_s = (a[:-k], b[k:]) if k > 0 else ((a[-k:], b[:k]) if k < 0 else (a, b))
        corrs.append(0.0 if (len(a_s) < 5 or np.std(a_s) == 0 or np.std(b_s) == 0) else float(np.corrcoef(a_s, b_s)[0, 1]))
    cdf = pd.DataFrame({"Лаг (мин)": lags, "Корреляция": corrs})
    best = int(cdf["Корреляция"].idxmax())
    return cdf, int(cdf.loc[best, "Лаг (мин)"]), float(cdf.loc[best, "Корреляция"]), float(cdf.loc[cdf["Лаг (мин)"] == 0, "Корреляция"].iloc[0])


def compute_spillover_analysis(caf_df: pd.DataFrame, adj_df: pd.DataFrame, step: int = 5) -> dict:
    start_m, end_m = 10 * 60 + 30, 15 * 60 + 45
    grid = np.arange(start_m, end_m + 1, step)

    def _prof(df_i: pd.DataFrame) -> pd.Series:
        if df_i.empty:
            return pd.Series(0.0, index=grid)
        sub = df_i[(df_i["minute_of_day"] >= start_m) & (df_i["minute_of_day"] <= end_m)].copy()
        sub["bin"] = ((sub["minute_of_day"] - start_m) // step) * step + start_m
        return (sub.groupby("bin")["receipt_id"].nunique().reindex(grid, fill_value=0).astype(float) / max(1, df_i["date"].nunique())).rolling(3, center=True, min_periods=1).mean()

    s_stol, s_all = _prof(caf_df), _prof(adj_df)
    cafe_locs = sorted(adj_df["location"].unique()) if not adj_df.empty else []
    cafe_profs = {loc: _prof(adj_df[adj_df["location"] == loc]) for loc in cafe_locs}

    if not caf_df.empty and "service_minutes" in caf_df.columns:
        cs = caf_df[(caf_df["minute_of_day"] >= start_m) & (caf_df["minute_of_day"] <= CLOSE_MIN)].copy()
        cs["bin"] = ((cs["minute_of_day"] - start_m) // step) * step + start_m
        s_wait = cs.groupby("bin")["service_minutes"].mean().reindex(grid).interpolate(limit_area="inside").fillna(0.0).rolling(3, center=True, min_periods=1).mean()
        pk_c = caf_df[(caf_df["minute_of_day"] >= PEAK_START) & (caf_df["minute_of_day"] <= PEAK_END)]
        off_c = caf_df[(caf_df["minute_of_day"] < PEAK_START) | (caf_df["minute_of_day"] > PEAK_END)]
        pk_w = float(pk_c["service_minutes"].mean()) if not pk_c.empty else float(caf_df["service_minutes"].mean() or 0.0)
        off_w = float(off_c["service_minutes"].mean()) if not off_c.empty else 2.2
    else:
        s_wait, pk_w, off_w = pd.Series(0.0, index=grid), 0.0, 2.0

    cdf, lag_all, r_all, _ = _cross_corr(s_stol.to_numpy(), s_all.to_numpy(), step)
    _, lag_w, r_w, _ = _cross_corr(s_wait.to_numpy(), s_all.to_numpy(), step)
    pk_stol_m = int(s_stol.idxmax())

    per_cafe = []
    for loc, ser in cafe_profs.items():
        _, bl, br, sr = _cross_corr(s_stol.to_numpy(), ser.to_numpy(), step)
        pm = int(ser.idxmax())
        per_cafe.append({"Точка": loc, "Пик чеков": min_to_str(pm), "Сдвиг пика (мин)": pm - pk_stol_m, "Лаг кросс-корр. (мин)": bl, "r (с лагом)": round(br, 3), "r (лаг=0)": round(sr, 3)})

    sdata = {"minute": grid, "time_label": [min_to_str(m) for m in grid], "Столовая": s_stol.values, "Оба кафе": s_all.values, "Очередь (мин)": s_wait.values, **{loc: ser.values for loc, ser in cafe_profs.items()}}
    return {
        "series_df": pd.DataFrame(sdata), "corr_df": cdf, "cafe_locs": cafe_locs, "per_cafe_df": pd.DataFrame(per_cafe),
        "peak_stol_str": min_to_str(pk_stol_m), "peak_wait_mean": round(pk_w, 1), "offpeak_wait_mean": round(off_w, 1),
        "best_lag_all": lag_all, "best_r_all": round(r_all, 3), "best_lag_wait": lag_w, "best_r_wait": round(r_w, 3),
    }


def compute_substitution_analysis(caf_df: pd.DataFrame, adj_df: pd.DataFrame, map_df: pd.DataFrame, prod_df: pd.DataFrame) -> pd.DataFrame:
    """Трёхзонный анализ каннибализации по menu_mapping.csv: <13:00 | 13:00–13:40 | 13:45–15:00."""
    if map_df.empty or caf_df.empty or adj_df.empty:
        return pd.DataFrame()
    start_m, end_m = 10 * 60 + 30, 15 * 60 + 45
    grid = np.arange(start_m, end_m + 1, 5)
    c_sub = caf_df[(caf_df["minute_of_day"] >= start_m) & (caf_df["minute_of_day"] <= end_m)].copy()
    c_sub["bin"] = ((c_sub["minute_of_day"] - start_m) // 5) * 5 + start_m
    a_sub = adj_df[(adj_df["minute_of_day"] >= start_m) & (adj_df["minute_of_day"] <= end_m)].copy()
    a_sub["bin"] = ((a_sub["minute_of_day"] - start_m) // 5) * 5 + start_m

    def _zq(df_i: pd.DataFrame, dish: str, lo: int, hi: int) -> int:
        return int(df_i.loc[(df_i["dish"] == dish) & (df_i["minute_of_day"] >= lo) & (df_i["minute_of_day"] <= hi), "quantity"].sum())

    med_loss = float(prod_df.groupby("dish")["loss_rub"].sum().median()) if not prod_df.empty else 0.0
    rows = []
    for _, r in map_df.iterrows():
        cd, ad = r["cafeteria_dish"], r["cafe_dish"]
        if pd.isna(cd) or pd.isna(ad):
            continue
        sc = c_sub[c_sub["dish"] == cd].groupby("bin")["quantity"].sum().reindex(grid, fill_value=0).rolling(3, center=True, min_periods=1).mean().to_numpy(float)
        sa = a_sub[a_sub["dish"] == ad].groupby("bin")["quantity"].sum().reindex(grid, fill_value=0).rolling(3, center=True, min_periods=1).mean().to_numpy(float)
        _, blag, r_lag, r_sync = _cross_corr(sc, sa, 5)

        c_pre, a_pre = _zq(caf_df, cd, OPEN_MIN, PEAK_START - 1), _zq(adj_df, ad, OPEN_MIN, PEAK_START - 1)
        c_pk, a_pk = _zq(caf_df, cd, PEAK_START, PEAK_END), _zq(adj_df, ad, PEAK_START, PEAK_END)
        c_res, a_res = _zq(caf_df, cd, RESCUE_START, CLOSE_MIN), _zq(adj_df, ad, RESCUE_START, CLOSE_MIN)
        sh_pre, sh_pk = round(a_pre / max(1, c_pre + a_pre) * 100, 1), round(a_pk / max(1, c_pk + a_pk) * 100, 1)
        sh_res, sh_off = round(a_res / max(1, c_res + a_res) * 100, 1), round((a_pre + a_res) / max(1, c_pre + a_pre + c_res + a_res) * 100, 1)

        p_caf, p_adj = float(caf_df.loc[caf_df["dish"] == cd, "unit_price_rub"].mean() or 0.0), float(adj_df.loc[adj_df["dish"] == ad, "unit_price_rub"].mean() or 0.0)
        wo_qty = int(prod_df.loc[prod_df["dish"] == cd, "written_off_portions"].sum()) if not prod_df.empty else 0
        wo_loss = int(prod_df.loc[prod_df["dish"] == cd, "loss_rub"].sum()) if not prod_df.empty else 0

        is_hot = any(k in cd.lower() for k in ("котлет", "паста", "борщ", "суп", "плов", "куриц"))
        rec = "Экспресс-комбо в столовой + стоп-варка 13:15" if (is_hot and wo_loss >= med_loss) else ("Маршрутизация в кафе за 10–15 мин до пика" if (not is_hot or sh_pk > sh_off) else "Удерживать в столовой (скидка 13:50 с собой)")
        rows.append({
            "Блюдо столовой": cd, "Аналог в кафе": ad, "Столовая (₽)": int(round(p_caf)), "Кафе (₽)": int(round(p_adj)), "Переплата (₽)": int(round(p_adj - p_caf)),
            "Ушло в кафе (шт.)": int(adj_df.loc[adj_df["dish"] == ad, "quantity"].sum()), "Списано (шт.)": wo_qty, "Убыток (₽)": wo_loss,
            "Лаг (мин)": blag, "r (с лагом)": round(r_lag, 3), "r (Пирсон)": round(r_sync, 3),
            "Кафе <13:00 (%)": sh_pre, "Кафе в пик (%)": sh_pk, "Кафе 13:45–15:00 (%)": sh_res, "Кафе вне пика (%)": sh_off, "Рекомендация": rec,
        })
    return pd.DataFrame(rows).sort_values("Убыток (₽)", ascending=False) if rows else pd.DataFrame()


def compute_production_and_forecast(prod_df: pd.DataFrame, caf_df: pd.DataFrame, safety_buffer_pct: int = 5) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    if prod_df.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), {"total_loss": 0, "wo_pct": 0.0, "fri_wo_pct": 0.0, "weekly_plan_saving": 0, "n_days": 1, "gross_margin": 0.50}

    dish_agg = prod_df.groupby("dish").agg(Приготовлено=("prepared_portions", "sum"), Продано=("sold_portions", "sum"), Списано=("written_off_portions", "sum"), Убыток=("loss_rub", "sum")).reset_index().rename(columns={"dish": "Блюдо"})
    dish_agg["Доля списаний (%)"] = (dish_agg["Списано"] / dish_agg["Приготовлено"].replace(0, np.nan) * 100).fillna(0.0).round(1)
    dish_agg = dish_agg.sort_values("Убыток", ascending=False)

    dow_agg = prod_df.groupby("dow").agg(Приготовлено=("prepared_portions", "mean"), Продано=("sold_portions", "mean"), Списано=("written_off_portions", "mean")).reindex(list(DOW_LABELS)).fillna(0.0).reset_index()
    dow_agg["День"] = dow_agg["dow"].map(DOW_LABELS)
    dow_agg["Доля списаний (%)"] = (dow_agg["Списано"] / dow_agg["Приготовлено"].replace(0, np.nan) * 100).fillna(0.0).round(1)

    post_share = {}
    if not caf_df.empty:
        for d in prod_df["dish"].unique():
            dt = caf_df[caf_df["dish"] == d]
            tot = dt["quantity"].sum()
            post_share[d] = float(dt[dt["minute_of_day"] > CUTOFF_MIN]["quantity"].sum() / tot) if tot > 0 else 0.35

    last_dt = prod_df["date"].max()
    next_mon = last_dt + timedelta(days=((7 - last_dt.weekday()) % 7 or 7))
    fc_rows = []
    for dow in range(5):
        dt = next_mon + timedelta(days=dow)
        dlbl = f"{DOW_LABELS[dow]}, {dt.day} {MONTH_RU[dt.month]}"
        for dish in sorted(prod_df["dish"].unique()):
            sub = prod_df[(prod_df["dow"] == dow) & (prod_df["dish"] == dish)].sort_values("date")
            if sub.empty:
                continue
            w = np.linspace(0.7, 1.3, len(sub))
            base_sold = float(np.dot(sub["sold_portions"].to_numpy(), w / w.sum()))
            hist_prep, cost = float(sub["prepared_portions"].mean()), float(sub["unit_cost_rub"].mean())
            opt_prep = int(np.ceil(base_sold * (1 + safety_buffer_pct / 100.0)))
            saved = max(0, round(hist_prep) - opt_prep)
            cut_rem = max(1, int(np.ceil(base_sold * post_share.get(dish, 0.35) * (1 + safety_buffer_pct / 100.0))))
            fc_rows.append({
                "День": dlbl, "Блюдо": dish, "Исторический план": int(round(hist_prep)), "Прогноз спроса": round(base_sold, 1),
                "Рекомендуемая варка": opt_prep, "Контроль в 13:15 (стоп-варка)": f"Стоп при остатке > {cut_rem} порц.", "Экономия себест. (₽)": int(round(saved * cost)),
            })

    fc_df = pd.DataFrame(fc_rows)
    wo_pct = round(prod_df["written_off_portions"].sum() / max(1, prod_df["prepared_portions"].sum()) * 100, 1)
    fri_s = dow_agg.loc[dow_agg["dow"] == 4, "Доля списаний (%)"]
    margin = 0.48
    if not caf_df.empty:
        j = pd.concat([caf_df.groupby("dish")["unit_price_rub"].mean().rename("p"), prod_df.groupby("dish")["unit_cost_rub"].mean().rename("c")], axis=1).dropna()
        if not j.empty:
            margin = float(np.clip(((j["p"] - j["c"]) / j["p"].replace(0, np.nan)).mean(), 0.25, 0.75))

    return dish_agg, dow_agg, fc_df, {
        "total_loss": int(prod_df["loss_rub"].sum()), "wo_pct": wo_pct,
        "fri_wo_pct": float(fri_s.iloc[0]) if not fri_s.empty else wo_pct,
        "weekly_plan_saving": int(fc_df["Экономия себест. (₽)"].sum()) if not fc_df.empty else 0,
        "n_days": max(1, prod_df["date"].nunique()), "gross_margin": round(margin, 3),
    }


def simulate_what_if(caf_df: pd.DataFrame, adj_df: pd.DataFrame, map_df: pd.DataFrame, prod_df: pd.DataFrame, sh_pre: int, ex_cmb: int, d_resc: int, buf_p: int) -> dict:
    """What-If симулятор очередей и экономики кампуса (22 рабочих дня/мес)."""
    sp = compute_spillover_analysis(caf_df, adj_df)
    _, _, _, ps = compute_production_and_forecast(prod_df, caf_df, buf_p)
    w0, w_min = max(1.5, sp["peak_wait_mean"]), max(1.5, sp["offpeak_wait_mean"])
    s, c, d = sh_pre / 100.0, ex_cmb / 100.0, d_resc / 100.0

    w_new = max(w_min, w0 * (1.0 - 1.35 * s) * (1.0 - 0.35 * c))
    loss_m = (ps["total_loss"] / ps["n_days"]) * 22.0
    plan_save_m = min(loss_m * 0.78, ps["weekly_plan_saving"] * 4.4)
    wo_save_m = min(loss_m, plan_save_m + max(0.0, loss_m - plan_save_m) * min(0.75, 0.20 + 1.40 * d))

    mapped = set(map_df["cafe_dish"].unique()) if not map_df.empty else set()
    spill = adj_df[adj_df["dish"].isin(mapped)] if not adj_df.empty else pd.DataFrame()
    daily_spill = spill["receipt_id"].nunique() / max(1, adj_df["date"].nunique()) if not spill.empty else 0.0
    avg_chk = float(caf_df.groupby("receipt_id")["revenue"].sum().mean()) if not caf_df.empty else 160.0
    ret_rev_m = daily_spill * min(0.65, 1.15 * max(0.0, 1.0 - w_new / w0)) * avg_chk * 22.0
    ret_gp_m = ret_rev_m * ps["gross_margin"]

    caf_rev_m = (caf_df["revenue"].sum() / max(1, caf_df["date"].nunique())) * 22.0 if not caf_df.empty else 0.0
    sh_resc = float(caf_df.loc[caf_df["minute_of_day"] >= RESCUE_START, "revenue"].sum() / max(1.0, caf_df["revenue"].sum())) if not caf_df.empty else 0.12
    disc_m = caf_rev_m * (s * 0.12 + sh_resc * d)

    return {
        "w0": round(w0, 1), "w_new": round(w_new, 1), "wait_red_pct": round((1.0 - w_new / w0) * 100, 1),
        "loss_base": int(round(loss_m)), "loss_new": int(round(max(0.0, loss_m - wo_save_m))),
        "wo_save_m": int(round(wo_save_m)), "wo_red_pct": round(wo_save_m / max(1.0, loss_m) * 100, 1),
        "ret_rev_m": int(round(ret_rev_m)), "ret_gp_m": int(round(ret_gp_m)),
        "disc_m": int(round(disc_m)), "net_m": int(round(wo_save_m + ret_gp_m - disc_m)), "margin_pct": round(ps["gross_margin"] * 100, 1),
    }


def build_rules_table(caf_df: pd.DataFrame, adj_df: pd.DataFrame, prod_df: pd.DataFrame) -> pd.DataFrame:
    sp = compute_spillover_analysis(caf_df, adj_df)
    _, dow_agg, _, ps = compute_production_and_forecast(prod_df, caf_df)
    wo_map = dict(zip(dow_agg["dow"], dow_agg["Доля списаний (%)"])) if not dow_agg.empty else {}
    rows = []
    for dow in range(5):
        day, wo = DOW_LABELS[dow], round(float(wo_map.get(dow, ps["wo_pct"])), 1)
        rows.extend([
            {"День": day, "Этап (08:30–15:00)": "1. Предпик (09:30–12:55)", "Триггер из данных": f"Очередь ~{sp['offpeak_wait_mean']} мин", "Правило балансировки": "Скидка 10–15% + бонусы за ранний обед; сбор предзаказов на комбо к 13:00"},
            {"День": day, "Этап (08:30–15:00)": "2. Пик (13:00–13:40)", "Триггер из данных": f"Пик {sp['peak_wait_mean']} мин, лаг кафе {sp['best_lag_all']:+d} мин", "Правило балансировки": "Экспресс-линия горячих комбо в столовой; перекусы/кофе направлять в кафе за 10–15 мин до пика"},
            {"День": day, "Этап (08:30–15:00)": "3. Отсечка кухни (13:15–13:20)", "Триггер из данных": "До списания < 105 мин", "Правило балансировки": "Стоп-варка горячего, если текущий остаток превышает прогноз спроса на 13:20–15:00"},
            {"День": day, "Этап (08:30–15:00)": "4. Окно остатков (13:45–14:55)", "Триггер из данных": f"70 мин до 15:00 (списания {wo}%)", "Правило балансировки": (
                f"УСИЛЕННЫЙ РЕЖИМ ПЯТНИЦЫ (списания {wo}%): -35% к утренней варке, скидка 30% с 13:50 + «С собой в контейнере»"
                if dow == 4 else f"Скидка 20–25% с 13:50 + формат «Еда с собой в контейнере» до 14:55 (списания дня {wo}%)"
            )},
        ])
    return pd.DataFrame(rows)


def get_student_live_advice(caf_df: pd.DataFrame, adj_df: pd.DataFrame, current_time: str, bonuses: int) -> dict:
    cur_m = str_to_min(current_time)
    tier, pre_disc, pts = get_loyalty(bonuses)
    cafe_waits = {}
    if not adj_df.empty:
        nd = max(1, adj_df["date"].nunique())
        for loc in sorted(adj_df["location"].unique()):
            ldf = adj_df[adj_df["location"] == loc]
            if cur_m <= int(ldf["minute_of_day"].max()) + 15:
                cnt = ldf[(ldf["minute_of_day"] >= cur_m - 10) & (ldf["minute_of_day"] <= cur_m + 10)]["receipt_id"].nunique() / nd
                cafe_waits[loc] = round(max(1.2, cnt * 0.6), 1)

    if cur_m >= CLOSE_MIN:
        return {"is_closed": True, "stage": "Столовая закрыта (работала до 15:00)", "wait_stol": None, "cafe_waits": cafe_waits, "discount_now": 0, "points_now": 0, "tier": tier, "pre_disc": pre_disc, "msg": "Столовая закрыта (в 15:00 прошло списание остатков). Сейчас работают соседние кафе кампуса."}

    wait = 2.5
    if not caf_df.empty and "service_minutes" in caf_df.columns:
        val = caf_df[(caf_df["minute_of_day"] >= cur_m - 10) & (caf_df["minute_of_day"] <= cur_m + 10)]["service_minutes"].mean()
        if pd.isna(val):
            mask = (caf_df["minute_of_day"] >= PEAK_START) & (caf_df["minute_of_day"] <= PEAK_END) if PEAK_START <= cur_m <= PEAK_END else (caf_df["minute_of_day"] >= RESCUE_START if cur_m >= RESCUE_START else caf_df["minute_of_day"] < PEAK_START)
            val = caf_df.loc[mask, "service_minutes"].mean()
        wait = round(float(val if not pd.isna(val) else (caf_df["service_minutes"].mean() or 2.5)), 1)

    if PEAK_START <= cur_m <= PEAK_END:
        stage, disc, earn, msg = "Жёсткий пик (13:00–13:40)", 0, 5, f"Пик очереди (~{wait} мин). Заберите экспресс-комбо по предзаказу, перейдите в соседнее кафе за перекусом или пообедайте в 13:50 со скидкой 25%."
    elif cur_m >= RESCUE_START:
        stage, disc, earn, msg = "Окно спасения остатков (13:45–14:55)", 25, pts, f"Свободно (~{wait} мин)! До закрытия в 15:00 действует скидка 25% и формат «С собой в контейнере» (+{earn} Б)."
    else:
        stage, disc, earn, msg = "Предпик / ранний обед (08:30–12:55)", pre_disc, pts, f"Кассы свободны (~{wait} мин). Пообедайте до 13:00 со скидкой {pre_disc}% (+{pts} Б) или оформите предзаказ к 13:00."
    return {"is_closed": False, "stage": stage, "wait_stol": wait, "cafe_waits": cafe_waits, "discount_now": disc, "points_now": earn, "tier": tier, "pre_disc": pre_disc, "msg": msg}


# ==========================================
# 3. ТЕМА, СТИЛИ И ХЕЛПЕРЫ ГРАФИКОВ
# ==========================================
def _is_dark() -> bool:
    return st.session_state.get("ui_theme", "light") == "dark"


def style_fig(fig: go.Figure, height: int = 305, hovermode: str = "closest") -> go.Figure:
    txt, grid = ("#F1F5F9", "rgba(148,163,184,0.18)") if _is_dark() else ("#1E293B", "rgba(15,23,42,0.08)")
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=16, r=16, t=42, b=18),
        font=dict(family="Inter, sans-serif", color=txt, size=12), legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color=txt)),
        hovermode=hovermode, dragmode=False,
    )
    fig.update_xaxes(fixedrange=True, gridcolor=grid, tickfont=dict(color=txt), title_font=dict(color=txt))
    fig.update_yaxes(fixedrange=True, gridcolor=grid, tickfont=dict(color=txt), title_font=dict(color=txt))
    return fig


def apply_theme_css() -> None:
    d = _is_dark()
    bg, card, brd, txt, mut = ("#0F172A", "#1E293B", "#334155", "#F1F5F9", "#94A3B8") if d else ("#F7F5F3", "#FFFFFF", "#E2DCD5", "#1E293B", "#5C5854")
    tab_a = C_PEACH if d else C_TERRA
    st.markdown(f"""<style>
        .stApp, [data-testid="stHeader"] {{ background-color: {bg} !important; color: {txt} !important; }}
        [data-testid="stSidebar"] {{ background-color: {card} !important; border-right: 1px solid {brd}; }}
        [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] h1, [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3, [data-testid="stMarkdownContainer"] li, [data-testid="stCaptionContainer"],
        [data-testid="stWidgetLabel"] p, .stRadio label p, .stCheckbox label p {{ color: {txt} !important; }}
        [data-testid="stMetric"] {{ background-color: {card} !important; border: 1px solid {brd}; border-top: 3px solid {C_GREEN}; border-radius: 12px; padding: 12px 16px; }}
        [data-testid="stMetricLabel"] p {{ color: {mut} !important; font-size: 0.84rem !important; }}
        [data-testid="stMetricValue"] div {{ color: {txt} !important; font-size: 1.4rem !important; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{ background-color: {card} !important; border: 1px solid {brd} !important; border-radius: 14px !important; }}
        .stButton > button[kind="primary"], .stButton > button[kind="primary"] p {{ background-color: {C_GREEN} !important; color: #FFFFFF !important; border: none !important; border-radius: 10px; font-weight: 600; }}
        .stTabs [data-baseweb="tab-list"] {{ gap: 6px; flex-wrap: wrap; }}
        .stTabs [data-baseweb="tab"] {{ background-color: {card} !important; color: {mut} !important; border: 1px solid {brd}; border-radius: 10px 10px 0 0; padding: 8px 14px; }}
        .stTabs [aria-selected="true"] {{ border-bottom: 3px solid {tab_a} !important; color: {tab_a} !important; font-weight: 700; }}
    </style>""", unsafe_allow_html=True)


def render_header(title: str) -> None:
    c1, c2 = st.columns([5.6, 1.4])
    c1.markdown(f"### {title}")
    if c2.button("☀️ Светлая тема" if _is_dark() else "🌙 Тёмная тема", key="theme_btn", use_container_width=True):
        st.session_state.ui_theme = "light" if _is_dark() else "dark"
        st.rerun()


# ==========================================
# 4. РЕЖИМ 1: УПРАВЛЯЮЩИЙ (АНАЛИТИКА, 4 ВКЛАДКИ)
# ==========================================
def render_manager_view(caf_df: pd.DataFrame, adj_df: pd.DataFrame, map_df: pd.DataFrame, prod_df: pd.DataFrame) -> None:
    render_header("📊 Умный фуд-хаб СГТУ — Аналитика и балансировка (08:30–15:00)")
    all_tx = pd.concat([caf_df.drop(columns=["service_minutes"], errors="ignore"), adj_df], ignore_index=True)
    sp = compute_spillover_analysis(caf_df, adj_df)
    _, _, _, psum = compute_production_and_forecast(prod_df, caf_df, 5)
    base_sim = simulate_what_if(caf_df, adj_df, map_df, prod_df, 18, 40, 25, 5)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Ожидание в пик 13:00–13:40", f"{sp['peak_wait_mean']:.1f} мин", f"Вне пика: {sp['offpeak_wait_mean']:.1f} мин")
    k2.metric("Лаг эффекта перелива", f"{sp['best_lag_all']:+d} мин", f"Корреляция r = {sp['best_r_all']:.3f}")
    k3.metric("Убыток списаний за период", f"{psum['total_loss']:,} ₽".replace(",", " "), f"{psum['wo_pct']}% выпуска (Пт: {psum['fri_wo_pct']}%)", delta_color="inverse")
    k4.metric("Прогноз эффекта от правил", f"{base_sim['net_m']:+,} ₽/мес".replace(",", " "), f"Пик -{base_sim['wait_red_pct']}% · Списания -{base_sim['wo_red_pct']}%")

    tab1, tab2, tab3, tab4 = st.tabs([
        "🔥 1. Пики и эффект перелива", "🔄 2. Замещение спроса (menu_mapping)",
        "📋 3. Правила балансировки и симулятор", "♻️ 4. Списания и план варки",
    ])

    with tab1:
        with st.container(border=True):
            cg, cm = st.columns([1, 1.5])
            gran = cg.radio("Шаг тепловых карт:", ["15 минут", "По часам"], horizontal=True)
            metric = cm.radio("Метрика (среднее/день):", ["Чеки", "Позиции", "Выручка (₽)"], horizontal=True)
            hms = compute_heatmaps(all_tx, metric, gran)
            if hms:
                for col, (loc, df_hm) in zip(st.columns(len(hms)), hms.items()):
                    with col:
                        st.markdown(f"**{loc}**")
                        fh = px.imshow(df_hm, text_auto=True, aspect="auto", color_continuous_scale="YlGn", labels=dict(x="Время", y="День", color=metric))
                        fh.update_traces(hovertemplate="День: %{y}<br>Слот: %{x}<br>" + metric + ": %{z}<extra></extra>")
                        show_chart(style_fig(fh, 260, "closest"))
            hm_s = compute_service_heatmap(caf_df, gran)
            if not hm_s.empty:
                st.markdown("**Время обслуживания в столовой (`service_minutes`, мин):**")
                fs = px.imshow(hm_s, text_auto=True, aspect="auto", color_continuous_scale="YlOrRd", labels=dict(x="Время", y="День", color="Мин."))
                fs.update_traces(hovertemplate="День: %{y}<br>Слот: %{x}<br>Ожидание: %{z} мин<extra></extra>")
                show_chart(style_fig(fs, 230, "closest"))

        with st.container(border=True):
            st.subheader("Временные ряды чеков (шаг 5 мин) и логистические границы")
            sdf, fts = sp["series_df"], go.Figure()
            fts.add_vrect(x0=PEAK_START, x1=PEAK_END, fillcolor=C_BRICK, opacity=0.12, line_width=0, annotation_text="Пик 13:00–13:40", annotation_position="top left")
            fts.add_vline(x=CUTOFF_MIN, line_dash="dot", line_color=C_TERRA, annotation_text="13:15 Стоп-варка", annotation_position="bottom left")
            fts.add_vline(x=CLOSE_MIN, line_dash="dash", line_color=C_BRICK, annotation_text="15:00 Закрытие", annotation_position="top right")
            fts.add_trace(go.Scatter(x=sdf["minute"], y=sdf["Столовая"], name="Столовая", line=dict(color=C_GREEN, width=3.2), hovertemplate="Столовая: %{y:.2f} чек/5 мин<extra></extra>"))
            for i, loc in enumerate(sp["cafe_locs"]):
                fts.add_trace(go.Scatter(x=sdf["minute"], y=sdf[loc], name=loc, line=dict(color=[C_BLUE, C_TERRA, C_SLATE][i % 3], width=2.4), hovertemplate=loc + ": %{y:.2f} чек/5 мин<extra></extra>"))
            tv = list(range(10 * 60 + 30, 15 * 60 + 46, 30))
            fts.update_xaxes(tickvals=tv, ticktext=[min_to_str(m) for m in tv], title="Время суток")
            fts.update_yaxes(title="Чеков / 5 мин")
            show_chart(style_fig(fts, 325, "x unified"))
            per_txt = "; ".join(f"«{r['Точка']}» {int(r['Лаг кросс-корр. (мин)']):+d} мин (пик {r['Пик чеков']}, r={r['r (с лагом)']:.3f})" for _, r in sp["per_cafe_df"].iterrows())
            st.info(f"**Вывод из данных:** пик столовой — **{sp['peak_stol_str']}** (очередь 13:00–13:40: **{sp['peak_wait_mean']:.1f} мин** vs **{sp['offpeak_wait_mean']:.1f} мин** вне пика). Суммарный перелив в кафе отстаёт на **{sp['best_lag_all']:+d} мин** (`r = {sp['best_r_all']:.3f}`; связь с очередью: **{sp['best_lag_wait']:+d} мин**, `r = {sp['best_r_wait']:.3f}`). По точкам: {per_txt}.")

        c_cc, c_tb = st.columns([1.15, 1])
        with c_cc, st.container(border=True):
            st.subheader("Кросс-корреляция (Столовая → Кафе)")
            fcc = px.area(sp["corr_df"], x="Лаг (мин)", y="Корреляция", color_discrete_sequence=[C_GREEN])
            fcc.add_vline(x=sp["best_lag_all"], line_dash="dot", line_color=C_BRICK, annotation_text=f"{sp['best_lag_all']:+d} мин")
            fcc.update_traces(hovertemplate="Лаг: %{x:+d} мин<br>r = %{y:.3f}<extra></extra>")
            show_chart(style_fig(fcc, 250, "x unified"))
        with c_tb, st.container(border=True):
            st.subheader("Лаги и пики по каждой точке")
            show_df(sp["per_cafe_df"])

    with tab2:
        sub_df = compute_substitution_analysis(caf_df, adj_df, map_df, prod_df)
        if sub_df.empty:
            st.warning("Нет данных для анализа замещения по menu_mapping.csv.")
        else:
            c1, c2 = st.columns(2)
            with c1, st.container(border=True):
                f1 = go.Figure([
                    go.Bar(name="Ушло в кафе (аналог)", x=sub_df["Блюдо столовой"], y=sub_df["Ушло в кафе (шт.)"], marker_color=C_BLUE),
                    go.Bar(name="Списано в столовой", x=sub_df["Блюдо столовой"], y=sub_df["Списано (шт.)"], marker_color=C_BRICK),
                ])
                f1.update_layout(barmode="group", title="Топ блюд-заместителей: отток в кафе vs списания (шт.)")
                show_chart(style_fig(f1, 295, "closest"))
            with c2, st.container(border=True):
                f2 = go.Figure([
                    go.Bar(name="Столовая (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Столовая (₽)"], marker_color=C_GREEN),
                    go.Bar(name="Аналог в кафе (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Кафе (₽)"], marker_color=C_TERRA),
                ])
                f2.update_layout(barmode="group", title="Сравнение цен: переплата студента при уходе в кафе")
                show_chart(style_fig(f2, 295, "closest"))
            with st.container(border=True):
                st.subheader("Трёхзонный анализ каннибализации (<13:00 | 13:00–13:40 | 13:45–15:00)")
                show_df(sub_df)
                t0 = sub_df.iloc[0]
                st.info(f"**Парадокс спроса:** студенты купили **{int(sub_df['Ушло в кафе (шт.)'].sum())} порц.** аналогов в кафе (переплата **{int(sub_df['Переплата (₽)'].min())}–{int(sub_df['Переплата (₽)'].max())} ₽**), пока столовая списала **{int(sub_df['Списано (шт.)'].sum())} порц.** на **{int(sub_df['Убыток (₽)'].sum()):,} ₽**. Лидер потерь — **«{t0['Блюдо столовой']}»** (доля кафе в пик **{t0['Кафе в пик (%)']}%** vs вне пика **{t0['Кафе вне пика (%)']}%**, лаг **{int(t0['Лаг (мин)']):+d} мин**).".replace(",", " "))

    with tab3:
        with st.container(border=True):
            st.subheader("Rule-based расписание балансировки (Пн–Пт, 08:30–15:00)")
            rules_df = build_rules_table(caf_df, adj_df, prod_df)
            show_df(rules_df)
            st.download_button("⬇️ Скачать таблицу правил (CSV)", data=rules_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"), file_name="sgtu_balancing_rules.csv", mime="text/csv", type="primary")

        with st.container(border=True):
            st.subheader("🎛️ What-If Симулятор очередей и экономики кампуса")
            s1, s2, s3, s4 = st.columns(4)
            sh_pre = s1.slider("Сдвиг в предпик 09:30–12:55 (%)", 0, 35, 18, 1)
            ex_cmb = s2.slider("Доля экспресс-комбо в пик (%)", 0, 70, 40, 5)
            d_resc = s3.slider("Скидка в окно 13:45–14:55 (%)", 10, 40, 25, 5)
            buf_p = s4.slider("Страховой запас варки (%)", 0, 15, 5, 1)
            sim = simulate_what_if(caf_df, adj_df, map_df, prod_df, sh_pre, ex_cmb, d_resc, buf_p)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Ожидание в пик 13:00–13:40", f"{sim['w_new']} мин", f"-{sim['wait_red_pct']}% (было {sim['w0']} мин)")
            m2.metric("Снижение списаний", f"+{sim['wo_save_m']:,} ₽/мес".replace(",", " "), f"-{sim['wo_red_pct']}% от потерь")
            m3.metric("Возврат выручки из перелива", f"+{sim['ret_rev_m']:,} ₽/мес".replace(",", " "), f"Маржа ({sim['margin_pct']}%): +{sim['ret_gp_m']:,} ₽".replace(",", " "))
            m4.metric("Чистый фин. эффект кампуса", f"{sim['net_m']:+,} ₽/мес".replace(",", " "), f"Бюджет скидок: {sim['disc_m']:,} ₽".replace(",", " "))

            fcmp = go.Figure([
                go.Bar(name="Было (факт)", x=["Убыток списаний (тыс. ₽/мес)", "Очередь в пик (мин)"], y=[round(sim["loss_base"] / 1000, 1), sim["w0"]], marker_color=C_SLATE),
                go.Bar(name="Стало (с правилами)", x=["Убыток списаний (тыс. ₽/мес)", "Очередь в пик (мин)"], y=[round(sim["loss_new"] / 1000, 1), sim["w_new"]], marker_color=C_GREEN),
            ])
            fcmp.update_layout(barmode="group", title="Эффект внедрения правил: Было vs Стало")
            show_chart(style_fig(fcmp, 250, "closest"))
            with st.expander("Математические формулы расчёта"):
                st.markdown(
                    f"- **Очередь в пик (`13:00–13:40`):** $W_{{new}} = \\max(W_{{offpeak}},\\; W_0(1 - 1.35s)(1 - 0.35c))$, где $s$ — сдвиг в предпик, $c$ — доля экспресс-комбо.\n"
                    f"- **Снижение списаний:** $E_{{wo}} = E_{{plan}} + (L_{{month}} - E_{{plan}})\\cdot\\min(0.75,\\; 0.20 + 1.40d)$, где $d$ — скидка в 13:45–14:55.\n"
                    f"- **Возврат выручки и маржи:** $R_{{ret}} = Q_{{spill}}\\cdot\\min(0.65,\\; 1.15(1 - W_{{new}}/W_0))\\cdot\\bar{{C}}\\cdot 22$, фактическая маржа $m = {sim['margin_pct']}\\%$.\n"
                    f"- **Чистый эффект (₽/мес):** $E_{{net}} = E_{{wo}} + R_{{ret}}\\cdot m - B_{{disc}}$, где $B_{{disc}}$ — затраты на скидки (12% в предпик + $d$ в окне остатков)."
                )

    with tab4:
        buf_plan = st.slider("Страховой запас для плана варки (%):", 0, 15, 5, 1, key="plan_buf")
        d_agg, dw_agg, fc_df, ps = compute_production_and_forecast(prod_df, caf_df, buf_plan)
        c1, c2 = st.columns(2)
        with c1, st.container(border=True):
            fdw = go.Figure([
                go.Bar(name="Приготовлено/день", x=dw_agg["День"], y=dw_agg["Приготовлено"].round(1), marker_color=C_SLATE),
                go.Bar(name="Продано/день", x=dw_agg["День"], y=dw_agg["Продано"].round(1), marker_color=C_GREEN),
                go.Bar(name="Списано/день", x=dw_agg["День"], y=dw_agg["Списано"].round(1), marker_color=C_BRICK),
            ])
            fdw.update_layout(barmode="group", title=f"Пятничная аномалия: списания в Пт = {ps['fri_wo_pct']}%")
            show_chart(style_fig(fdw, 290, "closest"))
        with c2, st.container(border=True):
            fd = px.bar(d_agg, x="Блюдо", y="Доля списаний (%)", text="Доля списаний (%)", color="Убыток", color_continuous_scale=["#F59E0B", C_BRICK], labels={"Убыток": "Убыток (₽)"}, title="Списания по блюдам столовой")
            fd.update_traces(texttemplate="%{text}%", textposition="outside")
            show_chart(style_fig(fd, 290, "closest"))
        with st.container(border=True):
            st.subheader(f"План варки на следующую неделю (экономия себестоимости: +{ps['weekly_plan_saving']:,} ₽/нед)".replace(",", " "))
            show_df(fc_df)
            if not fc_df.empty:
                st.download_button("⬇️ Скачать план варки (CSV)", data=fc_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"), file_name="sgtu_cooking_plan.csv", mime="text/csv", type="primary")


# ==========================================
# 5. РЕЖИМ 2: СТУДЕНТ (1 ЭКРАН, CLICK & COLLECT)
# ==========================================
def render_student_view(caf_df: pd.DataFrame, adj_df: pd.DataFrame, current_time: str) -> None:
    render_header("🎓 Студент — Зачётка и быстрый предзаказ (Click & Collect)")
    students = st.session_state.students_db

    if not st.session_state.logged_zachetka:
        with st.container(border=True):
            st.subheader("Вход по номеру зачётной книжки")
            ci, cb = st.columns([2, 1])
            zi = ci.text_input("Зачётка:", placeholder="Например: 260101", label_visibility="collapsed")
            if cb.button("Войти", type="primary", use_container_width=True):
                if any(s["zachetka"] == zi.strip() for s in students):
                    st.session_state.logged_zachetka = zi.strip()
                    st.rerun()
                st.error("Зачётка не найдена. Воспользуйтесь быстрым входом ниже.")
            st.caption("Демо-вход в 1 клик:")
            for col, ds in zip(st.columns(3), students):
                if col.button(f"№ {ds['zachetka']} · {ds['fio']}", use_container_width=True):
                    st.session_state.logged_zachetka = ds["zachetka"]
                    st.rerun()
        return

    stu = next((s for s in students if s["zachetka"] == st.session_state.logged_zachetka), students[0])
    adv = get_student_live_advice(caf_df, adj_df, current_time, stu["bonuses"])

    h1, h2 = st.columns([4.5, 1.2])
    h1.markdown(f"**{stu['fio']}** ({stu['group']}, зачётка **№ {stu['zachetka']}**) · Статус: **{adv['tier']}** · Бонусы: **{stu['bonuses']} Б**")
    if h2.button("Сменить зачётку", use_container_width=True):
        st.session_state.logged_zachetka = None
        st.rerun()

    k1, k2, k3 = st.columns(3)
    k1.metric("Столовая (08:30–15:00)", "Закрыта" if adv["is_closed"] else f"~{adv['wait_stol']} мин", adv["stage"])
    cafe_txt = " · ".join(f"{k}: ~{v} мин" for k, v in adv["cafe_waits"].items()) if adv["cafe_waits"] else "Нет открытых точек"
    k2.metric("Соседние кафе", f"{len(adv['cafe_waits'])} открыто", cafe_txt)
    k3.metric("Ваша скидка сейчас", f"{adv['discount_now']}%", f"За непик: +{adv['points_now']} Б")

    if adv["is_closed"]:
        st.error(f"**{adv['stage']}.** {adv['msg']}")
    elif "жёсткий пик" in adv["stage"].lower():
        st.warning(adv["msg"])
    else:
        st.success(adv["msg"])

    c_ord, c_log = st.columns([1.3, 1])
    with c_ord, st.container(border=True):
        st.subheader("🛒 Быстрый предзаказ (Click & Collect)")
        if adv["is_closed"]:
            st.info("Столовая закрыта (работала до 15:00). Вы можете перейти в соседние кафе: " + cafe_txt)
            st.button("Оформить предзаказ в столовую", disabled=True, use_container_width=True)
        else:
            idx = st.selectbox("Экспресс-комбо столовой:", range(len(EXPRESS_COMBOS)), format_func=lambda i: f"{EXPRESS_COMBOS[i]['name']} — {EXPRESS_COMBOS[i]['price']} ₽")
            slot = st.radio("Слот получения (до 15:00):", [
                f"11:15 — ранний обед (скидка -{adv['pre_disc']}%)",
                "13:00 — экспресс-выдача без очереди",
                "13:50–14:50 — спасение остатков с собой (скидка -25%)",
            ])
            takeaway = st.checkbox("Упаковать с собой в контейнер", value=("13:50" in slot))
            sc = EXPRESS_COMBOS[idx]
            s_disc = 25 if "13:50" in slot else (adv["pre_disc"] if "11:15" in slot else 0)
            price = int(round(sc["price"] * (1 - s_disc / 100.0)))
            pts = adv["points_now"] if s_disc > 0 else 10
            st.caption(f"К оплате: **{price} ₽** (скидка {s_disc}%) · Начислим **+{pts} Б** · Выдача ~{sc['prep_min']} мин")
            if st.button("✅ Оформить предзаказ", type="primary", use_container_width=True):
                stu["bonuses"] += pts
                if s_disc > 0:
                    stu["offpeak_visits"] += 1
                st.session_state.preorders.insert(0, {
                    "Время": current_time, "Зачётка": stu["zachetka"], "Комбо": sc["name"].split(":")[0],
                    "Слот": slot.split("—")[0].strip(), "Формат": "С собой" if takeaway else "В зале", "Сумма": f"{price} ₽", "Бонусы": f"+{pts} Б",
                })
                st.toast(f"Предзаказ оформлен ({price} ₽, +{pts} Б)!")
                st.rerun()

    with c_log, st.container(border=True):
        st.subheader("🎁 Лояльность и история предзаказов")
        st.markdown("- **Предпик (08:30–12:55):** скидка **10–15%** + бонусы.\n- **Окно остатков (13:50–14:55):** скидка **25%** + контейнер с собой.\n- **Только поощрение:** перенос обеда из пика `13:00–13:40` экономит время и деньги.")
        if st.session_state.preorders:
            show_df(pd.DataFrame(st.session_state.preorders[:5]))
        else:
            st.caption("Оформите предзаказ слева — запись появится здесь.")


# ==========================================
# 6. ТОЧКА ВХОДА
# ==========================================
def main() -> None:
    st.set_page_config(page_title="СГТУ | Умный фуд-хаб (Кейс 2)", page_icon="🍽️", layout="wide", initial_sidebar_state="expanded")
    for k, v in [("ui_theme", "light"), ("students_db", [dict(s) for s in DEMO_STUDENTS]), ("logged_zachetka", None), ("preorders", [])]:
        if k not in st.session_state:
            st.session_state[k] = v

    apply_theme_css()
    with st.sidebar:
        st.markdown("## 🍽️ Умный фуд-хаб")
        st.caption("Кейс 2 · СГТУ · Столовая 08:30–15:00")
        st.divider()
        role = st.radio("Режим работы:", ["📊 Управляющий (Аналитика)", "🎓 Студент (Предзаказ)"], index=0)
        current_time = st.select_slider("Демо-время кампуса:", options=DEMO_TIMES, value="13:10")
        cm = str_to_min(current_time)
        if cm >= CLOSE_MIN:
            st.error("Столовая закрыта (работала до 15:00)")
        elif PEAK_START <= cm <= PEAK_END:
            st.warning("Жёсткий пик: 13:00–13:40")
        elif cm >= RESCUE_START:
            st.info("Окно спасения остатков (до 15:00)")
        else:
            st.success("Предпик: кассы свободны")
        st.divider()
        with st.expander("📂 Загрузить / заменить 4 CSV", expanded=False):
            f_caf = st.file_uploader("cafeteria_transactions.csv", type=["csv"])
            f_adj = st.file_uploader("adjacent_cafes_transactions.csv", type=["csv"])
            f_map = st.file_uploader("menu_mapping.csv", type=["csv"])
            f_prod = st.file_uploader("cafeteria_production.csv", type=["csv"])

    caf_df, adj_df, map_df, prod_df, src_label = load_all_datasets(
        f_caf.getvalue() if f_caf else None, f_adj.getvalue() if f_adj else None,
        f_map.getvalue() if f_map else None, f_prod.getvalue() if f_prod else None,
    )
    with st.sidebar:
        st.caption(f"Источник: **{src_label}**")

    if role == "📊 Управляющий (Аналитика)":
        render_manager_view(caf_df, adj_df, map_df, prod_df)
    else:
        render_student_view(caf_df, adj_df, current_time)


if __name__ == "__main__":
    main()
