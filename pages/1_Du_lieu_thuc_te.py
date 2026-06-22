import streamlit as st
import pandas as pd
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import aqi_info, health_advice, sidebar_info

try:
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

st.set_page_config(page_title="Dữ liệu thực tế", page_icon="📊", layout="wide")

st.markdown("""
<style>
    /* ── ĐỒNG BỘ GIAO DIỆN: GIẤU NÚT SIDEBAR & ĐỔI CHỮ "app" THÀNH "Trang chủ" ── */
    #MainMenu, footer, 
    [data-testid="stSidebarCollapseButton"], 
    [data-testid="collapsedControl"],
    div[class*="st-emotion-cache"] button { 
        display: none !important;
        visibility: hidden !important; 
    }

    /* Đẩy nội dung chính xuống một chút cho cân bằng lề */
    [data-testid="stSidebar"] + section {
        padding-top: 4rem !important;
    }

    /* Tìm mục menu đầu tiên hiện chữ 'app' và ẩn đi */
    [data-testid="stSidebarNav"] ul li:first-child span {
        font-size: 0 !important;
        color: transparent !important;
    }

    /* Tự vẽ lại chữ 'Trang chủ' thay thế */
    [data-testid="stSidebarNav"] ul li:first-child span::before {
        content: "Trang chủ" !important;
        font-size: 14px !important;
        color: #8ab4d4 !important;
        font-family: 'Inter', sans-serif !important;
        visibility: visible !important;
    }

    /* Giữ chữ màu trắng nếu người dùng đang đứng ở Trang chủ nhìn vào menu */
    [data-testid="stSidebarNav"] ul li:first-child a[data-testid="stSidebarNavLinkActive"] span::before {
        color: #ffffff !important;
    }

    /* ── THAY ĐỔI DUY NHẤT DÒNG CHỮ THÀNH VIÊN TRÊN MENU SIDEBAR ── */
    [data-testid="stSidebarUserContent"] ul li:first-child {
        font-size: 0 !important;
        color: transparent !important;
    }
    [data-testid="stSidebarUserContent"] ul li:first-child::before {
        content: "👨‍💻 Thành viên: Đặng Huy, Nhật Huy" !important;
        font-size: 14px !important;
        color: #8ab4d4 !important;
        font-family: 'Inter', sans-serif !important;
        visibility: visible !important;
        display: inline-block;
    }
    /* ──────────────────────────────────────────────────────────── */

    .metric-card {
        background: linear-gradient(135deg, #1e3a5f, #0d1f33);
        border: 1px solid #2d5a8e;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .metric-label { font-size: 13px; color: #8ab4d4; margin-bottom: 4px; }
    .metric-value { font-size: 28px; font-weight: bold; color: #ffffff; }
    .section-title {
        font-size: 16px; font-weight: 600; color: #8ab4d4;
        margin: 1.2rem 0 0.5rem;
        border-left: 3px solid #2d7dd2; padding-left: 10px;
    }
</style>
""", unsafe_allow_html=True)

sidebar_info()

st.title("📊 Dữ liệu thực tế — TP.HCM")
st.divider()

if not os.path.exists("air_quality_data.csv"):
    st.warning("⚠️ Chưa có dữ liệu. Hãy chạy collect_data.py trước.")
    st.stop()

df = pd.read_csv("air_quality_data.csv")
df['Timestamp'] = pd.to_datetime(df['Timestamp'])
latest = df.iloc[-1]
label, icon, color, bg = aqi_info(latest['OWM_AQI'])

# Cảnh báo nếu AQI >= 3
if latest['OWM_AQI'] >= 3:
    st.error(f"⚠️ CẢNH BÁO: Không khí đang ở mức **{label}**! {health_advice(latest['OWM_AQI'])}")

# ── 4 chỉ số chính ──
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">🌡️ Nhiệt độ</div>
        <div class="metric-value">{latest['Temperature']}°C</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">💧 Độ ẩm</div>
        <div class="metric-value">{latest['Humidity']}%</div>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">💨 Tốc độ gió</div>
        <div class="metric-value">{latest['Wind_Speed']} m/s</div>
    </div>""", unsafe_allow_html=True)
with c4:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">{icon} AQI hiện tại</div>
        <div class="metric-value" style="color:{color};">{int(latest['OWM_AQI'])} — {label}</div>
    </div>""", unsafe_allow_html=True)

st.info(f"**💊 Khuyến nghị:** {health_advice(latest['OWM_AQI'])}")

# ── PM2.5 / PM10 / NO2 / CO ──
if 'PM2_5' in df.columns:
    st.markdown("---")
    c1, c2, c3, c4 = st.columns(4)
    for col, (lbl, key) in zip([c1,c2,c3,c4], [
        ("🔴 PM2.5 (µg/m³)", "PM2_5"),
        ("🟠 PM10 (µg/m³)",  "PM10"),
        ("🟡 NO2 (µg/m³)",   "NO2"),
        ("⚫ CO (µg/m³)",    "CO"),
    ]):
        with col:
            val = latest.get(key, "N/A")
            st.markdown(f"""<div class="metric-card">
                <div class="metric-label">{lbl}</div>
                <div class="metric-value" style="font-size:22px;">{val}</div>
            </div>""", unsafe_allow_html=True)

st.markdown("---")

# ── Biểu đồ 2 trục ──
if len(df) > 1 and HAS_PLOTLY:
    st.markdown('<div class="section-title">📈 Biến động theo thời gian</div>', unsafe_allow_html=True)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df['Timestamp'], y=df['Temperature'],
        name='Nhiệt độ (°C)', line=dict(color='#ff7043', width=2), yaxis='y1'))
    fig.add_trace(go.Scatter(
        x=df['Timestamp'], y=df['Humidity'],
        name='Độ ẩm (%)', line=dict(color='#42a5f5', width=2, dash='dot'), yaxis='y1'))
    fig.add_trace(go.Bar(
        x=df['Timestamp'], y=df['OWM_AQI'],
        name='AQI (1-5)', marker_color='rgba(102,187,106,0.5)',
        marker_line_color='#66bb6a', marker_line_width=1.5, yaxis='y2'))
    if 'PM2_5' in df.columns:
        fig.add_trace(go.Scatter(
            x=df['Timestamp'], y=df['PM2_5'],
            name='PM2.5 (µg/m³)', line=dict(color='#e74c3c', width=1.5, dash='dash'), yaxis='y1'))
    fig.update_layout(
        template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(13,31,51,0.5)', height=400,
        legend=dict(orientation='h', y=-0.2),
        yaxis=dict(title='Nhiệt độ / Độ ẩm / PM2.5', range=[0,120],
                   title_font=dict(color='#ff7043')),
        yaxis2=dict(title='AQI (1-5)', overlaying='y', side='right',
                    range=[0,7], tickvals=[1,2,3,4,5],
                    ticktext=['1-Tốt','2-Khá','3-TB','4-Kém','5-Xấu'],
                    title_font=dict(color='#66bb6a')),
        margin=dict(l=10,r=10,t=20,b=10))
    st.plotly_chart(fig, use_container_width=True)
elif len(df) <= 1:
    st.info("📊 Cần ít nhất 2 lần thu thập dữ liệu để hiển thị biểu đồ.")

# ── Bảng dữ liệu ──
st.markdown('<div class="section-title">📋 Toàn bộ dữ liệu đã thu thập</div>', unsafe_allow_html=True)
display_df = df.copy()
display_df['Timestamp'] = display_df['Timestamp'].dt.strftime('%d/%m %H:%M')
st.dataframe(display_df, use_container_width=True, hide_index=True)

# ── Thống kê tóm tắt ──
if len(df) > 1:
    st.markdown('<div class="section-title">📊 Thống kê tóm tắt</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("🌡️ Nhiệt độ TB", f"{df['Temperature'].mean():.1f}°C",
                  delta=f"Max: {df['Temperature'].max():.1f}°C")
    with c2:
        st.metric("💧 Độ ẩm TB", f"{df['Humidity'].mean():.1f}%",
                  delta=f"Max: {df['Humidity'].max():.1f}%")
    with c3:
        st.metric("🌬️ AQI TB", f"{df['OWM_AQI'].mean():.1f}",
                  delta=f"Max: {int(df['OWM_AQI'].max())}")