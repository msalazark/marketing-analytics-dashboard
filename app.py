"""
Marketing Analytics Dashboard — Real-Time
Auto-refresh nativo con meta-refresh + session_state.
Sistema de colores semántico y cohesivo.
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time, sys, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
sys.path.insert(0, BASE_DIR)

st.set_page_config(
    page_title="Marketing Analytics · Live",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Auto-refresh sin dependencias externas ───────────────────────────────────
import threading

if "refresh_count" not in st.session_state:
    st.session_state.refresh_count = 0
refresh_count = st.session_state.refresh_count

# ── Sistema de colores semántico ──────────────────────────────────────────────
# Regla: el color codifica SIGNIFICADO, no identidad arbitraria
# Verde  = bueno / en objetivo
# Rojo   = malo / fuera de objetivo
# Azul   = neutro / informativo
# Naranja = advertencia
# Gris   = fondo / estructural

C = {
    # Semánticos
    "ok":      "#48bb78",   # verde — métrica en objetivo
    "warn":    "#f6ad55",   # naranja — cerca del límite
    "bad":     "#fc8181",   # rojo — fuera de objetivo
    "info":    "#63b3ed",   # azul claro — dato neutro
    "neutral": "#a0aec0",   # gris — secundario

    # Canales — colores de marca reales
    "Google Ads":   "#4285F4",
    "Meta Ads":     "#0668E1",
    "Email":        "#48bb78",   # verde = canal orgánico/bajo costo
    "SEO Orgánico": "#34A853",
    "Display":      "#f6ad55",
    "TikTok Ads":   "#69C9D0",

    # Fondo
    "bg":      "#0f1117",
    "surface": "#1a1d27",
    "border":  "#2d3748",
    "text":    "#e2e8f0",
    "muted":   "#718096",
}

ROAS_OBJ = 3.0
CPA_OBJ  = 45.0

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
[data-testid="stAppViewContainer"] {{ background:{C['bg']}; }}
[data-testid="stSidebar"] {{ background:{C['surface']}; border-right:1px solid {C['border']}; }}

/* Resetear colores de texto de Streamlit */
p, label, div, span, h1, h2, h3 {{ color:{C['text']} !important; }}

.kpi {{
    background:{C['surface']}; border:1px solid {C['border']};
    border-radius:10px; padding:16px 18px;
    border-top:3px solid var(--top-color);
}}
.kpi-label {{ font-size:11px; color:{C['muted']}; text-transform:uppercase;
               letter-spacing:.08em; margin-bottom:4px; }}
.kpi-value {{ font-size:26px; font-weight:700; color:{C['text']}; line-height:1.1; }}
.kpi-delta {{ font-size:12px; margin-top:4px; }}

/* El borde superior codifica el estado semántico */
.kpi-ok   {{ --top-color:{C['ok']}; }}
.kpi-warn {{ --top-color:{C['warn']}; }}
.kpi-bad  {{ --top-color:{C['bad']}; }}
.kpi-info {{ --top-color:{C['info']}; }}

.live-dot {{ display:inline-block; width:8px; height:8px; background:{C['ok']};
             border-radius:50%; animation:blink 1.4s infinite;
             margin-right:5px; vertical-align:middle; }}
@keyframes blink {{ 0%,100%{{opacity:1}} 50%{{opacity:.3}} }}

.alert-bad  {{ background:rgba(252,129,129,.07); border:1px solid rgba(252,129,129,.3);
               border-radius:8px; padding:9px 13px; margin-bottom:6px; }}
.alert-warn {{ background:rgba(246,173,85,.07);  border:1px solid rgba(246,173,85,.3);
               border-radius:8px; padding:9px 13px; margin-bottom:6px; }}
.alert-ok   {{ background:rgba(72,187,120,.07);  border:1px solid rgba(72,187,120,.3);
               border-radius:8px; padding:9px 13px; }}

/* Tabla oscura */
thead th {{ background:{C['surface']} !important; color:{C['muted']} !important;
             font-size:11px !important; text-transform:uppercase; }}
</style>
""", unsafe_allow_html=True)

# ── Cargar datos ──────────────────────────────────────────────────────────────
LIVE_CSV = os.path.join(BASE_DIR, "data", "live_feed.csv")

@st.cache_data(ttl=4)   # cache corto — el autorefresh fuerza el rerun
def load_data():
    os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)

    if os.path.exists(LIVE_CSV):
        df = pd.read_csv(LIVE_CSV, parse_dates=["timestamp"])
        df["fecha"]   = df["timestamp"].dt.normalize()
        df["minuto"]  = df["timestamp"].dt.floor("1min")
        df["hora"]    = df["timestamp"].dt.floor("1h")
        return df, True

    # Fallback: datos sintéticos
    from data.generate import generate_campaign_data
    df = generate_campaign_data(90)
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df, False

df_all, is_live = load_data()
last_update = datetime.now().strftime("%H:%M:%S")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"### ⚙️ Filtros")
    canales_disponibles = sorted(df_all["canal"].unique().tolist())
    canales_sel = st.multiselect("Canales", canales_disponibles, default=canales_disponibles)

    dispositivos_sel = st.multiselect(
        "Dispositivos", ["Mobile","Desktop","Tablet"], default=["Mobile","Desktop","Tablet"])

    if is_live:
        ventana_min = st.slider("Ventana de tiempo (minutos)", 5, 120, 30, step=5)
        # Calcular rango dinámico
        t_max  = df_all["timestamp"].max() if "timestamp" in df_all.columns else pd.Timestamp.now()
        t_min  = t_max - pd.Timedelta(minutes=ventana_min)
        rango  = [t_min.date(), t_max.date()]
        # Filtrar df_all para solo mostrar la ventana seleccionada
        df_all = df_all[df_all["timestamp"] >= t_min] if "timestamp" in df_all.columns else df_all
        st.caption(f"Mostrando desde {t_min.strftime('%H:%M:%S')}")
    else:
        fecha_min = df_all["fecha"].min().date()
        fecha_max = df_all["fecha"].max().date()
        rango = st.date_input("Rango de fechas", value=[fecha_min, fecha_max])

    st.markdown("---")
    st.markdown("### 🎯 Objetivos")
    roas_obj = st.number_input("ROAS objetivo", value=ROAS_OBJ, step=0.1, format="%.1f")
    cpa_obj  = st.number_input("CPA objetivo (S/.)", value=CPA_OBJ, step=1.0, format="%.0f")

    st.markdown("---")
    if is_live:
        mtime = datetime.fromtimestamp(os.path.getmtime(LIVE_CSV)).strftime("%H:%M:%S")
        st.markdown(
            f'<span class="live-dot"></span>'
            f'<span style="color:{C["ok"]};font-size:12px">LIVE · archivo: {mtime}</span><br>'
            f'<span style="color:{C["ok"]};font-size:12px">dashboard: {last_update}</span>',
            unsafe_allow_html=True)
        st.caption(f"Refresh #{refresh_count}")
    else:
        st.markdown(f'<span style="color:{C["muted"]};font-size:12px">Modo simulado · {last_update}</span>',
                    unsafe_allow_html=True)

# ── Filtrar ───────────────────────────────────────────────────────────────────
f0 = pd.to_datetime(rango[0])
f1 = pd.to_datetime(rango[-1])

df = df_all[
    df_all["canal"].isin(canales_sel) &
    df_all["dispositivo"].isin(dispositivos_sel) &
    (df_all["fecha"] >= f0) & (df_all["fecha"] <= f1)
].copy()

n_dias = (f1 - f0).days + 1
df_prev = df_all[
    df_all["canal"].isin(canales_sel) &
    df_all["dispositivo"].isin(dispositivos_sel) &
    (df_all["fecha"] >= f0 - timedelta(days=n_dias)) &
    (df_all["fecha"] < f0)
].copy()

def sdiv(a, b): return a / b if b else 0
def dpct(c, p): return (c - p) / p * 100 if p else 0

def delta_html(pct, inverse=False):
    """inverse=True: bajar es bueno (CPA, inversión)"""
    bueno = (pct >= 0) if not inverse else (pct <= 0)
    color = C["ok"] if bueno else C["bad"]
    arrow = "▲" if pct >= 0 else "▼"
    return (f'<span style="color:{color}">{arrow} {abs(pct):.1f}%</span>'
            f'<span style="color:{C["muted"]};font-size:10px"> vs período ant.</span>')

def kpi_class(value, threshold, inverse=False):
    """Devuelve clase CSS según si la métrica está en objetivo."""
    ok = value >= threshold if not inverse else value <= threshold
    return "kpi-ok" if ok else "kpi-bad"

# ── Métricas ──────────────────────────────────────────────────────────────────
m_ing  = df["ingresos_soles"].sum()
m_inv  = df["costo_soles"].sum()
m_roas = sdiv(m_ing, m_inv)
m_conv = df["conversiones"].sum()
m_ctr  = sdiv(df["clics"].sum(), df["impresiones"].sum()) * 100
m_cpa  = sdiv(m_inv, m_conv)

p_ing  = df_prev["ingresos_soles"].sum()
p_inv  = df_prev["costo_soles"].sum()
p_roas = sdiv(p_ing, p_inv)
p_conv = df_prev["conversiones"].sum()
p_ctr  = sdiv(df_prev["clics"].sum(), df_prev["impresiones"].sum()) * 100
p_cpa  = sdiv(p_inv, p_conv)

# ── Header ────────────────────────────────────────────────────────────────────
hc1, hc2 = st.columns([3, 1])
with hc1:
    badge = (f'<span style="background:{C["ok"]};color:#000;font-size:10px;font-weight:700;'
             f'padding:2px 8px;border-radius:99px;margin-left:10px">● LIVE</span>'
             if is_live else
             f'<span style="background:{C["border"]};color:{C["muted"]};font-size:10px;'
             f'padding:2px 8px;border-radius:99px;margin-left:10px">SIMULADO</span>')
    st.markdown(
        f'<h1 style="font-size:21px;margin:0;color:{C["text"]}">'
        f'📊 Marketing Analytics {badge}'
        f'<span style="font-size:12px;color:{C["muted"]};font-weight:400;margin-left:12px">'
        f'{rango[0]} → {rango[-1]}</span></h1>', unsafe_allow_html=True)
with hc2:
    if is_live:
        st.markdown(
            f'<div style="text-align:right;padding-top:10px">'
            f'<span class="live-dot"></span>'
            f'<span style="color:{C["ok"]};font-size:12px">{last_update} · #{refresh_count}</span>'
            f'</div>', unsafe_allow_html=True)

st.markdown("---")

# ── KPI Cards ─────────────────────────────────────────────────────────────────
# Borde superior = estado semántico (verde/rojo/azul)
# Todos los valores en la misma escala visual
kpis = [
    # label, value_str, delta_pct, inverse, clase_estado
    ("Ingresos",     f"S/. {m_ing:,.0f}",  dpct(m_ing, p_ing),   False, "kpi-info"),
    ("Inversión",    f"S/. {m_inv:,.0f}",  dpct(m_inv, p_inv),   True,  "kpi-info"),
    ("ROAS",         f"{m_roas:.2f}×",     dpct(m_roas, p_roas), False, kpi_class(m_roas, roas_obj)),
    ("Conversiones", f"{int(m_conv):,}",   dpct(m_conv, p_conv), False, "kpi-info"),
    ("CTR",          f"{m_ctr:.2f}%",      dpct(m_ctr, p_ctr),   False, "kpi-info"),
    ("CPA",          f"S/. {m_cpa:.1f}",   dpct(m_cpa, p_cpa),   True,  kpi_class(m_cpa, cpa_obj, inverse=True)),
]
for col, (label, val, pct, inv, cls) in zip(st.columns(6), kpis):
    with col:
        st.markdown(
            f'<div class="kpi {cls}">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{val}</div>'
            f'<div class="kpi-delta">{delta_html(pct, inv)}</div>'
            f'</div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Alertas ───────────────────────────────────────────────────────────────────
by_canal = df.groupby("canal").agg(
    ingresos=("ingresos_soles","sum"), costo=("costo_soles","sum"),
    conversiones=("conversiones","sum"), clics=("clics","sum"),
    impresiones=("impresiones","sum"),
).reset_index()
by_canal["roas"] = (by_canal["ingresos"] / by_canal["costo"].replace(0,np.nan)).fillna(0).round(2)
by_canal["cpa"]  = (by_canal["costo"] / by_canal["conversiones"].replace(0,np.nan)).fillna(0).round(1)
by_canal["ctr"]  = (by_canal["clics"] / by_canal["impresiones"] * 100).round(3)
by_canal["pct"]  = (by_canal["ingresos"] / by_canal["ingresos"].sum() * 100).round(1)

alerts = []
for _, r in by_canal.iterrows():
    if r["costo"] > 0:
        if r["roas"] < roas_obj * 0.6:
            alerts.append(("bad",  f"🚨 <b>{r['canal']}</b> — ROAS {r['roas']:.1f}× muy bajo (obj {roas_obj}×). Redistribuir presupuesto."))
        elif r["roas"] < roas_obj:
            alerts.append(("warn", f"⚠️ <b>{r['canal']}</b> — ROAS {r['roas']:.1f}× bajo objetivo ({roas_obj}×). Revisar segmentación."))
        if r["cpa"] > cpa_obj * 1.5:
            alerts.append(("warn", f"⚠️ <b>{r['canal']}</b> — CPA S/.{r['cpa']:.0f} sobre objetivo (S/.{cpa_obj:.0f})."))

if alerts:
    with st.expander(f"🔔 {len(alerts)} alerta{'s' if len(alerts)>1 else ''}", expanded=True):
        for kind, msg in alerts:
            st.markdown(f'<div class="alert-{kind}">{msg}</div>', unsafe_allow_html=True)
        if not any(k == "bad" for k, _ in alerts):
            st.markdown(f'<div class="alert-ok">✅ Sin alertas críticas en este período.</div>',
                        unsafe_allow_html=True)

# ── Helpers para gráficos ──────────────────────────────────────────────────────
BG, GRID, TXT = C["surface"], C["border"], C["muted"]

def dark(fig, title="", h=320):
    fig.update_layout(
        height=h,
        title=dict(text=title, font=dict(color=C["text"], size=13)) if title else None,
        paper_bgcolor=BG, plot_bgcolor=BG,
        font=dict(color=C["text"], size=11),
        margin=dict(t=44 if title else 16, b=16, l=10, r=10),
        xaxis=dict(gridcolor=GRID, zeroline=False, showgrid=True, color=C["text"]),
        yaxis=dict(gridcolor=GRID, zeroline=False, showgrid=True, color=C["text"]),
        legend=dict(
            bgcolor="rgba(26,29,39,0.85)",
            bordercolor=GRID,
            borderwidth=1,
            font=dict(color=C["text"], size=11),
        ),
    )
    return fig

def canal_color(canal):
    return C.get(canal, C["neutral"])

def semaforo(val, obj, inverse=False):
    """Verde si en objetivo, naranja si cerca, rojo si lejos."""
    ratio = val / obj if obj else 0
    if not inverse:
        if ratio >= 1:    return C["ok"]
        if ratio >= 0.7:  return C["warn"]
        return C["bad"]
    else:
        if ratio <= 1:    return C["ok"]
        if ratio <= 1.3:  return C["warn"]
        return C["bad"]

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Tendencias", "🏆 Canales", "🔽 Embudo", "📱 Dispositivos & Geo", "📋 Detalle"
])

# En modo live: agrupar por minuto para ver evolución reciente
# En modo histórico: agrupar por fecha (90 días)
if is_live and "minuto" in df.columns:
    time_col = "minuto"
    # Mostrar solo las últimas 2 horas para que se vea la evolución
    cutoff = df["minuto"].max() - pd.Timedelta(hours=2)
    df_trend = df[df["minuto"] >= cutoff].copy()
    trend_label = "Últimas 2 horas (por minuto)"
else:
    time_col = "fecha"
    df_trend = df.copy()
    trend_label = "Histórico 90 días (por día)"

daily = df_trend.groupby(time_col).agg(
    ingresos=("ingresos_soles","sum"), costo=("costo_soles","sum"),
    conversiones=("conversiones","sum"), clics=("clics","sum"),
    impresiones=("impresiones","sum"),
).reset_index().rename(columns={time_col: "tiempo"})
daily["roas"] = (daily["ingresos"] / daily["costo"].replace(0,np.nan)).fillna(0)
daily["ma7"]  = daily["ingresos"].rolling(7, min_periods=1).mean()

# ── Tab 1 Tendencias ──────────────────────────────────────────────────────────
with tab1:
    c1, c2 = st.columns(2)
    ing_title  = f"Ingresos ({trend_label})"
    roas_title = f"ROAS ({trend_label})"
    conv_title = f"Conversiones por canal ({trend_label})"
    inv_title  = f"Inversión ({trend_label})"

    with c1:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily["tiempo"], y=daily["ingresos"],
            fill="tozeroy", fillcolor="rgba(99,179,237,.10)",
            line=dict(color=C["info"], width=2), name="Ingresos"))
        fig.add_trace(go.Scatter(
            x=daily["tiempo"], y=daily["ma7"],
            line=dict(color=C["warn"], width=1.5, dash="dot"),
            name="Media 7d" if not is_live else "Media móvil"))
        dark(fig, ing_title)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        roas_color = C["ok"] if m_roas >= roas_obj else C["bad"]
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=daily["tiempo"], y=daily["roas"],
            fill="tozeroy", fillcolor="rgba(72,187,120,.08)",
            line=dict(color=roas_color, width=2), name="ROAS"))
        fig2.add_hline(y=roas_obj, line_dash="dash", line_color=C["warn"],
                       annotation_text=f"Objetivo {roas_obj}×",
                       annotation_font_color=C["warn"])
        dark(fig2, roas_title)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        fig3 = go.Figure()
        for canal in canales_sel:
            dfc = df_trend[df_trend["canal"]==canal].groupby("tiempo")["conversiones"].sum().reset_index() if "tiempo" in df_trend.columns else df_trend[df_trend["canal"]==canal].assign(tiempo=df_trend["fecha"]).groupby("tiempo")["conversiones"].sum().reset_index()
            # fix: df_trend no tiene columna "tiempo", la agregamos
            src = df_trend[df_trend["canal"]==canal].copy()
            src["tiempo"] = src[time_col]
            dfc = src.groupby("tiempo")["conversiones"].sum().reset_index()
            fig3.add_trace(go.Scatter(
                x=dfc["tiempo"], y=dfc["conversiones"],
                name=canal, line=dict(color=canal_color(canal), width=1.5)))
        dark(fig3, conv_title)
        st.plotly_chart(fig3, use_container_width=True)

    with c4:
        fig4 = go.Figure()
        fig4.add_trace(go.Bar(
            x=daily["tiempo"], y=daily["costo"],
            marker_color=C["info"], opacity=0.8, name="Inversión"))
        dark(fig4, inv_title)
        st.plotly_chart(fig4, use_container_width=True)

# ── Tab 2 Canales ─────────────────────────────────────────────────────────────
with tab2:
    c1, c2, c3 = st.columns(3)

    with c1:
        # Donut: colores de marca por canal
        fig_pie = go.Figure(go.Pie(
            labels=by_canal["canal"], values=by_canal["ingresos"],
            hole=0.55,
            marker_colors=[canal_color(c) for c in by_canal["canal"]],
            textinfo="label+percent", textfont_size=11))
        fig_pie.add_annotation(
            text=f"S/.{m_ing/1000:.0f}K", x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color=C["text"]))
        fig_pie.update_layout(
            height=280, title=dict(text="Share de ingresos", font=dict(color=C["text"])),
            paper_bgcolor=BG, font=dict(color=TXT),
            margin=dict(t=40,b=10,l=10,r=10), showlegend=False)
        st.plotly_chart(fig_pie, use_container_width=True)

    with c2:
        # ROAS: color semántico (verde=ok, rojo=bajo objetivo)
        df_r = by_canal[by_canal["costo"]>0].sort_values("roas")
        fig_r = go.Figure(go.Bar(
            x=df_r["roas"], y=df_r["canal"], orientation="h",
            marker_color=[semaforo(r, roas_obj) for r in df_r["roas"]],
            text=[f"{r:.2f}×" for r in df_r["roas"]],
            textposition="outside", textfont=dict(color=TXT, size=11)))
        # Línea de objetivo: naranja (advertencia)
        fig_r.add_vline(x=roas_obj, line_dash="dash", line_color=C["warn"],
                        annotation_text=f"Obj {roas_obj}×",
                        annotation_font_color=C["warn"])
        fig_r.update_layout(
            height=280, title=dict(text="ROAS por canal", font=dict(color=C["text"])),
            paper_bgcolor=BG, plot_bgcolor=BG, font=dict(color=TXT),
            xaxis=dict(gridcolor=GRID), yaxis=dict(gridcolor="rgba(0,0,0,0)"),
            margin=dict(t=40,b=10,l=10,r=60), showlegend=False)
        st.plotly_chart(fig_r, use_container_width=True)

    with c3:
        # CPA: color semántico inverso (verde=bajo=bueno, rojo=alto=malo)
        df_c = by_canal[by_canal["costo"]>0].sort_values("cpa")
        fig_c = go.Figure(go.Bar(
            x=df_c["cpa"], y=df_c["canal"], orientation="h",
            marker_color=[semaforo(c, cpa_obj, inverse=True) for c in df_c["cpa"]],
            text=[f"S/.{c:.0f}" for c in df_c["cpa"]],
            textposition="outside", textfont=dict(color=TXT, size=11)))
        fig_c.add_vline(x=cpa_obj, line_dash="dash", line_color=C["warn"],
                        annotation_text=f"Obj S/.{cpa_obj:.0f}",
                        annotation_font_color=C["warn"])
        fig_c.update_layout(
            height=280, title=dict(text="CPA por canal (S/.)", font=dict(color=C["text"])),
            paper_bgcolor=BG, plot_bgcolor=BG, font=dict(color=TXT),
            xaxis=dict(gridcolor=GRID), yaxis=dict(gridcolor="rgba(0,0,0,0)"),
            margin=dict(t=40,b=10,l=10,r=80), showlegend=False)
        st.plotly_chart(fig_c, use_container_width=True)

    # Scatter: azul neutro para todos (la info está en tamaño y posición, no color)
    fig_sc = go.Figure()
    for _, r in by_canal[by_canal["costo"]>0].iterrows():
        fig_sc.add_trace(go.Scatter(
            x=[r["costo"]], y=[r["roas"]],
            mode="markers+text",
            marker=dict(size=max(10, r["conversiones"]/5), color=canal_color(r["canal"]), opacity=0.85),
            text=[r["canal"]], textposition="top center",
            textfont=dict(size=10, color=TXT),
            name=r["canal"], showlegend=False))
    fig_sc.add_hline(y=roas_obj, line_dash="dash", line_color=C["warn"],
                     annotation_text=f"Objetivo {roas_obj}×",
                     annotation_font_color=C["warn"])
    # Zona verde (sobre objetivo) vs zona roja (bajo objetivo)
    fig_sc.add_hrect(y0=roas_obj, y1=by_canal["roas"].max()*1.1,
                     fillcolor="rgba(72,187,120,.04)", line_width=0)
    fig_sc.add_hrect(y0=0, y1=roas_obj,
                     fillcolor="rgba(252,129,129,.04)", line_width=0)
    dark(fig_sc, "Inversión vs ROAS — tamaño = conversiones", h=360)
    st.plotly_chart(fig_sc, use_container_width=True)

# ── Tab 3 Embudo ──────────────────────────────────────────────────────────────
with tab3:
    fn_vals = {
        "Impresiones":       int(df["impresiones"].sum()),
        "Clics":             int(df["clics"].sum()),
        "Sesiones":          int(df["clics"].sum() * 0.92),
        "Añadir al carrito": int(df["conversiones"].sum() * 3.8),
        "Inicio checkout":   int(df["conversiones"].sum() * 1.9),
        "Compra":            int(df["conversiones"].sum()),
    }
    fn_df = pd.DataFrame({"etapa": list(fn_vals.keys()), "n": list(fn_vals.values())})
    fn_df["paso"] = [100.0] + [
        round(fn_df["n"].iloc[i] / fn_df["n"].iloc[i-1] * 100, 1) if fn_df["n"].iloc[i-1] > 0 else 0
        for i in range(1, len(fn_df))
    ]

    c1, c2 = st.columns([2, 1])
    with c1:
        # Embudo: degradado azul→verde = flujo positivo
        funnel_colors = [C["info"], "#5aacf0", "#6bc8a0", C["ok"], "#3da874", "#2d8a5e"]
        fig_f = go.Figure(go.Funnel(
            y=fn_df["etapa"], x=fn_df["n"],
            textposition="inside", textinfo="value+percent previous",
            textfont=dict(size=12, color="white"),
            marker=dict(color=funnel_colors),
            connector=dict(line=dict(color=C["border"], width=2))))
        fig_f.update_layout(
            height=400,
            title=dict(text="Embudo de conversión", font=dict(color=C["text"])),
            paper_bgcolor=BG, plot_bgcolor=BG, font=dict(color=TXT),
            margin=dict(t=50,b=20,l=20,r=20))
        st.plotly_chart(fig_f, use_container_width=True)

    with c2:
        st.markdown(f"**Tasa de paso por etapa**")
        for _, row in fn_df.iterrows():
            # Color semántico: verde >= 50%, naranja 20-50%, rojo < 20%
            color = C["ok"] if row["paso"]>=50 else (C["warn"] if row["paso"]>=20 else C["bad"])
            st.markdown(
                f'<div style="padding:8px 12px;margin-bottom:5px;border-radius:6px;'
                f'background:{BG};border-left:3px solid {color}">'
                f'<div style="font-size:11px;color:{C["muted"]}">{row["etapa"]}</div>'
                f'<div style="font-size:18px;font-weight:700;color:{color}">{row["paso"]:.0f}%</div>'
                f'</div>', unsafe_allow_html=True)

        peor_idx = fn_df.iloc[1:]["paso"].idxmin()
        st.markdown(
            f'<div class="alert-warn" style="margin-top:10px">'
            f'⚠️ Mayor abandono en <b>{fn_df.loc[peor_idx,"etapa"]}</b> '
            f'({fn_df.loc[peor_idx,"paso"]:.0f}% de paso).</div>',
            unsafe_allow_html=True)

# ── Tab 4 Dispositivos & Geo ──────────────────────────────────────────────────
with tab4:
    c1, c2 = st.columns(2)
    by_disp = df.groupby("dispositivo").agg(
        ingresos=("ingresos_soles","sum"),
        conversiones=("conversiones","sum"),
        clics=("clics","sum"),
    ).reset_index()
    by_disp["cvr"] = (by_disp["conversiones"] / by_disp["clics"] * 100).round(2)

    # Colores neutrales azul para dispositivos (no hay jerarquía semántica)
    DISP_COLORS = {"Mobile": C["info"], "Desktop": "#4a7fbf", "Tablet": "#2d5f8f"}

    with c1:
        fig_d = go.Figure(go.Pie(
            labels=by_disp["dispositivo"], values=by_disp["ingresos"], hole=0.5,
            marker_colors=[DISP_COLORS.get(d, C["neutral"]) for d in by_disp["dispositivo"]],
            textinfo="label+percent"))
        fig_d.update_layout(height=260,
            title=dict(text="Ingresos por dispositivo", font=dict(color=C["text"])),
            paper_bgcolor=BG, font=dict(color=TXT),
            margin=dict(t=40,b=10), showlegend=False)
        st.plotly_chart(fig_d, use_container_width=True)

        # CVR: semántico — mayor CVR = más verde
        cvr_max = by_disp["cvr"].max()
        fig_cvr = go.Figure(go.Bar(
            x=by_disp["dispositivo"], y=by_disp["cvr"],
            marker_color=[DISP_COLORS.get(d, C["neutral"]) for d in by_disp["dispositivo"]],
            text=[f"{v:.1f}%" for v in by_disp["cvr"]], textposition="outside"))
        dark(fig_cvr, "CVR por dispositivo (%)", h=240)
        st.plotly_chart(fig_cvr, use_container_width=True)

    with c2:
        by_reg = df.groupby("region")["ingresos_soles"].sum().reset_index().sort_values("ingresos_soles", ascending=False)
        # Regiones: degradado del mismo azul (intensidad = volumen)
        n = len(by_reg)
        reg_colors = [f"rgba(99,179,237,{0.4 + 0.6*(n-i)/n:.2f})" for i in range(n)]
        fig_reg = go.Figure(go.Bar(
            x=by_reg["region"], y=by_reg["ingresos_soles"],
            marker_color=reg_colors,
            text=[f"S/.{v/1000:.0f}K" for v in by_reg["ingresos_soles"]],
            textposition="outside"))
        dark(fig_reg, "Ingresos por región (S/.)", h=260)
        st.plotly_chart(fig_reg, use_container_width=True)

        # Heatmap: Viridis — baja densidad (oscuro) → alta densidad (claro/amarillo)
        horas = list(range(8, 23))
        dias  = ["Lun","Mar","Mié","Jue","Vie","Sáb","Dom"]
        np.random.seed(42)
        heat  = np.random.dirichlet(np.ones(len(horas)), size=len(dias)) * 1000
        heat[5] *= 1.3; heat[6] *= 1.2
        fig_h = go.Figure(go.Heatmap(
            z=heat, x=horas, y=dias, colorscale="Blues",
            colorbar=dict(title="Sesiones", tickfont=dict(color=TXT))))
        fig_h.update_layout(height=240,
            title=dict(text="Sesiones por hora y día", font=dict(color=C["text"])),
            paper_bgcolor=BG, plot_bgcolor=BG, font=dict(color=TXT),
            margin=dict(t=40,b=20,l=40,r=10))
        st.plotly_chart(fig_h, use_container_width=True)

# ── Tab 5 Detalle ─────────────────────────────────────────────────────────────
with tab5:
    display = by_canal.copy()
    display["ROAS"] = display["roas"].apply(
        lambda x: "✅ " + f"{x:.2f}×" if x>=roas_obj else ("⚠️ " + f"{x:.2f}×" if x>=roas_obj*0.6 else "🚨 " + f"{x:.2f}×"))
    display["CPA"] = display["cpa"].apply(
        lambda x: "✅ " + f"S/.{x:.0f}" if x<=cpa_obj else ("⚠️ " + f"S/.{x:.0f}" if x<=cpa_obj*1.5 else "🚨 " + f"S/.{x:.0f}"))

    st.dataframe(
        display[["canal","ingresos","costo","ROAS","CPA","ctr","conversiones","pct"]]
        .rename(columns={"canal":"Canal","ingresos":"Ingresos S/.","costo":"Inversión S/.",
                          "ctr":"CTR %","conversiones":"Conversiones","pct":"% Ingresos"})
        .sort_values("Ingresos S/.", ascending=False),
        hide_index=True, use_container_width=True, height=320)

    best  = by_canal.sort_values("roas", ascending=False).iloc[0]
    worst = by_canal[by_canal["costo"]>0].sort_values("roas").iloc[0]
    st.markdown("---")
    st.markdown(f"""
**Resumen ejecutivo**

- 🏆 Canal más eficiente: **{best['canal']}** · ROAS {best['roas']:.1f}×
- 🚨 Canal a revisar: **{worst['canal']}** · ROAS {worst['roas']:.1f}× (objetivo: {roas_obj}×)
- 💰 Ingresos: **S/. {m_ing:,.0f}** · Inversión: **S/. {m_inv:,.0f}**
- 🎯 ROAS global: **{m_roas:.2f}×** {'✅' if m_roas >= roas_obj else '⚠️ bajo objetivo'}
""")

# ── Footer + auto-refresh suave ──────────────────────────────────────────────
st.markdown(
    f'<div style="text-align:center;padding:12px;color:{C["muted"]};font-size:11px;'
    f'border-top:1px solid {C["border"]};margin-top:1rem">'
    f'{"🟢 Modo live · " if is_live else "⚪ Modo simulado · "}'
    f'Refresh #{refresh_count} · {last_update}'
    f'</div>', unsafe_allow_html=True)

# sleep + rerun: Streamlit actualiza solo lo que cambió (sin recargar el browser)
if is_live:
    st.session_state.refresh_count += 1
    time.sleep(5)
    st.rerun()
