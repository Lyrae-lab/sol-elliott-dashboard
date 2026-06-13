#!/usr/bin/env python3
"""
SOLUSDT Elliott Wave Dashboard — Bybit Linear Perpetual
Streamlit + Plotly | Auto-refresh | Toggle Scenarios
Deploy: push to GitHub → connect to share.streamlit.io
"""
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import requests
import json
from datetime import datetime, timedelta

# ─── PAGE CONFIG ───
st.set_page_config(
    page_title="SOLUSDT Elliott Wave",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ─── CUSTOM CSS ───
st.markdown("""
<style>
    .stApp { background: #0d0d1a; color: #e8e8e8; }
    .block-container { padding-top: 1rem; padding-bottom: 1rem; max-width: 100%; }
    .metric-box { background: #151523; border: 1px solid #2a2a3a; border-radius: 8px; padding: 0.75rem; }
    .stButton > button { background: #1a1a2e; border: 1px solid #2a2a3a; color: #e8e8e8; border-radius: 6px; }
    .stButton > button:hover { border-color: #3a3a4a; background: #2a2a3a; }
    .stButton > button[kind="primary"] { background: #089981; border-color: #089981; }
    .scenario-badge { display: inline-block; padding: 0.25rem 0.75rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }
    .bull { background: #089981; color: white; }
    .bear { background: #f23645; color: white; }
    .neutral { background: #ffeb3b; color: #1a1a2e; }
    .main-header { font-size: 1.5rem; font-weight: 700; color: #e8e8e8; margin-bottom: 0.5rem; }
    .sub-header { font-size: 0.85rem; color: #888; margin-bottom: 1rem; }
    .level-row { display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid #1f2a1f; font-size: 0.85rem; }
    .level-label { color: #aaa; }
    .level-value { font-weight: 600; }
    .green { color: #089981; }
    .red { color: #f23645; }
    .yellow { color: #ffeb3b; }
    .blue { color: #2962ff; }
    .purple { color: #aa00ff; }
    .orange { color: #ff9800; }
</style>
""", unsafe_allow_html=True)

# ─── CONSTANTS ───
BYBIT_URL = "https://api.bybit.com/v5/market/kline"
SYMBOL = "SOLUSDT"
INTERVAL = "15"
LIMIT = 200
AUTO_REFRESH_SEC = 15

# Structural levels (from Bybit V5 analysis)
WAVE_I_LOW = 66.32
WAVE_I_HIGH = 68.80
WAVE_II_LOW = 66.38
WAVE_III_SUB_HIGH = 67.47
WAVE_IV_LOW = 66.50

# Fib from Wave I (66.32 -> 68.80)
FIB_BASE = WAVE_I_LOW
FIB_TOP = WAVE_I_HIGH
FIB_RANGE = FIB_TOP - FIB_BASE
FIB_LEVELS = {
    "0.000": WAVE_I_LOW,
    "0.236": WAVE_I_LOW + 0.236 * FIB_RANGE,
    "0.382": WAVE_I_LOW + 0.382 * FIB_RANGE,
    "0.500": WAVE_I_LOW + 0.500 * FIB_RANGE,
    "0.618": WAVE_I_LOW + 0.618 * FIB_RANGE,
    "0.786": WAVE_I_LOW + 0.786 * FIB_RANGE,
    "1.000": WAVE_I_HIGH,
    "1.618": WAVE_I_HIGH + 0.618 * FIB_RANGE,
    "2.000": WAVE_I_HIGH + 1.000 * FIB_RANGE,
}

# Zones
LONG_ZONE_TOP = 67.50
LONG_ZONE_BOT = 66.80
PULLBACK_ZONE_BOT = 66.20
SL_HARD = 66.45
INVALIDATION = 66.30
TARGET_1 = 70.00
TARGET_2 = 72.50
TARGET_3 = 74.00

# ─── FETCH DATA ───
@st.cache_data(ttl=15)
def fetch_bybit_data():
    params = {"category": "linear", "symbol": "SOLUSDT", "interval": "15", "limit": 200}
    try:
        r = requests.get("https://api.bybit.com/v5/market/kline", params=params, timeout=8)
        data = r.json()
        if data.get("retCode") == 0 and data.get("result", {}).get("list"):
            raw = data["result"]["list"]
            df = pd.DataFrame(raw, columns=["ts", "open", "high", "low", "close", "vol", "turnover"])
            df = df.iloc[::-1].reset_index(drop=True)
            df["timestamp"] = pd.to_datetime(df["ts"].astype(int), unit='ms')
            for col in ["open", "high", "low", "close"]:
                df[col] = df[col].astype(float)
            df.set_index("timestamp", inplace=True)
            return df[["open", "high", "low", "close"]]
    except Exception as e:
        st.error(f"API Error: {e}")
    return None

# ─── PLOTLY CHART BUILDER ───
def build_chart(df, scenario, show_fibs, show_zones):
    current = df["close"].iloc[-1]
    
    fig = go.Figure()
    
    # Candlesticks
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df["open"],
        high=df["high"],
        low=df["low"],
        close=df["close"],
        name="SOLUSDT",
        increasing_line_color="#089981",
        decreasing_line_color="#f23645",
        increasing_fillcolor="#089981",
        decreasing_fillcolor="#f23645",
        line_width=1,
        whisker_width=0.6
    ))
    
    # Zone backgrounds
    zone_opacity = 0.06
    if st.session_state.get("show_zones", True):
        fig.add_hrect(y0=65.5, y1=66.45, fillcolor="red", opacity=zone_opacity, line_width=0, annotation_text="INVALIDATION", annotation_position="left")
        fig.add_hrect(y0=66.20, y1=66.80, fillcolor="yellow", opacity=zone_opacity, line_width=0, annotation_text="PULLBACK RE-ENTRY", annotation_position="left")
        fig.add_hrect(y0=66.80, y1=67.50, fillcolor="green", opacity=zone_opacity, line_width=0, annotation_text="LONG ZONE", annotation_position="left")
    
    # Key horizontal lines
    lines = [
        (66.32, "red", "dash", "Wave I Low"),
        (66.38, "orange", "dash", "Wave II Low"),
        (66.50, "orange", "dash", "Wave iv Low"),
        (66.80, "green", "dash", "Long Zone Bot"),
        (67.50, "green", "dash", "Long Zone Top"),
        (68.80, "red", "dot", "Wave I High / Resistance"),
    ]
    
    for price, color, dash, name in lines:
        fig.add_hline(y=price, line_color=color, line_dash=dash, line_width=1.5,
                      annotation_text=f"{name}: {price}", annotation_position="right",
                      annotation_font_size=10, annotation_font_color=color)
    
    # Targets
    for price, color, name in [(70.00, "lime", "T1 1.618"), (72.50, "purple", "T2 Int 1"), (74.00, "purple", "T3 Ext")]:
        fig.add_hline(y=price, line_color=color, line_dash="dashdot", line_width=2,
                      annotation_text=f"{name}: {price}", annotation_position="right",
                      annotation_font_size=11, annotation_font_color=color)
    
    # Fib levels
    if st.session_state.get("show_fibs", True):
        for label, price in FIB_LEVELS.items():
            if label not in ["0.000", "1.000"]:  # skip base/top (already lines)
                fig.add_hline(y=price, line_color="#333333", line_dash="dot", line_width=0.8,
                              annotation_text=f"Fib {label}: {price:.2f}", annotation_position="left",
                              annotation_font_size=9, annotation_font_color="#666", annotation_bgcolor="#0d0d1a")
    
    # Wave labels (annotations on last visible candles)
    last_idx = len(df) - 1
    annotations = [
        dict(x=df.index[max(0, len(df)-120)], y=66.32, text="① Wave I Start", showarrow=True, arrowhead=2, arrowcolor="green", arrowwidth=2, bgcolor="rgba(0,0,0,0.8)", bordercolor="green", font=dict(color="white", size=11)),
        dict(x=df.index[max(0, len(df)-80)], y=68.80, text="② Wave I Top", showarrow=True, arrowhead=2, arrowcolor="red", arrowwidth=2, bgcolor="rgba(0,0,0,0.8)", bordercolor="red", font=dict(color="white", size=11)),
        dict(x=df.index[max(0, len(df)-50)], y=66.38, text="② Wave II Low", showarrow=True, arrowhead=2, arrowcolor="orange", arrowwidth=2, bgcolor="rgba(0,0,0,0.8)", bordercolor="orange", font=dict(color="white", size=11)),
        dict(x=df.index[max(0, len(df)-25)], y=67.47, text="③ Wave iii", showarrow=True, arrowhead=2, arrowcolor="blue", arrowwidth=2, bgcolor="rgba(0,0,0,0.8)", bordercolor="blue", font=dict(color="white", size=11)),
        dict(x=df.index[max(0, len(df)-10)], y=66.50, text="④ Wave iv Low", showarrow=True, arrowhead=2, arrowcolor="orange", arrowwidth=2, bgcolor="rgba(0,0,0,0.8)", bordercolor="orange", font=dict(color="white", size=11)),
        dict(x=df.index[-2], y=df["close"].iloc[-1], text=f"⑤ Wave iii of iii\nNOW: {df['close'].iloc[-1]:.2f}", showarrow=True, arrowhead=2, arrowcolor="purple", arrowwidth=2, bgcolor="rgba(0,0,0,0.9)", bordercolor="purple", font=dict(color="white", size=11)),
    ]
    fig.update_layout(annotations=annotations)
    
    # Scenario-specific overlays
    if scenario == 2:  # Deeper pullback
        fig.add_hline(y=66.10, line_color="yellow", line_dash="dash", line_width=1.5, annotation_text="Deep Re-entry: 66.10", annotation_position="right")
        fig.add_hline(y=66.00, line_color="red", line_dash="dash", line_width=1.5, annotation_text="Deep SL: 66.00", annotation_position="right")
    elif scenario == 3:  # Failure
        fig.add_hline(y=69.20, line_color="red", line_dash="dash", line_width=1.5, annotation_text="Short SL: 69.20", annotation_position="right")
        fig.add_hline(y=65.50, line_color="red", line_dash="dash", line_width=1.5, annotation_text="Drop Target 2: 65.50", annotation_position="right")
    
    # Layout
    fig.update_layout(
        template="plotly_dark",
        plot_bgcolor="#0d0d1a",
        paper_bgcolor="#0d0d1a",
        font_color="#e8e8e8",
        xaxis=dict(showgrid=True, gridcolor="#1f2a1f", rangeslider_visible=False, type="date"),
        yaxis=dict(showgrid=True, gridcolor="#1f2a1f", side="right", fixedrange=False),
        margin=dict(l=10, r=10, t=50, b=10),
        height=700,
        hovermode="x unified",
        dragmode="pan",
        title=dict(
            text=f"SOLUSDT Bybit Linear | {['Bullish Continuation (70%)','Deeper Pullback (20%)','Complex Correction / Failure (10%)'][scenario-1]} | {datetime.utcnow().strftime('%H:%M UTC')}",
            x=0.02, xanchor="left", font=dict(size=14, color="#e8e8e8")
        ),
        legend=dict(visible=False),
        dragmode="pan",
    )
    return fig

# ─── MAIN ───
def main():
    # Session state init
    if "scenario" not in st.session_state:
        st.session_state.scenario = 1
    if "show_fibs" not in st.session_state:
        st.session_state.show_fibs = True
    if "show_zones" not in st.session_state:
        st.session_state.show_zones = True
    if "last_refresh" not in st.session_state:
        st.session_state.last_refresh = datetime.now()
    
    # Fetch data
    df = fetch_bybit_data()
    if df is None or df.empty:
        st.error("⚠️ Nu s-au putut prelua datele de la Bybit. Verifică conexiunea.")
        return
    
    current_price = df["close"].iloc[-1]
    price_change = ((current_price - df["close"].iloc[-2]) / df["close"].iloc[-2]) * 100 if len(df) > 1 else 0
    
    # ─── HEADER ───
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        st.markdown('<div class="main-header">🌊 SOLUSDT Elliott Wave — Bybit Linear Perpetual</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="sub-header">Cycle III → Primary 1 → Int (1) → Wave iii of iii extending | {datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")}</div>', unsafe_allow_html=True)
    
    with col2:
        st.metric("Preț Actual", f"{df['close'].iloc[-1]:.2f}", f"{price_change:+.2f}%")
    
    with col3:
        if st.button("🔄 Refresh Now", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
    
    # ─── SCENARIO TOGGLE ───
    st.markdown("---")
    sc_col1, sc_col2 = st.columns([3, 2])
    
    with sc_col1:
        sc = st.radio(
            "Select Scenariu",
            options=[1, 2, 3],
            format_func=lambda x: [
                "🟢 Scenariu 1: Bullish Continuation (70%)",
                "🟡 Scenariu 2: Deeper Pullback (20%)",
                "🔴 Scenariu 3: Complex Correction / Failure (10%)"
            ][x-1],
            index=st.session_state.scenario - 1,
            horizontal=True,
            label_visibility="collapsed"
        )
        st.session_state.scenario = sc
    
    with sc_col2:
        fib_c, zone_c, auto_c = st.columns(3)
        with fib_c:
            st.session_state.show_fibs = st.checkbox("📏 Fib Levels", value=st.session_state.show_fibs)
        with zone_c:
            st.session_state.show_zones = st.checkbox("🎨 Zones", value=st.session_state.show_zones)
        with auto_c:
            auto_refresh = st.checkbox("🔄 Auto 15s", value=False)
    
    # ─── LEVELS PANEL ───
    with st.expander("📊 Key Levels & Targets", expanded=True):
        lcol1, lcol2 = st.columns(2)
        
        with lcol1:
            st.markdown("**📈 Wave Structure**")
            for label, price, css in [
                ("Wave I Low", 66.32, "green"),
                ("Wave I High", 68.80, "red"),
                ("Wave II Low", 66.38, "yellow"),
                ("Wave iii Top (sub)", 67.47, "blue"),
                ("Wave iv Low", 66.50, "orange"),
                ("Current Price", df["close"].iloc[-1], "purple")
            ]:
                st.markdown(f'<div class="level-row"><span class="level-label">{label}</span><span class="level-value {css}">{price:.2f}</span></div>', unsafe_allow_html=True)
        
        with lcol2:
            st.markdown("**🎯 Zones & Targets**")
            for label, price, css in [
                ("Long Zone", f"{LONG_ZONE_BOT:.2f} – {LONG_ZONE_TOP:.2f}", "green"),
                ("Pullback Re-entry", f"{PULLBACK_ZONE_BOT:.2f} – {LONG_ZONE_BOT:.2f}", "yellow"),
                ("Stop Loss (Hard)", SL_HARD, "red"),
                ("Invalidation", INVALIDATION, "red"),
                ("Target 1 (1.618×)", TARGET_1, "lime"),
                ("Target 2 (Int 1)", TARGET_2, "purple"),
                ("Target 3 (Ext)", TARGET_3, "purple")
            ]:
                st.markdown(f'<div class="level-row"><span class="level-label">{label}</span><span class="level-value {css}">{price}</span></div>', unsafe_allow_html=True)
    
    # ─── CHART ───
    st.markdown("### 📈 Chart")
    fig = build_chart(df, st.session_state.scenario, st.session_state.show_fibs, st.session_state.show_zones)
    st.plotly_chart(fig, use_container_width=True, config={
        "displayModeBar": True,
        "modeBarButtonsToRemove": ["lasso2d", "select2d"],
        "displaylogo": False
    })
    
    # ─── SCENARIO DETAILS ───
    with st.expander("📋 Scenario Details", expanded=False):
        scenarios = {
            1: {
                "title": "🟢 Bullish Continuation — 70%",
                "desc": "Wave iii of iii extending → Wave v to 70+ → Wave (iv) pullback → Wave (v) final",
                "entry": "67.50 – 67.90 (buy dip / current pullback)",
                "sl": "66.45 (below Wave iv structural low + buffer)",
                "targets": "T1: 70.00 (1.618× Wave i) → T2: 72.50 (Int 1) → T3: 74.00",
                "rr": "1:3.5+",
                "validation": "15M hold > 66.50, vol ↑ on bounce",
                "invalidation": "15M close < 66.30 (Wave II low broken)"
            },
            2: {
                "title": "🟡 Deeper Pullback — 20%",
                "desc": "Wave (iv) complex — triangle/flat → test 66.10-66.50 → Wave (v) resume",
                "entry": "66.10 – 66.50 (aggressive re-entry)",
                "sl": "66.00 (below deep pullback zone)",
                "targets": "68.80 → 70.50 → 73.00",
                "rr": "1:4.0",
                "validation": "4H RSI < 40, bullish divergence on 15M",
                "invalidation": "Break < 66.00 with volume"
            },
            3: {
                "title": "🔴 Complex Correction / Failure — 10%",
                "desc": "Top at 68.80 holds → Wave (iv) extended → triangle down to 65-66",
                "entry": "SHORT: Reject 68.80-69.00 | LONG: Wait 63-65",
                "sl": "Short: 69.30 | Long: 62.50",
                "targets": "Short: 66.50, 65.50 | Long re-entry: 63.50",
                "rr": "1:2.0",
                "validation": "15M bearish divergence, 4H close < 66.80 with volume",
                "invalidation": "Break > 69.30 with volume = bullish confirmed"
            },
        }
        s = scenarios[st.session_state.scenario]
        st.markdown(f"**{s['title']}**")
        st.markdown(f"*{s['desc']}*")
        dcol1, dcol2 = st.columns(2)
        with dcol1:
            st.markdown(f"**Entry:** {s['entry']}")
            st.markdown(f"**Stop Loss:** {s['sl']}")
            st.markdown(f"**Targets:** {s['targets']}")
            st.markdown(f"**R:R:** {s['rr']}")
        with dcol2:
            st.markdown(f"**Validation:** {s['validation']}")
            st.markdown(f"**Invalidation:** {s['invalidation']}")
    
    # ─── FOOTER ───
    st.markdown("---")
    st.caption(f"Data: Bybit V5 Linear Perpetual | 15m candles | Last update: {datetime.utcnow().strftime('%H:%M:%S UTC')} | Auto-refresh: {'ON' if auto_refresh else 'OFF'}")
    
    # Auto refresh
    if auto_refresh:
        import time
        time.sleep(AUTO_REFRESH_SEC)
        st.rerun()

if __name__ == "__main__":
    main()