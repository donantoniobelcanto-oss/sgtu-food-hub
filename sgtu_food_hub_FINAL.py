# ==========================================
# 5. ВИЗУАЛИЗАЦИЯ (КОФЕЙНАЯ ПАЛИТРА + АКЦЕНТЫ, БЕЗ ЭМОДЗИ)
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
        legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="right", x=1,
                    font=dict(color=txt_col, size=12), bgcolor="rgba(0,0,0,0)", itemsizing="constant"),
        bargap=0.28, bargroupgap=0.14, dragmode=False, hovermode="closest",
        hoverlabel=dict(bgcolor=hover_bg, bordercolor=hover_border, font=dict(color=txt_col, size=12)),
        clickmode="none",
    )
    if has_bar:
        try:
            fig.update_layout(barcornerradius=8)
        except Exception:
            pass
    fig.update_xaxes(fixedrange=True, showline=False,
                     showgrid=(not has_heatmap) and (is_hbar or not has_bar),
                     gridcolor=grid_col, griddash="dot", zeroline=False, zerolinecolor=zero_col,
                     tickfont=dict(color=muted_col if not has_heatmap else txt_col, size=11.5),
                     title_font=dict(color=muted_col, size=12))
    fig.update_yaxes(fixedrange=True, showline=False,
                     showgrid=(not has_heatmap) and (not is_hbar),
                     gridcolor=grid_col, griddash="dot", zeroline=False, zerolinecolor=zero_col,
                     tickfont=dict(color=txt_col if is_hbar or has_heatmap else muted_col, size=11.5),
                     title_font=dict(color=muted_col, size=12))
    if fig.layout.annotations:
        fig.update_annotations(font=dict(color=txt_col, size=11), bgcolor=ann_bg,
                               bordercolor=hover_border, borderwidth=1, borderpad=4)
    for tr in fig.data:
        if tr.type == "bar":
            tr.update(textfont=dict(color=txt_col, size=11.5), cliponaxis=False)
        elif tr.type == "heatmap":
            tr.update(xgap=4, ygap=4, textfont=dict(size=12),
                      hovertemplate="День: %{y}<br>Время: %{x}<br>Значение: <b>%{z}</b><extra></extra>")
            fig.update_coloraxes(colorbar=dict(thickness=10, len=0.84, outlinewidth=0,
                                               tickfont=dict(color=muted_col, size=10.5),
                                               title=dict(font=dict(color=muted_col, size=11))))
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
        <thead><tr style="background:{hdr_bg};color:{hdr_txt};">{ths}</tr></thead>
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
    if "rules_inline_open" not in st.session_state:
        st.session_state.rules_inline_open = False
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
    st.session_state.setdefault("pending_toasts", []).append(message)


def render_sidebar_nav(tab_specs: List[Tuple[str, str]], state_key: str) -> str:
    valid_ids = [tid for tid, _ in tab_specs]
    if st.session_state.get(state_key) not in valid_ids:
        st.session_state[state_key] = valid_ids[0]
    current = st.session_state[state_key]
    for tid, lbl in tab_specs:
        is_act = tid == current
        if st.button(lbl, key=f"sidenav_{state_key}_{tid}",
                     type="primary" if is_act else "secondary", use_container_width=True):
            if tid != current:
                st.session_state[state_key] = tid
                st.rerun()
    return st.session_state[state_key]


def _render_rules_expander() -> None:
    with st.expander("Баллы и правила («Кнут и пряник»)", expanded=False):
        st.markdown("**Критерии начисления и списания:**")
        _render_table(pd.DataFrame(CARROT_STICK_CRITERIA))
        st.markdown("**Последние события:**")
        _render_table(pd.DataFrame(st.session_state.carrot_stick_log[:6]))


def _render_carrot_stick_banner(current_time: str, peak_str: str, compact: bool = False) -> None:
    """«Кнут и пряник» с акцентными чипами и кнопками действий. compact=True — одна строка на вкладке Меню."""
    dark = _is_dark()
    cur_m = str_to_min(current_time)
    is_peak_now = 12 * 60 + 30 <= cur_m <= 13 * 60 + 40
    logged = st.session_state.get("logged_zachetka")
    is_guest = logged == "GUEST"
    stu = next((s for s in st.session_state.students_db if s["zachetka"] == logged), None) if (logged and not is_guest) else None
    bg = "#28201C" if dark else "#FFFBF7"
    brd = "#5D4A3F" if dark else "#E2CBB7"
    card_bg = "#201916" if dark else "#FFFFFF"
    card_brd = "#4A3B33" if dark else "#EAE0D6"
    txt = "#F5ECE4" if dark else "#3E322C"
    sub = "#C8B8AC" if dark else "#6E5E54"
    plus_grad = f"linear-gradient(135deg, {BRAND_PEACH} 0%, {BRAND_TERRA} 100%)"
    minus_grad = f"linear-gradient(135deg, {ACCENT_RED} 0%, #7D3324 100%)"
    plus_fg, minus_fg = "#3A2C25", "#FFE9E2"
    if stu is not None:
        t_inf = get_student_tier(stu["bonuses"], stu["benefit"], stu["campus_score"])
        status_pill = f"Рейтинг {stu['campus_score']}/100 · {t_inf['status_short']}"
    else:
        status_pill = "Старт 60 баллов · скидка до 30%"
    time_pill = f"{current_time} — пик, лучше предзаказ" if is_peak_now else f"{current_time} — свободное окно"
    plus_chip = f'<span style="background:{plus_grad};color:{plus_fg};padding:2px 9px;border-radius:999px;font-size:11px;font-weight:800;">Пряник +5…+15 Б</span>'
    minus_chip = f'<span style="background:{minus_grad};color:{minus_fg};padding:2px 9px;border-radius:999px;font-size:11px;font-weight:800;">Кнут -8…-15 Б</span>'
    if compact:
        st.markdown(
            f"""
            <div style="background:{bg};border:1px solid {brd};border-left:4px solid {BRAND_TERRA};border-radius:12px;padding:8px 14px;margin:2px 0 8px 0;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                    <span style="font-size:14px;font-weight:800;color:{txt};">Кнут и пряник</span>
                    {plus_chip}{minus_chip}
                    <span style="font-size:12px;color:{sub};font-weight:600;">{time_pill} · {status_pill}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        b1, b2, _sp = st.columns([1.5, 1.5, 4])
        with b1:
            if is_guest:
                if st.button("Войти по зачётке", key="cs_compact_login", type="primary", use_container_width=True):
                    st.session_state.logged_zachetka = None
                    st.rerun()
            else:
                if st.button("Оформить предзаказ", key="cs_compact_pre", type="primary", use_container_width=True):
                    st.session_state.active_student_tab = "builder"
                    st.rerun()
        with b2:
            if st.button("Правила и баллы", key="cs_compact_rules", use_container_width=True):
                st.session_state.rules_inline_open = not st.session_state.rules_inline_open
                st.rerun()
    else:
        st.markdown(
            f"""
            <div style="background:{bg};border:1px solid {brd};border-left:4px solid {BRAND_TERRA};border-radius:14px;padding:12px 16px;margin:4px 0 10px 0;">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
                    <span style="font-size:16px;font-weight:800;color:{txt};">Система «Кнут и пряник» — обед без очереди и со скидкой</span>
                    <span style="font-size:12px;color:{sub};font-weight:600;">{time_pill} · <b>{status_pill}</b></span>
                </div>
                <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(220px, 1fr));gap:8px;">
                    <div style="background:{card_bg};border:1px solid {card_brd};border-radius:10px;padding:8px 11px;">
                        {plus_chip}
                        <div style="font-size:12.5px;color:{sub};margin-top:4px;">Обед или предзаказ до 13:00 и после 13:50 даёт скидку 10–30% и быструю выдачу.</div>
                    </div>
                    <div style="background:{card_bg};border:1px solid {card_brd};border-radius:10px;padding:8px 11px;">
                        {minus_chip}
                        <div style="font-size:12.5px;color:{sub};margin-top:4px;">Невыкуп, поздняя отмена или оставленный поднос снижают баллы. Ниже 55 — скидка на паузе.</div>
                    </div>
                    <div style="background:{card_bg};border:1px solid {card_brd};border-radius:10px;padding:8px 11px;">
                        <span style="background:{plus_grad};color:{plus_fg};padding:2px 9px;border-radius:999px;font-size:11px;font-weight:800;">Пик по данным ~{peak_str}</span>
                        <div style="font-size:12.5px;color:{sub};margin-top:4px;">В пик оформляйте предзаказ, а после 14:00 забирайте готовые блюда со скидкой.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        b1, b2, _sp = st.columns([1.6, 1.6, 3.8])
        with b1:
            if st.button("Открыть меню без входа", key="cs_full_guest", type="primary", use_container_width=True):
                st.session_state.logged_zachetka = "GUEST"
                st.rerun()
        with b2:
            if st.button("Правила и баллы", key="cs_full_rules", use_container_width=True):
                st.session_state.rules_inline_open = not st.session_state.rules_inline_open
                st.rerun()
    if st.session_state.get("rules_inline_open"):
        with st.expander("Все правила и последние события по баллам", expanded=True):
            c_l, c_r = st.columns([1.35, 1])
            with c_l:
                st.markdown("**Критерии начисления и списания:**")
                _render_table(pd.DataFrame(CARROT_STICK_CRITERIA))
            with c_r:
                st.markdown("**Последние события:**")
                _render_table(pd.DataFrame(st.session_state.carrot_stick_log[:6]))


def _render_role_switcher_cards() -> str:
    """Верхняя строка: две карточки-режима + переключатель темы справа (без эмодзи)."""
    cur_role = st.session_state.get("active_role", "admin")
    dark = _is_dark()
    r_left, r_right, r_theme = st.columns([2.2, 2.2, 1.3])
    with r_left:
        if st.button("Для управляющего", key="role_card_admin",
                     type="primary" if cur_role == "admin" else "secondary", use_container_width=True):
            if cur_role != "admin":
                st.session_state.active_role = "admin"
                st.rerun()
    with r_right:
        if st.button("Для студента", key="role_card_student",
                     type="primary" if cur_role == "student" else "secondary", use_container_width=True):
            if cur_role != "student":
                st.session_state.active_role = "student"
                st.rerun()
    with r_theme:
        if st.button("Светлая тема" if dark else "Тёмная тема", key="global_theme_toggle", use_container_width=True):
            st.session_state.ui_theme = "light" if dark else "dark"
            st.rerun()
    return st.session_state.get("active_role", "admin")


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
        [data-testid="stAlert"] {{
            background-color: {alert_bg} !important;
            border: 1px solid {alert_border} !important;
            border-left: 4px solid {BRAND_TERRA} !important;
            border-radius: 12px !important;
            color: {text_c} !important;
        }}
        [data-testid="stAlert"] > div {{ background: transparent !important; border: none !important; box-shadow: none !important; }}
        [data-testid="stAlert"] p, [data-testid="stAlert"] span,
        [data-testid="stAlert"] strong {{ color: {text_c} !important; }}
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
        input::placeholder {{ color: {muted_c} !important; -webkit-text-fill-color: {muted_c} !important; opacity: 1 !important; }}
        .stApp [data-baseweb="select"] span,
        .stApp [data-baseweb="select"] div,
        .stApp [class*="stSelectbox"] div:not(:has([data-testid="stWidgetLabel"])) span,
        .stApp [class*="stMultiSelect"] div:not(:has([data-testid="stWidgetLabel"])) span {{
            color: {text_c} !important; -webkit-text-fill-color: {text_c} !important;
        }}
        .stApp [data-baseweb="select"] svg,
        .stApp [data-baseweb="input"] svg,
        .stApp [class*="stSelectbox"] svg,
        .stApp [class*="stMultiSelect"] svg,
        .stApp div:not(:has([data-testid="stWidgetLabel"])):has([role="combobox"]) svg {{
            fill: {text_c} !important; color: {text_c} !important;
        }}
        .stApp [class*="stMultiSelect"] [data-baseweb="tag"],
        .stApp [data-baseweb="select"] [data-baseweb="tag"],
        .stApp [data-baseweb="tag"] {{
            background-color: {tag_bg} !important; background: {tag_bg} !important;
            border: 1px solid {BRAND_TERRA} !important; color: {text_c} !important;
        }}
        .stApp [data-baseweb="tag"] span, .stApp [data-baseweb="tag"] svg {{
            color: {text_c} !important; fill: {text_c} !important; -webkit-text-fill-color: {text_c} !important;
        }}
        [data-testid="stToastContainer"] [data-testid="stToast"], [data-testid="stToast"] {{
            background-color: {alert_bg} !important; background: {alert_bg} !important;
            border: 1px solid {BRAND_TERRA} !important; color: {text_c} !important; border-radius: 12px !important;
        }}
        [data-testid="stToast"] *, [data-testid="stToast"] svg {{
            color: {text_c} !important; fill: {text_c} !important; -webkit-text-fill-color: {text_c} !important;
        }}
        [data-baseweb="popover"], [data-baseweb="popover"] > div,
        [data-testid="stPopoverBody"], [data-baseweb="menu"],
        [data-testid="stSelectboxVirtualDropdown"], [data-testid="stSelectboxVirtualDropdownEmpty"],
        ul[role="listbox"], ul[role="listbox"] li, [role="listbox"], [role="option"] {{
            background-color: {card_bg} !important; border-color: {border_c} !important; color: {text_c} !important;
        }}
        ul[role="listbox"] li:hover, li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {{ background-color: {input_bg} !important; }}
        [data-testid="stPopover"] > button, [data-testid="stPopoverButton"] {{
            background-color: {btn_sec_bg} !important; color: {btn_sec_txt} !important;
            border: 1px solid {border_c} !important; border-radius: 10px !important;
        }}
        [data-testid="stPopover"] > button *, [data-testid="stPopoverButton"] * {{
            color: {btn_sec_txt} !important; fill: {btn_sec_txt} !important;
        }}
        [data-testid="stExpander"], [data-testid="stExpander"] details,
        [data-testid="stExpander"] details > summary,
        [data-testid="stExpander"] details > div, [data-testid="stExpanderDetails"] {{
            background-color: {card_bg} !important; border-color: {border_c} !important;
            color: {text_c} !important; border-radius: 12px !important;
        }}
        [data-testid="stExpander"] summary *, [data-testid="stExpander"] summary svg {{
            color: {text_c} !important; fill: {text_c} !important;
        }}
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {input_bg} !important; border: 1px dashed {BRAND_TERRA} !important; color: {text_c} !important;
        }}
        [data-testid="stFileUploaderDropzone"] span, [data-testid="stFileUploaderDropzone"] small {{ color: {muted_c} !important; }}
        [data-testid="stFileUploaderDropzone"] button {{
            background-color: {btn_sec_bg} !important; color: {btn_sec_txt} !important; border: 1px solid {border_c} !important;
        }}
        [data-testid="stMetric"] {{
            display: block !important; visibility: visible !important;
            background-color: {card_bg} !important; border: 1px solid {border_c} !important;
            border-top: 3px solid {BRAND_TERRA} !important; border-radius: 14px !important; padding: 10px 14px !important;
        }}
        [data-testid="stMetricLabel"] p, [data-testid="stMetricLabel"] div {{ color: {muted_c} !important; }}
        [data-testid="stMetricValue"] div {{ color: {text_c} !important; font-size: 1.4rem !important; font-weight: 700 !important; }}
        [data-testid="stMetricDelta"] {{
            background-color: {delta_bg} !important; color: {delta_txt} !important; border-radius: 999px !important; padding: 2px 8px !important;
        }}
        [data-testid="stMetricDelta"] div, [data-testid="stMetricDelta"] svg {{ color: {delta_txt} !important; fill: {delta_txt} !important; }}
        /* === АКЦЕНТЫ В КОФЕЙНОЙ ПАЛИТРЕ (поверхности темы не трогаем) === */
        .sgtu-accent-line {{
            height: 4px; border-radius: 999px; margin: 2px 0 10px 0;
            background: linear-gradient(90deg, {BRAND_PEACH} 0%, {BRAND_TERRA} 45%, {BRAND_MOCHA} 100%);
            box-shadow: 0 2px 10px rgba(184, 122, 86, 0.35);
        }}
        .sgtu-pulse {{
            display: inline-block; width: 9px; height: 9px; border-radius: 50%;
            background: {ACCENT_RED}; margin-right: 7px; animation: sgtu-pulse 1.6s ease-out infinite;
        }}
        @keyframes sgtu-pulse {{
            0% {{ box-shadow: 0 0 0 0 rgba(168, 74, 50, 0.45); }}
            70% {{ box-shadow: 0 0 0 9px rgba(168, 74, 50, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(168, 74, 50, 0); }}
        }}
        .sgtu-chip {{
            background: {tag_bg}; border: 1px solid {border_c}; color: {text_c};
            padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap;
        }}
        .sgtu-chip-accent {{
            background: linear-gradient(135deg, {BRAND_PEACH} 0%, {BRAND_TERRA} 100%);
            color: #3A2C25; padding: 2px 11px; border-radius: 999px; font-size: 12px; font-weight: 800;
            white-space: nowrap; box-shadow: 0 2px 8px rgba(184, 122, 86, 0.30);
        }}
        .sgtu-strip {{
            background: {strip_bg}; border: 1px solid {border_c}; border-left: 4px solid {BRAND_TERRA};
            border-radius: 12px; padding: 8px 14px; font-size: 13.5px; color: {text_c};
            box-shadow: 0 3px 12px rgba(74, 59, 51, 0.10);
        }}
        .sgtu-strip-sep {{ color: {muted_c}; margin: 0 8px; }}
        .stButton > button[kind="primary"], [data-testid="stDownloadButton"] > button[kind="primary"] {{
            background: linear-gradient(135deg, {BRAND_PEACH} 0%, #F0B48C 100%) !important;
            border: 1px solid {BRAND_TERRA} !important; border-radius: 10px !important;
            color: #3A2C25 !important; font-weight: 700 !important;
            box-shadow: 0 4px 14px rgba(184, 122, 86, 0.28) !important;
        }}
        .stButton > button[kind="primary"] p, [data-testid="stDownloadButton"] > button[kind="primary"] p {{
            background: transparent !important; border: none !important; color: #3A2C25 !important; font-weight: 700 !important;
        }}
        .stButton > button[kind="primary"]:hover, [data-testid="stDownloadButton"] > button[kind="primary"]:hover {{
            background: linear-gradient(135deg, #FBDCC3 0%, {BRAND_PEACH} 100%) !important;
            box-shadow: 0 6px 18px rgba(184, 122, 86, 0.38) !important;
        }}
        .stButton > button[kind="secondary"], [data-testid="stDownloadButton"] > button[kind="secondary"] {{
            background-color: {btn_sec_bg} !important; color: {btn_sec_txt} !important;
            border: 1px solid {border_c} !important; border-radius: 10px !important;
        }}
        .stButton > button[kind="secondary"] p, [data-testid="stDownloadButton"] > button[kind="secondary"] p {{
            background: transparent !important; border: none !important; color: {btn_sec_txt} !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background: linear-gradient(135deg, {BRAND_PEACH} 0%, #EDAF85 100%) !important;
            color: #3A2C25 !important; border: 1px solid {BRAND_TERRA} !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] p {{ color: #3A2C25 !important; }}
        /* === базовые контейнеры, графики, вкладки === */
        .modebar-container, [data-testid="stElementToolbar"] {{ display: none !important; }}
        [data-testid="stVerticalBlock"] {{ gap: 0.55rem !important; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {card_bg} !important; border: 1px solid {border_c} !important;
            border-radius: 16px !important; padding: 10px 14px !important;
        }}
        [data-testid="stPlotlyChart"] {{ border-radius: 12px !important; overflow: hidden !important; }}
        [data-baseweb="radio"] > div:first-child {{ background-color: {input_bg} !important; border-color: {BRAND_MOCHA} !important; }}
        .stTabs [data-baseweb="tab-list"] {{ gap: 6px; flex-wrap: wrap; }}
        .stTabs [data-baseweb="tab"] {{
            background-color: {tab_bg} !important; color: {tab_txt} !important;
            border-radius: 10px 10px 0 0; padding: 8px 14px; border: 1px solid {border_c};
        }}
        .stTabs [aria-selected="true"] {{ border-bottom: 3px solid {tab_active} !important; color: {tab_active} !important; font-weight: 700; }}
        [data-testid="stSidebar"] .stButton {{ padding-right: 12px !important; margin-bottom: 2px !important; }}
        [data-testid="stSidebar"] .stButton > button {{
            justify-content: flex-start !important; text-align: left !important; padding: 10px 14px !important; border-radius: 12px !important;
            transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.2s ease, border-color 0.2s ease, box-shadow 0.22s ease !important;
            will-change: transform;
        }}
        [data-testid="stSidebar"] .stButton > button > div {{ justify-content: flex-start !important; width: 100% !important; }}
        [data-testid="stSidebar"] .stButton > button:hover {{
            transform: translateX(8px) !important; border-left: 4px solid {BRAND_TERRA} !important;
            box-shadow: 0 6px 16px rgba(42, 30, 24, 0.20) !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            transform: translateX(5px) !important;
            border-left: 4px solid {BRAND_DARK if not dark else BRAND_TERRA} !important;
            box-shadow: 0 4px 14px rgba(184, 122, 86, 0.26) !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{ transform: translateX(10px) !important; }}
        [data-testid="stMain"] .stButton > button {{ transition: transform 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important; }}
        [data-testid="stMain"] .stButton > button:hover {{ transform: translateY(-1px) !important; box-shadow: 0 5px 14px rgba(42, 30, 24, 0.14) !important; }}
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


def _build_enriched_menu(caf_df, adj_df, advice, student) -> Tuple[List[dict], str]:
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
        items.append({**base, "stock": stock, "rating": rating, "rating_cnt": r_cnt, "disc_pct": disc_pct,
                      "final_price": final_price, "queue_min": queue_min, "total_min": total_min,
                      "week_sales": week_pop.get(name, 0), "month_sales": month_pop.get(name, 0),
                      "is_fav": name in favs, "is_day_dish": name == dish_of_day,
                      "is_top_week": name in top_week_names, "is_top_month": name in top_month_names})
    return items, dish_of_day


def _render_pairs_schedule_block(current_time: str) -> None:
    st.subheader("Расписание пар СГТУ и окон нагрузки (08:00–19:30)")
    st.info(f"Сейчас ({current_time}): {get_current_pair_status(current_time)}")
    df_pairs = pd.DataFrame([
        {"Пара": p["pair"], "Время пары": f"{p['start']} – {p['end']}", "Перемена": p["break"],
         "Загруженность": p["load"], "Рекомендация": p["advice"]} for p in PAIRS_SCHEDULE
    ])
    _render_table(df_pairs)


def _render_campus_buildings_charts(slots_df: pd.DataFrame, bld_df: pd.DataFrame) -> None:
    dark = _is_dark()
    c1, c2 = st.columns(2)
    with c1:
        low_c = "#6D5649" if dark else "#D9C3B0"
        mid_c = "#D89A72" if dark else BRAND_PEACH
        colors = [ACCENT_RED if "ПИК" in s else (low_c if p <= 25 else mid_c)
                  for s, p in zip(slots_df["Этап учебного дня"], slots_df["Загрузка (%)"])]
        line_colors = ["#D9725B" if "ПИК" in s else (BRAND_MOCHA if p <= 25 else BRAND_TERRA)
                       for s, p in zip(slots_df["Этап учебного дня"], slots_df["Загрузка (%)"])]
        fig_s = go.Figure(go.Bar(
            x=slots_df["Временной слот"], y=slots_df["Всего (чел.)"],
            marker=dict(color=colors, line=dict(color=line_colors, width=1.2)),
            text=[f"<b>{int(v)}</b><br>({int(round(p))}%)" for v, p in zip(slots_df["Всего (чел.)"], slots_df["Загрузка (%)"])],
            textposition="outside", hovertemplate="<b>%{x}</b><br>Поток: %{y} чел.<extra></extra>"))
        fig_s.update_layout(title="Поток 8 корпусов по времени (08:00–19:30)")
        fig_s.update_yaxes(title="Человек за слот", range=[0, int(slots_df["Всего (чел.)"].max() * 1.24)])
        _render_static_chart(fig_s, 350)
    with c2:
        bld_sorted = bld_df.sort_values("Пик после 3-й пары", ascending=True)
        n_b = len(bld_sorted)
        coffee_ramp = (["#5C473C", "#6E5446", "#816250", "#96705A", "#AC7F64", "#C39172", "#DCA887", "#F8CBAD"] if dark
                       else ["#E8D5C4", "#DFC2AA", "#D4AE90", "#C89A78", "#BC8561", "#A86E4B", "#8D593C", "#6E432C"])
        bar_cols = [coffee_ramp[min(len(coffee_ramp) - 1, int(i * len(coffee_ramp) / max(1, n_b)))] for i in range(n_b)]
        fig_b = go.Figure(go.Bar(
            y=bld_sorted["Кратко"], x=bld_sorted["Пик после 3-й пары"], orientation="h",
            marker=dict(color=bar_cols, line=dict(color=BRAND_TERRA, width=0.8)),
            text=[f"<b>{v} чел.</b> ({s}%)" for v, s in zip(bld_sorted["Пик после 3-й пары"], bld_sorted["Доля в пике (%)"])],
            textposition="outside", hovertemplate="<b>%{y}</b><br>Пик после 3-й пары: %{x} чел.<extra></extra>"))
        fig_b.update_layout(title="Вклад 8 корпусов в пик (13:00–13:40)")
        fig_b.update_xaxes(title="Человек в пик", range=[0, int(bld_sorted["Пик после 3-й пары"].max() * 1.36)])
        _render_static_chart(fig_b, 350)


def _render_student_login(current_time: str, peak_str: str) -> Optional[dict]:
    students = st.session_state.students_db
    if st.session_state.logged_zachetka == "GUEST":
        if "guest_student" not in st.session_state:
            st.session_state.guest_student = {
                "zachetka": "ГОСТЬ", "fio": "Гостевой просмотр", "building": "Главный", "group": "Без авторизации",
                "benefit": "Гость (без льгот)", "campus_score": 60, "bonuses": 0, "offpeak_visits": 0,
                "favorites": [], "last_reason": "Войдите по зачётке для начисления баллов «Пряник»"}
        return st.session_state.guest_student
    if st.session_state.logged_zachetka:
        for s in students:
            if s["zachetka"] == st.session_state.logged_zachetka:
                return s
        st.session_state.logged_zachetka = None
    _render_carrot_stick_banner(current_time, peak_str, compact=False)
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
                    students.append({"zachetka": zc, "fio": new_fio.strip(), "building": new_bld,
                                     "group": new_grp.strip() or "Б-ИФСТ-11", "benefit": new_ben,
                                     "campus_score": 60, "bonuses": 50, "offpeak_visits": 0,
                                     "favorites": ["Борщ"], "last_reason": "Базовый старт: 60 баллов (система «Кнут и пряник»)"})
                    st.session_state.logged_zachetka = zc
                    _notify(f"Зачётка № {zc} ({new_bld}) зарегистрирована")
                    st.rerun()
    with st.expander("Список действующих зачёток по корпусам"):
        _render_table(pd.DataFrame([
            {"Зачётка": s["zachetka"], "ФИО": s["fio"], "Корпус": s["building"], "Группа": s["group"],
             "Балл": s["campus_score"], "Бонусы": s["bonuses"]} for s in students]))
    return None


def _render_dish_details(item: dict, extra_badges_html: str = "") -> None:
    st.markdown(f"**Состав:** {_highlight_ingredients_html(item['ingredients'], item['allergens'])}")
    if extra_badges_html:
        st.markdown(f"<div style='display:flex;gap:5px;flex-wrap:wrap;'>{extra_badges_html}</div>", unsafe_allow_html=True)
    st.caption(f"Готовка {item['prep_min']} мин + очередь {item['queue_min']:.0f} мин · "
               f"БЖУ: {item['protein']}/{item['fat']}/{item['carbs']} · "
               f"Продажи: {item['week_sales']} за неделю / {item['month_sales']} за месяц")


def _render_dish_card(item: dict, stu: dict, key_prefix: str, is_guest: bool = False, host=None) -> None:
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
        price_html = (f'<span style="text-decoration:line-through;color:{meta_col};font-size:12px;margin-right:5px;">{item["base_price"]} ₽</span>'
                      f'<span style="color:{price_col};font-size:17px;font-weight:800;">{item["final_price"]} ₽</span>')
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
                        st.session_state.cart.append({
                            "name": item["name"], "location": item["location"], "price": item["final_price"],
                            "kcal": item["kcal"], "protein": item["protein"], "fat": item["fat"],
                            "carbs": item["carbs"], "prep_min": item["total_min"], "removed": [], "addons": []})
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
    for i in range(0, len(items), 2):
        row_cols = st.columns(2)
        for col, item in zip(row_cols, items[i:i + 2]):
            _render_dish_card(item, stu, key_prefix, is_guest=is_guest, host=col.container(border=True))


def _render_student_header(stu: dict, tier_info: dict, is_guest: bool) -> None:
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
    valid_st_tabs = ["menu", "schedule", "assistant"] if is_guest else ["menu", "favorites", "builder", "schedule", "assistant"]
    active_tab = st.session_state.get("active_student_tab", "menu")
    if active_tab not in valid_st_tabs:
        active_tab = "menu"
        st.session_state.active_student_tab = "menu"
    _render_student_header(stu, tier_info, is_guest)
    if active_tab == "menu":
        _render_carrot_stick_banner(current_time, peak_str, compact=True)
        _render_status_strip(current_time, advice, is_guest)
        if not is_guest and advice["is_peak"]:
            st.warning(f"**Пик после 3-й пары ({current_time}, очередь ~{advice['wait_stol']} мин).** "
                       f"Оформите предзаказ в разделе «Заказ» до 13:00 (+5 Б) или на 13:50+ (+6 Б) со скидкой {tier_info['offpeak_discount_pct']}%.")
        elif not is_guest and advice["is_happy_hour"]:
            st.success(f"**Счастливый час ({current_time}):** скидка **{advice['discount_now']}%** на готовые блюда и **+6 Б** по системе «Кнут и пряник».")
        f1, f2, f3, f4, f5 = st.columns([2.2, 1.1, 1.2, 1.3, 0.6])
        search_q = f1.text_input("Поиск по названию или составу:", placeholder="курица, борщ, гречка, сыр...")
        cat_filter = f2.selectbox("Категория:", ["Все", "Горячее", "Супы", "Салаты", "Закуски", "Напитки", "Выпечка"])
        avail_filter = f3.selectbox("Наличие:", ["Все (нет в наличии внизу)", "Только в наличии", "Быстро (до 6 мин)"])
        sort_options = (["По умолчанию (Товар дня -> Популярные)", "Популярные за неделю", "Популярные за месяц", "Высокий рейтинг", "Сначала дешевле", "Меньше калорий"] if is_guest
                        else ["По умолчанию (Избранное -> Товар дня -> Популярные)", "Популярные за неделю", "Популярные за месяц", "Высокий рейтинг", "Сначала дешевле", "Меньше калорий"])
        sort_mode = f4.selectbox("Сортировка:", sort_options)
        with f5.popover("Фильтры"):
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
                    sel_addons = st.multiselect("Добавить в блюдо:", list(chosen["addons"].keys()),
                                                format_func=lambda a: f"{a} (+{chosen['addons'][a][0]} ₽, +{chosen['addons'][a][1]} ккал)",
                                                placeholder="Выберите добавки...")
                    add_p = sum(chosen["addons"][a][0] for a in sel_addons)
                    add_k = sum(chosen["addons"][a][1] for a in sel_addons)
                    add_pr = sum(chosen["addons"][a][2] for a in sel_addons)
                    add_f = sum(chosen["addons"][a][3] for a in sel_addons)
                    add_c = sum(chosen["addons"][a][4] for a in sel_addons)
                    st.info(f"**Итог:** **{chosen['final_price'] + add_p} ₽** · Калорийность: **{chosen['kcal'] + add_k} ккал** · ~**{chosen['total_min'] + (1 if sel_addons else 0)} мин**")
                    if st.button("Добавить в корзину", type="primary", use_container_width=True):
                        st.session_state.cart.append({
                            "name": chosen["name"], "location": chosen["location"],
                            "price": chosen["final_price"] + add_p, "kcal": chosen["kcal"] + add_k,
                            "protein": chosen["protein"] + add_pr, "fat": chosen["fat"] + add_f,
                            "carbs": chosen["carbs"] + add_c, "prep_min": chosen["total_min"] + (1 if sel_addons else 0),
                            "removed": rem_opts, "addons": sel_addons})
                        _notify(f"«{chosen['name']}» добавлено в корзину")
                        st.rerun()
        with c_cart:
            with st.container(border=True):
                st.subheader("Корзина и оплата по зачётке")
                if st.button("Комбо дня в 1 клик (Суп + Горячее)", key="btn_quick_combo", use_container_width=True):
                    soup = next((m for m in menu_items if m["location"] == "Столовая" and m["category"] == "Супы" and m["stock"] > 0), None)
                    hot = next((m for m in menu_items if m["location"] == "Столовая" and m["category"] == "Горячее" and m["stock"] > 0), None)
                    picked = [m for m in (soup, hot) if m is not None]
                    if not picked:
                        st.warning("Позиции для комбо дня сейчас закончились.")
                    else:
                        for pick in picked:
                            st.session_state.cart.append({
                                "name": pick["name"], "location": pick["location"], "price": pick["final_price"],
                                "kcal": pick["kcal"], "protein": pick["protein"], "fat": pick["fat"],
                                "carbs": pick["carbs"], "prep_min": pick["total_min"], "removed": [], "addons": []})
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
                    pickup_slot = st.selectbox("Окно получения заказа:", [
                        f"Сейчас ({current_time}, ~{max_wait} мин)",
                        "Предзаказ до 13:00 (+5 Б «Пряник»)",
                        "Предзаказ до 3-й пары: 11:15 (+5 Б «Пряник»)",
                        "Предзаказ после 4-й пары: 14:05 (скидка, +6 Б «Пряник»)"])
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
                        st.session_state.orders_history.insert(0, {"Заказ": order_num, "Зачётка": stu["zachetka"], "Корпус": stu["building"], "Получение": pickup_slot, "Оплачено (₽)": to_pay, "Пряник": f"+{score_add} Б"})
                        st.session_state.carrot_stick_log.insert(0, {"Время": current_time, "Зачётка": stu["zachetka"], "Корпус": stu["building"], "Студент": stu["fio"], "Событие": f"{event_lbl} ({order_num})", "Баллы": f"+{score_add} Б"})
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


def render_admin_view(caf_df: pd.DataFrame, adj_df: pd.DataFrame, map_df: pd.DataFrame, _current_time: str) -> None:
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
        hm_scale = (["#231C19", "#4A362C", "#855A42", "#C78B65", "#F8CBAD"] if dark else ["#FAF5EF", "#F8DFC9", "#E5B08B", "#B87A56", "#5E3C2B"])
        svc_scale = (["#231C19", "#5B3B2E", "#964E38", "#D9755A"] if dark else ["#FAF5EF", "#F8CBAD", "#D4845E", "#9C3F2B"])
        all_tx = pd.concat([caf_df.drop(columns=["service_minutes"], errors="ignore"), adj_df], ignore_index=True)
        with st.container(border=True):
            st.subheader("Загруженность столовой и кафе по часам")
            metric = st.radio("Показатель (в среднем за рабочий день):", ["Чеки/час", "Позиции/час"], horizontal=True, key="adm_hm_metric")
            heatmaps = compute_heatmaps(all_tx, metric)
            hm_cols = st.columns(len(heatmaps))
            for col, (loc, piv) in zip(hm_cols, heatmaps.items()):
                with col:
                    fig = px.imshow(piv, text_auto=".1f", color_continuous_scale=hm_scale, aspect="auto", labels=dict(x="Час", y="", color=metric))
                    fig.update_layout(title=loc)
                    _render_static_chart(fig, 285)
            with st.expander("Среднее время ожидания в столовой по часам (мин)", expanded=False):
                hm_svc = compute_service_heatmap(caf_df)
                fig_svc = px.imshow(hm_svc, text_auto=".1f", color_continuous_scale=svc_scale, aspect="auto", labels=dict(x="Час", y="", color="Мин."))
                fig_svc.update_layout(title="Время обслуживания в столовой (мин)")
                _render_static_chart(fig_svc, 250)
        with st.container(border=True):
            st.subheader("Сравнение потоков и эффект перелива (шаг 5 мин)")
            sdf = sp["series_df"]
            fig_lag = go.Figure()
            stol_line_c = BRAND_PEACH if dark else BRAND_TERRA
            stol_fill_c = "rgba(248, 203, 173, 0.16)" if dark else "rgba(184, 122, 86, 0.16)"
            cafe_line_c = "#C9A58C" if dark else BRAND_MOCHA
            fig_lag.add_trace(go.Scatter(x=sdf["minute"], y=sdf["Столовая"], name="Столовая", mode="lines", fill="tozeroy", fillcolor=stol_fill_c,
                                         line=dict(color=stol_line_c, width=3.5, shape="spline", smoothing=0.85),
                                         hovertemplate="Столовая · %{y:.1f} чек/5 мин<extra></extra>"))
            colors = [cafe_line_c, "#A08C80" if dark else "#7D685C", BRAND_DARK]
            for idx, loc in enumerate(sp["cafe_locs"]):
                fig_lag.add_trace(go.Scatter(x=sdf["minute"], y=sdf[loc], name=loc, mode="lines",
                                             line=dict(color=colors[idx % len(colors)], width=2.6, shape="spline", smoothing=0.85),
                                             hovertemplate=f"{loc} · %{{y:.1f}} чек/5 мин<extra></extra>"))
            fig_lag.add_vline(x=sp["peak_stol_min"], line_dash="dash", line_width=1.6, line_color=stol_line_c,
                              annotation_text=f"Пик столовой: {sp['peak_stol_str']}", annotation_position="top left")
            fig_lag.add_vline(x=sp["peak_cafes_min"], line_dash="dash", line_width=1.6, line_color=cafe_line_c,
                              annotation_text=f"Пик кафе: {sp['peak_cafes_str']}", annotation_position="bottom right")
            _apply_time_xaxis(fig_lag)
            fig_lag.update_yaxes(title="Среднее чеков / 5 мин")
            _render_static_chart(fig_lag, 340)
            st.warning(f"**Вывод по данным:** пик столовой приходится на **{sp['peak_stol_str']}**, после чего волна спроса переходит в соседние кафе с лагом **+{sp['best_lag_all']} мин** (корреляция **r = {sp['best_r_all']:.3f}**).")
        c1, c2 = st.columns([1.2, 1])
        with c1:
            with st.container(border=True):
                st.subheader("Кросс-корреляция (Столовая -> Кафе)")
                cc_line = BRAND_PEACH if dark else BRAND_TERRA
                cc_fill = "rgba(248, 203, 173, 0.18)" if dark else "rgba(184, 122, 86, 0.20)"
                cdf = sp["corr_df"]
                fig_cc = go.Figure(go.Scatter(x=cdf["Лаг (мин)"], y=cdf["Корреляция"], mode="lines", fill="tozeroy", fillcolor=cc_fill,
                                              line=dict(color=cc_line, width=3, shape="spline", smoothing=0.8),
                                              hovertemplate="Лаг %{x:+d} мин · r = %{y:.3f}<extra></extra>"))
                fig_cc.add_vline(x=sp["best_lag_all"], line_dash="dot", line_width=1.8, line_color=ACCENT_RED,
                                 annotation_text=f"Максимум: +{sp['best_lag_all']} мин", annotation_position="top right")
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
                    sub_ramp = (["#755746", "#9E7259", "#C99270", "#F8CBAD"] if dark else ["#E2BFA2", "#CE9670", "#B0714B", "#7A4930"])
                    bar_c = [sub_ramp[min(len(sub_ramp) - 1, i)] for i in range(len(top_sub))]
                    fig_top = go.Figure(go.Bar(
                        y=top_sub["Аналог в кафе"] + " <- " + top_sub["Блюдо столовой"], x=top_sub["Ушло в кафе (аналог)"], orientation="h",
                        marker=dict(color=bar_c, line=dict(color=BRAND_TERRA, width=0.9)),
                        text=[f"<b>{int(q)} порц.</b> (r={r:.2f}, {int(lg):+d} мин)" for q, r, lg in zip(
                            top_sub["Ушло в кафе (аналог)"], top_sub["Корр. с загрузкой столовой"], top_sub["Лаг от нагрузки (мин)"])],
                        textposition="outside", hovertemplate="<b>%{y}</b><br>Ушло в кафе: %{x} порц.<extra></extra>"))
                    fig_top.update_layout(title="Топ блюд-заместителей (переток и корреляция)")
                    fig_top.update_xaxes(title="Продано в кафе (порций)", range=[0, max_x * 1.52])
                    _render_static_chart(fig_top, 330)
                with c2:
                    fig_pr = go.Figure()
                    fig_pr.add_trace(go.Bar(name="Столовая (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Цена столовая (₽)"],
                                            marker=dict(color=BRAND_PEACH, line=dict(color=BRAND_TERRA, width=1.2)),
                                            text=[f"{int(p)} ₽" for p in sub_df["Цена столовая (₽)"]], textposition="outside"))
                    fig_pr.add_trace(go.Bar(name="Аналог в кафе (₽)", x=sub_df["Блюдо столовой"], y=sub_df["Цена кафе (₽)"],
                                            marker=dict(color=BRAND_MOCHA if not dark else "#9E7761", line=dict(color=BRAND_DARK, width=1)),
                                            text=[f"{int(p)} ₽" for p in sub_df["Цена кафе (₽)"]], textposition="outside"))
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
            t_dow = t1.selectbox("День недели", list(DOW_LABELS.keys()), format_func=lambda d: DOW_LABELS[d], index=3, key="rule_test_dow")
            t_time = t2.select_slider("Время", options=["11:15", "12:30", "12:50", "13:15", "14:15", "15:00"], value="12:50", key="rule_test_time")
            t_sw = t3.slider("Очередь столовой (мин)", 1.0, 12.0, 6.5, 0.5, key="rule_test_sw")
            t_cw = t4.slider("Очередь кафе (мин)", 1.0, 10.0, 2.5, 0.5, key="rule_test_cw")
            t_st = t5.slider("Остаток порций", 0, 30, 14, 1, key="rule_test_st")
            res = evaluate_balancing_rule(t_dow, t_time, t_sw, t_cw, t_st)
            msg = (f"**Сработало правило: {res['rule']}**\n\n"
                   f"- **Управляющему:** {res['manager']}\n"
                   f"- **Студенту:** {res['student']}\n"
                   f"- **Ожидаемый эффект:** {res['effect']}")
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
            st.download_button("Скачать таблицу правил (CSV)",
                               data=rules_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
                               file_name="pravila_razgruzki_sgtu.csv", mime="text/csv", type="primary")


# ==========================================
# 6. ТОЧКА ВХОДА
# ==========================================
def main() -> None:
    ensure_light_theme_config()
    st.set_page_config(page_title="СГТУ | Умный фуд-хаб", layout="wide", initial_sidebar_state="expanded")
    _init_app_state()
    _apply_theme_css()
    for _msg in st.session_state.pop("pending_toasts", []):
        st.toast(_msg)
    st.markdown("<div class='sgtu-accent-line'></div>", unsafe_allow_html=True)
    active_role = _render_role_switcher_cards()
    with st.sidebar:
        st.markdown("## Умный фуд-хаб · СГТУ")
        st.divider()
        if active_role == "student":
            logged = st.session_state.get("logged_zachetka")
            if logged == "GUEST":
                render_sidebar_nav([("menu", "Меню"), ("schedule", "Расписание и корпуса"), ("assistant", "Вопросы по меню")], "active_student_tab")
            elif logged:
                cur_stu = next((s for s in st.session_state.students_db if s["zachetka"] == logged), None)
                fav_cnt = len(cur_stu["favorites"]) if cur_stu else 0
                cart_cnt = len(st.session_state.cart)
                render_sidebar_nav([("menu", "Меню"), ("favorites", f"Избранное ({fav_cnt})"), ("builder", f"Заказ ({cart_cnt})"),
                                    ("schedule", "Расписание и корпуса"), ("assistant", "Вопросы по меню")], "active_student_tab")
            else:
                st.caption("Боковые вкладки открывают гостевой режим:")
                if st.button("Меню (гость)", key="side_guest_menu", use_container_width=True):
                    st.session_state.logged_zachetka = "GUEST"
                    st.session_state.active_student_tab = "menu"
                    st.rerun()
                if st.button("Расписание и корпуса (гость)", key="side_guest_schedule", use_container_width=True):
                    st.session_state.logged_zachetka = "GUEST"
                    st.session_state.active_student_tab = "schedule"
                    st.rerun()
                if st.button("Вопросы по меню (гость)", key="side_guest_assistant", use_container_width=True):
                    st.session_state.logged_zachetka = "GUEST"
                    st.session_state.active_student_tab = "assistant"
                    st.rerun()
            _render_rules_expander()
        else:
            render_sidebar_nav([("lag", "Нагрузка точек"), ("sub", "Топ блюд-заместителей"), ("rules", "Рекомендации для управляющего")], "active_admin_tab")
        st.divider()
        demo_times = ["08:30", "11:20", "12:30", "12:50", "13:15", "14:15", "15:30", "17:15", "18:30"]
        current_time = st.select_slider("Демо-время кампуса (до 19:30):", options=demo_times, value="13:15")
        st.divider()
        with st.expander("Загрузить таблицы данных (CSV)", expanded=False):
            f_caf = st.file_uploader("Транзакции столовой", type=["csv"])
            f_adj = st.file_uploader("Транзакции соседних кафе", type=["csv"])
            f_map = st.file_uploader("Соответствие блюд меню", type=["csv"])
    caf_df, adj_df, map_df, _src_label = load_all_datasets(
        f_caf.getvalue() if f_caf else None,
        f_adj.getvalue() if f_adj else None,
        f_map.getvalue() if f_map else None,
    )
    if active_role == "student":
        render_student_view(caf_df, adj_df, current_time)
    else:
        render_admin_view(caf_df, adj_df, map_df, current_time)


if __name__ == "__main__":
    main()
