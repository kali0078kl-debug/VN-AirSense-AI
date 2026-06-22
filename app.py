import streamlit as st
import pandas as pd
import os
from datetime import datetime

st.set_page_config(
    page_title="VN-AirSense AI",
    page_icon="🌬️",
    layout="wide"
)

# ── ĐÃ XÓA: Dòng meta refresh 60s gây lỗi giật trang tự động ──

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;700&display=swap');

* { box-sizing: border-box; }
html, body, [data-testid="stAppViewContainer"] {
    background: #050d1a !important;
}
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #050d1a 0%, #0a1628 50%, #050d1a 100%) !important;
}
[data-testid="stHeader"] { background: transparent !important; }

/* ── XÓA SỔ HOÀN TOÀN NÚT ĐÓNG MỞ SIDEBAR (XÓA CHỮ ARROW LỖI) ── */
#MainMenu, footer, 
[data-testid="stSidebarCollapseButton"], 
[data-testid="collapsedControl"],
div[class*="st-emotion-cache"] button { 
    display: none !important;
    visibility: hidden !important; 
}

/* Kéo app view container sát lề nếu sidebar bị ẩn nút bấm */
[data-testid="stSidebar"] + section {
    padding-top: 4rem !important;
}

/* ── ĐỔI CHỮ "app" THÀNH "Trang chủ" TRÊN SIDEBAR ── */
/* 1. Tìm phần tử menu đầu tiên (thường là file app.py hiện chữ 'app') */
[data-testid="stSidebarNav"] ul li:first-child span {
    font-size: 0 !important; /* Ẩn chữ 'app' cũ */
    color: transparent !important;
}
/* 2. Chèn chữ 'Trang chủ' mới thay thế vào */
[data-testid="stSidebarNav"] ul li:first-child span::before {
    content: "Trang chủ" !important;
    font-size: 14px !important; /* Trả lại cỡ chữ chuẩn của menu */
    color: #8ab4d4 !important;
    font-family: 'Inter', sans-serif !important;
    visibility: visible !important;
}
/* Đổi màu chữ sang trắng khi được chọn (active) */
[data-testid="stSidebarNav"] ul li:first-child a[data-testid="stSidebarNavLinkActive"] span::before {
    color: #ffffff !important;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #060f20 0%, #0a1628 100%) !important;
    border-right: 1px solid rgba(45,90,142,0.3) !important;
}
[data-testid="stSidebar"] * { color: #8ab4d4 !important; }
html, body, div, p, span, h1, h2, h3 {
    font-family: 'Inter', sans-serif !important;
}

.hero-wrap {
    position: relative; text-align: center; padding: 3rem 1rem 2rem;
}
.hero-glow {
    position: absolute; top: -60px; left: 50%; transform: translateX(-50%);
    width: 600px; height: 300px;
    background: radial-gradient(ellipse, rgba(79,195,247,0.12) 0%, transparent 70%);
    pointer-events: none;
}
.hero-badge {
    display: inline-block; background: rgba(79,195,247,0.1);
    border: 1px solid rgba(79,195,247,0.3); color: #4fc3f7;
    font-size: 12px; font-weight: 600; letter-spacing: 0.12em;
    text-transform: uppercase; padding: 5px 16px; border-radius: 20px; margin-bottom: 1.2rem;
}
.hero-title {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: clamp(2.2rem, 5vw, 3.6rem); font-weight: 700;
    line-height: 1.15; color: #ffffff; margin: 0 0 0.5rem;
}
.hero-title span {
    background: linear-gradient(90deg, #4fc3f7, #81d4fa, #4fc3f7);
    background-size: 200%; -webkit-background-clip: text;
    -webkit-text-fill-color: transparent; animation: shimmer 3s linear infinite;
}
@keyframes shimmer { 0%{background-position:0%} 100%{background-position:200%} }
.hero-sub { font-size: 1.05rem; color: #64849e; margin: 0.4rem 0 1.5rem; }

.live-bar {
    background: linear-gradient(90deg, #0a1f35, #091a2e, #0a1f35);
    border: 1px solid rgba(45,90,142,0.3); border-radius: 14px;
    padding: 1rem 1.8rem; display: flex; align-items: center;
    gap: 1.5rem; flex-wrap: wrap; margin-bottom: 1.5rem;
}
.live-dot {
    width: 9px; height: 9px; background: #2ecc71;
    border-radius: 50%; animation: pulse 2s infinite; flex-shrink: 0;
}
@keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:0.5;transform:scale(1.4)} }
.live-label { font-size: 13px; color: #2ecc71; font-weight: 700; flex-shrink: 0; }
.live-data  { font-size: 13px; color: #8ab4d4; flex: 1; }
.live-time  {
    font-size: 14px; font-weight: 600; color: #6ab0d4;
    background: rgba(79,195,247,0.08); border: 1px solid rgba(79,195,247,0.2);
    padding: 4px 14px; border-radius: 8px; flex-shrink: 0;
}
.aqi-pill {
    display: inline-block; padding: 3px 12px;
    border-radius: 12px; font-size: 13px; font-weight: 600;
}

.stat-bar {
    display: flex; justify-content: center;
    gap: 2.5rem; flex-wrap: wrap; margin-bottom: 2rem;
}
.stat-item { text-align: center; }
.stat-num {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.8rem; font-weight: 700; color: #4fc3f7; line-height: 1;
}
.stat-lbl {
    font-size: 11px; color: #4a6a82;
    text-transform: uppercase; letter-spacing: 0.08em; margin-top: 3px;
}
.stat-div { width:1px; background:rgba(45,90,142,0.4); align-self:stretch; margin:4px 0; }

/* ── NAV CARDS ── */
.nav-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 14px;
    margin-bottom: 1.5rem;
}

/* Wrapper để chứa card + link đè lên */
.nav-card-wrap {
    position: relative;
    display: block;
}

.nav-card {
    background: linear-gradient(145deg, #0d1f35, #091524);
    border-radius: 16px;
    padding: 1.8rem 1rem;
    text-align: center;
    cursor: pointer;
    transition: all 0.25s ease;
    position: relative;
    overflow: hidden;
    display: block;
    height: 100%;
}
.nav-card::after {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, transparent, var(--c), transparent);
    opacity: 0; transition: opacity 0.25s;
}
.nav-card-wrap:hover .nav-card::after { opacity: 1; }
.nav-card-wrap:hover .nav-card {
    transform: translateY(-6px);
}

.c1 .nav-card { border: 1px solid rgba(79,195,247,0.25); --c: #4fc3f7; }
.c2 .nav-card { border: 1px solid rgba(129,199,132,0.25); --c: #81c784; }
.c3 .nav-card { border: 1px solid rgba(255,183,77,0.25);  --c: #ffb74d; }
.c4 .nav-card { border: 1px solid rgba(240,98,146,0.25);  --c: #f06292; }
.c5 .nav-card { border: 1px solid rgba(206,147,216,0.25); --c: #ce93d8; }

.c1:hover .nav-card { border-color:#4fc3f7; box-shadow:0 10px 35px rgba(0,0,0,0.5),0 0 25px rgba(79,195,247,0.2); background:linear-gradient(145deg,#0f2a45,#0a1e35); }
.c2:hover .nav-card { border-color:#81c784; box-shadow:0 10px 35px rgba(0,0,0,0.5),0 0 25px rgba(129,199,132,0.2); background:linear-gradient(145deg,#0f2518,#0a1e12); }
.c3:hover .nav-card { border-color:#ffb74d; box-shadow:0 10px 35px rgba(0,0,0,0.5),0 0 25px rgba(255,183,77,0.2); background:linear-gradient(145deg,#25200f,#1e190a); }
.c4:hover .nav-card { border-color:#f06292; box-shadow:0 10px 35px rgba(0,0,0,0.5),0 0 25px rgba(240,98,146,0.2); background:linear-gradient(145deg,#25100f,#1e0c0a); }
.c5:hover .nav-card { border-color:#ce93d8; box-shadow:0 10px 35px rgba(0,0,0,0.5),0 0 25px rgba(206,147,216,0.2); background:linear-gradient(145deg,#1e0f25,#180a1e); }

.nav-icon  { font-size: 2.4rem; margin-bottom: 0.7rem; display: block; }
.nav-title {
    font-size: 15px; font-weight: 700; color: #cde4f5;
    margin-bottom: 8px; display: block;
}
.nav-desc  { font-size: 12px; color: #4a6a82; line-height: 1.6; display: block; }
.nav-arrow {
    display: block; margin-top: 12px;
    font-size: 12px; font-weight: 600; letter-spacing: 0.05em;
    opacity: 0; transition: opacity 0.25s;
}
.nav-card-wrap:hover .nav-arrow { opacity: 1; }
.c1 .nav-arrow { color: #4fc3f7; }
.c2 .nav-arrow { color: #81c784; }
.c3 .nav-arrow { color: #ffb74d; }
.c4 .nav-arrow { color: #f06292; }
.c5 .nav-arrow { color: #ce93d8; }

.footer {
    text-align: center; padding: 1.5rem 0 0.5rem;
    color: #2a4a62; font-size: 12px;
    border-top: 1px solid rgba(45,90,142,0.2); margin-top: 0.5rem;
}
.footer span { color: #3a6a8a; }
</style>
""", unsafe_allow_html=True)

# ── Dữ liệu ──
current_data = {}
total_records = 0
if os.path.exists("air_quality_data.csv"):
    try:
        df = pd.read_csv("air_quality_data.csv")
        total_records = len(df)
        if total_records > 0:
            current_data = df.iloc[-1].to_dict()
    except:
        pass

AQI_MAP = {
    1: ("Tốt","#2ecc71"), 2: ("Khá tốt","#f1c40f"),
    3: ("Trung bình","#e67e22"), 4: ("Kém","#e74c3c"), 5: ("Rất kém","#8e44ad"),
}

# ── Hero ──
st.markdown("""
<div class="hero-wrap">
    <div class="hero-glow"></div>
    <div class="hero-badge">🌬️ AI-Powered · Real-time Data · TP.HCM</div>
    <h1 class="hero-title">VN-<span>AirSense</span> AI</h1>
    <p class="hero-sub">Nền tảng dự báo ô nhiễm không khí & khuyến nghị sức khỏe đô thị</p>
</div>
""", unsafe_allow_html=True)

# ── Live bar ──
# Dùng cấu trúc Fragment bọc khu vực LIVE để người dùng chủ động tải lại dữ liệu LIVE nếu muốn mà không bị chuyển trang
@st.fragment
def show_live_bar():
    now_str = datetime.now().strftime('%H:%M:%S  ·  %d/%m/%Y')
    if current_data:
        aqi_val = int(current_data.get('OWM_AQI', 2))
        aqi_lbl, aqi_clr = AQI_MAP.get(aqi_val, ("N/A","#95a5a6"))
        st.markdown(f"""
        <div class="live-bar">
            <div class="live-dot"></div>
            <div class="live-label">LIVE</div>
            <div class="live-data">
                🌡️ <b>{current_data.get('Temperature')}°C</b> &nbsp;·&nbsp;
                💧 <b>{current_data.get('Humidity')}%</b> &nbsp;·&nbsp;
                💨 <b>{current_data.get('Wind_Speed')} m/s</b> &nbsp;·&nbsp;
                🔴 PM2.5: <b>{current_data.get('PM2_5','N/A')} µg/m³</b> &nbsp;·&nbsp;
                AQI: <span class="aqi-pill"
                    style="background:{aqi_clr}22;color:{aqi_clr};border:1px solid {aqi_clr}66;">
                    {aqi_val} — {aqi_lbl}</span>
            </div>
            <div class="live-time">🕐 {now_str}</div>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="live-bar">
            <div class="live-dot" style="background:#e74c3c;animation:none;"></div>
            <div class="live-label" style="color:#e74c3c;">OFFLINE</div>
            <div class="live-data">Chưa có dữ liệu. Hãy chạy <b>collect_data.py</b>.</div>
            <div class="live-time">🕐 {now_str}</div>
        </div>""", unsafe_allow_html=True)

show_live_bar()

# Khởi tạo nút Cập nhật thủ công nhỏ tinh tế (Nếu người dùng muốn cập nhật giờ hiện tại trên bar)
if st.button("🔄 Cập nhật thông số LIVE mới nhất", type="secondary", use_container_width=True):
    st.rerun()

# ── Stat bar ──
st.markdown(f"""
<div class="stat-bar">
    <div class="stat-item"><div class="stat-num">{total_records}</div><div class="stat-lbl">Lần thu thập</div></div>
    <div class="stat-div"></div>
    <div class="stat-item"><div class="stat-num">11</div><div class="stat-lbl">Quận theo dõi</div></div>
    <div class="stat-div"></div>
    <div class="stat-item"><div class="stat-num">30'</div><div class="stat-lbl">Cập nhật mỗi</div></div>
    <div class="stat-div"></div>
    <div class="stat-item"><div class="stat-num">24h</div><div class="stat-lbl">Dự báo tương lai</div></div>
    <div class="stat-div"></div>
    <div class="stat-item"><div class="stat-num">5</div><div class="stat-lbl">Nhóm người dùng</div></div>
</div>""", unsafe_allow_html=True)

# ── Nav Cards ──
cards = [
    ("/Du_lieu_thuc_te", "c1", "📊", "Dữ liệu thực tế",  "Biểu đồ AQI, PM2.5\ntheo thời gian thực"),
    ("/Du_bao_AI",       "c2", "🤖", "Dự báo AI",        "Cá nhân hóa theo\ntừng đối tượng người dùng"),
    ("/Du_bao_24h",      "c3", "⏰", "Dự báo 24h",       "Xu hướng từng giờ\n& cảnh báo thông minh"),
    ("/Ban_do",          "c4", "🗺️", "Bản đồ",           "Nhiệt đồ ô nhiễm\n& tuyến đường di chuyển"),
    ("/ChatBot",         "c5", "💬", "Chatbot AI",       "Trợ lý y tế ảo\ntheo bệnh nền & AQI"),
]

nav_html = '<div class="nav-grid">'
for href_url, cls, icon, title, desc in cards:
    desc_html = desc.replace('\n', '<br>')
    nav_html += f"""
    <a href="{href_url}" target="_self" style="text-decoration: none; color: inherit; display: block;">
        <div class="nav-card-wrap {cls}">
            <div class="nav-card">
                <span class="nav-icon">{icon}</span>
                <span class="nav-title">{title}</span>
                <span class="nav-desc">{desc_html}</span>
                <span class="nav-arrow">Vào trang →</span>
            </div>
        </div>
    </a>"""
nav_html += '</div>'

st.markdown(nav_html, unsafe_allow_html=True)

# ── Footer ──
st.markdown("""
<div class="footer">
    👨‍💻 <span>Huy Đặng</span> &nbsp;·&nbsp;
    🏫 <span>ĐH Nguyễn Tất Thành</span> &nbsp;·&nbsp;
    📅 <span>IT Solution Challenge 2026</span> &nbsp;·&nbsp;
    Powered by <span>Claude AI × OpenWeatherMap</span>
</div>""", unsafe_allow_html=True)