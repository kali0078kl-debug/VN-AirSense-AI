import streamlit as st
import pandas as pd
import numpy as np
import joblib, os, sys, requests
from datetime import datetime, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import aqi_info, health_advice, sidebar_info

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

st.set_page_config(page_title="Dự báo 24h", page_icon="⏰", layout="wide")

# ═══════════════════════════════════════════════════════
#  CSS
# ═══════════════════════════════════════════════════════
st.markdown("""
<style>
#MainMenu, footer { visibility: hidden; }

/* ── ĐỔI DUY NHẤT CHỮ "app" THÀNH "Trang chủ" TRÊN MENU ── */
[data-testid="stSidebarNav"] ul li:first-child span {
    font-size: 0 !important;
    color: transparent !important;
}
[data-testid="stSidebarNav"] ul li:first-child span::before {
    content: "Trang chủ" !important;
    font-size: 14px !important;
    color: #8ab4d4 !important;
    font-family: 'Inter', sans-serif !important;
    visibility: visible !important;
}
[data-testid="stSidebarNav"] ul li:first-child a[data-testid="stSidebarNavLinkActive"] span::before {
    color: #ffffff !important;
}
/* ────────────────────────────────────────────────────── */

.metric-card {
    background: linear-gradient(135deg, #1e3a5f, #0d1f33);
    border: 1px solid #2d5a8e; border-radius: 12px;
    padding: 1rem; text-align: center;
}
.metric-label { font-size: 12px; color: #8ab4d4; margin-bottom: 4px; }
.metric-value { font-size: 22px; font-weight: bold; color: #ffffff; }
.section-title {
    font-size: 16px; font-weight: 600; color: #8ab4d4;
    margin: 1.2rem 0 0.5rem;
    border-left: 3px solid #2d7dd2; padding-left: 10px;
}
.golden-card {
    background: linear-gradient(135deg, #1a2f1a, #0d200d);
    border: 1px solid #2ecc71; border-radius: 12px;
    padding: 1rem; text-align: center;
}
.warning-card {
    border-radius: 12px; padding: 1rem 1.2rem; margin-bottom: 0.6rem;
    border-left: 4px solid var(--c);
}
.slot-card {
    border-radius: 10px; padding: 0.8rem 1rem; margin-bottom: 0.5rem;
}
.weather-now {
    background: linear-gradient(135deg, #0d2137, #091524);
    border: 1px solid rgba(79,195,247,0.3); border-radius: 16px;
    padding: 1.2rem 1.5rem; margin-bottom: 1rem;
}
.remind-card {
    border-radius: 12px; padding: 0.8rem 1.2rem; margin-bottom: 0.5rem;
    display: flex; align-items: flex-start; gap: 10px;
}
.area-badge {
    display: inline-block;
    background: rgba(79,195,247,0.12); border: 1px solid rgba(79,195,247,0.35);
    color: #4fc3f7; font-size: 13px; font-weight: 600;
    padding: 4px 14px; border-radius: 20px; margin-bottom: 0.8rem;
}
[data-testid="stSelectbox"] > div > div {
    background: #0d1f35 !important;
    border: 1px solid rgba(45,90,142,0.5) !important;
    border-radius: 10px !important;
    color: #cde4f5 !important;
}
</style>
""", unsafe_allow_html=True)

sidebar_info()

# ═══════════════════════════════════════════════════════
#  CONSTANTS
# ═══════════════════════════════════════════════════════
OWM_KEY = "6ae910144596d6a30cd7ca89fe35d6ed"
OWM_CURRENT = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST = "https://api.openweathermap.org/data/2.5/forecast"

AREAS = {
    "📍 Trung tâm TP.HCM (mặc định)":      (10.7769, 106.7009),
    "🏙️ Quận 1 — Bến Nghé / Bến Thành":   (10.7731, 106.7030),
    "🏙️ Quận 3 — Võ Thị Sáu / Nguyễn Đình Chiểu": (10.7756, 106.6907),
    "🏙️ Quận 4 — Khánh Hội / Xóm Chiếu":  (10.7581, 106.7030),
    "🏙️ Quận 5 — Chợ Lớn / Châu Văn Liêm":(10.7553, 106.6631),
    "🏙️ Quận 6 — Phú Lâm / Bình Tiên":    (10.7467, 106.6344),
    "🏙️ Quận 7 — Phú Mỹ Hưng / Tân Thuận":(10.7319, 106.7218),
    "🏙️ Quận 8 — Xóm Củi / Phạm Thế Hiển":(10.7236, 106.6706),
    "🏙️ Quận 10 — Tân Định / Ba Tháng Hai":(10.7745, 106.6667),
    "🏙️ Quận 11 — Phú Thọ Hòa / Lạc Long Quân": (10.7633, 106.6544),
    "🏙️ Quận 12 — Thạnh Xuân / An Phú Đông": (10.8677, 106.6652),
    "🏙️ Bình Thạnh — Thanh Đa / Bình Quới":(10.8119, 106.7130),
    "🏙️ Gò Vấp — Hạnh Thông Tây / Quang Trung": (10.8383, 106.6655),
    "🏙️ Tân Bình — Chợ Tân Bình / Trường Chinh": (10.8017, 106.6517),
    "🏙️ Tân Phú — Sơn Kỳ / Tân Quý":      (10.7906, 106.6283),
    "🏙️ Phú Nhuận — Phan Xích Long / Nguyễn Kiệm": (10.7994, 106.6820),
    "🏙️ Bình Tân — Bình Trị Đông / An Lạc":(10.7636, 106.6047),
    "🌆 TP Thủ Đức — Linh Xuân (trung tâm)":(10.8700, 106.7716),
    "🌆 TP Thủ Đức — Thảo Điền (cũ Q.2)":  (10.7874, 106.7500),
    "🌆 TP Thủ Đức — An Phú / Thủ Thiêm (cũ Q.2)": (10.7867, 106.7417),
    "🌆 TP Thủ Đức — Long Bình / Long Thạnh Mỹ (cũ Q.9)": (10.8454, 106.7952),
    "🌆 TP Thủ Đức — Hiệp Phú / Tăng Nhơn Phú (cũ Q.9)": (10.8300, 106.7800),
    "🌆 TP Thủ Đức — Bình Thọ / Trường Thọ (cũ Q.Thủ Đức)": (10.8550, 106.7600),
    "🌆 TP Thủ Đức — Linh Đông / Tam Bình (cũ Q.Thủ Đức)":  (10.8620, 106.7500),
    "📌 An Phú Đông — Quận 12":            (10.8797, 106.6997),
    "🌿 Bình Chánh — Tân Túc / Bình Chánh":(10.6861, 106.5831),
    "🌿 Nhà Bè — Phước Kiển / Phú Xuân":   (10.6847, 106.7414),
    "🌿 Hóc Môn — Tân Hiệp / Hóc Môn":     (10.8911, 106.5950),
    "🌿 Củ Chi — Củ Chi / Tân Thạnh Đông":  (11.0040, 106.4980),
    "🌿 Cần Giờ — Cần Thạnh / Tam Thôn Hiệp": (10.4118, 106.9573),
    "🏥 BV Chợ Rẫy — Quận 5":              (10.7545, 106.6601),
    "🏥 BV Nhi Đồng 1 — Quận 10":          (10.7750, 106.6680),
    "✈️ Sân bay Tân Sơn Nhất — Tân Bình":  (10.8181, 106.6520),
    "🎓 ĐH Quốc Gia — Linh Trung, TP Thủ Đức": (10.8703, 106.8031),
    "🎓 ĐH Nguyễn Tất Thành — Quận 4":     (10.7609, 106.7023),
    "🛍️ Vincom Đồng Khởi — Quận 1":        (10.7767, 106.7031),
    "🛍️ Aeon Mall Bình Tân":               (10.7430, 106.6140),
    "🏖️ Bãi biển Cần Giờ":                 (10.3833, 106.9500),
    "🌳 Công viên Gia Định — Gò Vấp":       (10.8150, 106.6900),
}

SAFE_THRESHOLD = {
    "🌍 Tất cả mọi người": 3,
    "🏍️ Shipper / Lao động ngoài trời": 2,
    "👴 Người cao tuổi": 2,
    "👶 Trẻ em": 2,
    "🎓 Sinh viên / Học sinh": 3,
    "💪 Người tập thể thao": 2,
}

# ═══════════════════════════════════════════════════════
#  HÀM GỌI API
# ═══════════════════════════════════════════════════════
@st.cache_data(ttl=1800)
def fetch_weather_current(lat, lon):
    try:
        r = requests.get(OWM_CURRENT, params={"lat": lat, "lon": lon, "appid": OWM_KEY, "units": "metric", "lang": "vi"}, timeout=8)
        if r.status_code == 200: return r.json()
    except: pass
    return None

@st.cache_data(ttl=1800)
def fetch_weather_forecast(lat, lon):
    try:
        r = requests.get(OWM_FORECAST, params={"lat": lat, "lon": lon, "appid": OWM_KEY, "units": "metric", "lang": "vi"}, timeout=8)
        if r.status_code == 200: return r.json()
    except: pass
    return None

def weather_icon(condition_id):
    if condition_id >= 800:
        return {800:"☀️", 801:"🌤️", 802:"⛅", 803:"🌥️", 804:"☁️"}.get(condition_id, "🌥️")
    elif condition_id >= 700: return "🌫️"
    elif condition_id >= 500: return "🌧️"
    elif condition_id >= 200: return "⛈️"
    return "🌡️"

def rain_mm_from_item(item):
    return item.get("rain", {}).get("3h", 0.0)

def build_reminders(current_w, forecast_list, area_name):
    reminders = []
    if not current_w: return reminders
    temp = current_w["main"]["temp"]
    hum  = current_w["main"]["humidity"]
    
    if temp >= 35:
        reminders.append(("☀️", "#e67e22", "#1f1200", f"Nắng nóng {temp:.0f}°C — <b>Hạn chế ra đường khung giờ trưa nắng gắt.</b>"))
    if hum >= 85:
        reminders.append(("💧", "#4fc3f7", "#0a1f2e", f"Độ ẩm cao {hum}% — Không khí oi bước, nhớ uống nhiều nước."))
    return reminders

# ═══════════════════════════════════════════════════════
#  LOAD MODEL
# ═══════════════════════════════════════════════════════
@st.cache_resource
def load_model():
    if os.path.exists("airsense_model.pkl"):
        data = joblib.load("airsense_model.pkl")
        if isinstance(data, dict): return (data['model'], data.get('features', []))
        return data, []
    return None, []

model, trained_features = load_model()
if model is None:
    st.error("❌ Chưa có mô hình AI. Hãy chạy train_ai.py trước!")
    st.stop()

# ═══════════════════════════════════════════════════════
#  INTERFACES
# ═══════════════════════════════════════════════════════
col_area, col_user = st.columns([3, 2])
with col_area:
    st.markdown("**📍 Chọn khu vực**")
    area_name = st.selectbox("Địa điểm:", options=list(AREAS.keys()), index=0, label_visibility="collapsed")
    lat, lon = AREAS[area_name]
    st.markdown(f'<div class="area-badge">📌 {area_name.split("—")[0].strip()} &nbsp;·&nbsp; {lat:.4f}°N, {lon:.4f}°E</div>', unsafe_allow_html=True)

with col_user:
    st.markdown("**👤 Xem dự báo cho**")
    user_type = st.selectbox("Đối tượng:", ["🌍 Tất cả mọi người", "🏍️ Shipper / Lao động ngoài trời", "👴 Người cao tuổi", "👶 Trẻ em", "🎓 Sinh viên / Học sinh", "💪 Người tập thể thao"], label_visibility="collapsed")

safe_limit = SAFE_THRESHOLD.get(user_type, 3)
now = datetime.now()

with st.spinner("🌐 Đang kết nối API khí tượng đô thị..."):
    current_w  = fetch_weather_current(lat, lon)
    forecast_w = fetch_weather_forecast(lat, lon)

base_pm25, base_pm10, base_no2, base_co = 16.0, 24.0, 12.0, 380.0
if current_w:
    try:
        aq_now = requests.get(f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={OWM_KEY}", timeout=5).json()
        comp_now = aq_now['list'][0]['components']
        base_pm25 = float(comp_now.get('pm2_5', 16.0))
        base_pm10 = float(comp_now.get('pm10', 24.0))
        base_no2  = float(comp_now.get('no2', 12.0))
        base_co   = float(comp_now.get('co', 380.0))
    except: pass

if current_w:
    temp, hum, pres, wind = current_w["main"]["temp"], current_w["main"]["humidity"], current_w["main"]["pressure"], current_w["wind"]["speed"]
    base_temp, base_hum, base_pres, base_wind = temp, hum, pres, wind
    st.markdown(f"""
    <div class="weather-now">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
            <div>
                <div style="font-size:13px;color:#4fc3f7;font-weight:600;margin-bottom:4px;">🌐 Thời tiết thực tế — {area_name.split('—')[0].strip()}</div>
                <div style="font-size:2rem;font-weight:700;color:#fff;">{weather_icon(current_w["weather"][0]["id"])} {temp:.1f}°C</div>
                <div style="font-size:14px;color:#8ab4d4;margin-top:4px;">{current_w["weather"][0]["description"].capitalize()}</div>
            </div>
            <div style="display:flex;gap:24px;flex-wrap:wrap;">
                <div style="text-align:center;"><div style="font-size:20px;">💧</div><div style="font-size:16px;font-weight:700;color:#fff;">{hum}%</div><div style="font-size:11px;color:#4a6a82;">Độ ẩm</div></div>
                <div style="text-align:center;"><div style="font-size:20px;">💨</div><div style="font-size:16px;font-weight:700;color:#fff;">{wind:.1f} m/s</div><div style="font-size:11px;color:#4a6a82;">Gió</div></div>
                <div style="text-align:center;"><div style="font-size:20px;">📊</div><div style="font-size:16px;font-weight:700;color:#fff;">{pres} hPa</div><div style="font-size:11px;color:#4a6a82;">Áp suất</div></div>
            </div>
        </div>
    </div>""", unsafe_allow_html=True)
else:
    base_temp, base_hum, base_pres, base_wind = 30.0, 75.0, 1010.0, 2.0

forecast_list = forecast_w.get("list", []) if forecast_w else []
reminders = build_reminders(current_w, forecast_list, area_name.split("—")[0].strip())
if reminders:
    st.markdown('<div class="section-title">💡 Lời nhắc hôm nay</div>', unsafe_allow_html=True)
    for emoji, clr, bg, msg in reminders:
        st.markdown(f"""<div class="remind-card" style="background:{bg};border:1px solid {clr}44;border-left:4px solid {clr};">
            <span style="font-size:1.4rem;">{emoji}</span><span style="color:#cde4f5;font-size:14px;line-height:1.6;">{msg}</span>
        </div>""", unsafe_allow_html=True)

st.markdown("---")

weather_by_hour = {}
if forecast_list:
    for item in forecast_list:
        dt = datetime.fromtimestamp(item["dt"])
        if dt <= now + timedelta(hours=24):
            weather_by_hour[dt.strftime('%H:%M')] = {
                "temp": item["main"]["temp"], "hum": item["main"]["humidity"], "wind": item["wind"]["speed"],
                "cid": item["weather"][0]["id"], "desc": item["weather"][0]["description"], "rain": rain_mm_from_item(item)
            }

labels, preds, colors_list, labels_list = [], [], [], []
weather_temps, weather_rains, weather_icons_list = [], [], []

# ── THUẬT TOÁN ĐỒNG BỘ NỘI SUY ĐỘNG CHU KỲ NGÀY/ĐÊM TPHCM V2 ──
for h in range(24):
    ft = now + timedelta(hours=h)
    ft_str = ft.strftime('%H:%M')
    fh = ft.hour
    fd_weekday = ft.weekday()

    wh = None
    if weather_by_hour:
        best_key, best_diff = None, 9999
        for k, v in weather_by_hour.items():
            diff = abs((datetime.strptime(k, '%H:%M').replace(year=ft.year, month=ft.month, day=ft.day) - ft).total_seconds() / 60)
            if diff < best_diff: best_diff, best_key = diff, k
        if best_diff <= 120: wh = weather_by_hour[best_key]

    if wh:
        t, hh, w, rain_h, cid_h = wh["temp"], wh["hum"], wh["wind"], wh["rain"], wh["cid"]
    else:
        temp_off = 3.5 * np.sin(np.pi * (fh-6)/9) if 6<=fh<=15 else -2.5
        t, hh, w, rain_h, cid_h = round(base_temp + temp_off, 1), round(base_hum), round(base_wind), 0, 800

    # ĐÃ FIX: Chuyển cú pháp giờ 16h30 thành số nguyên chuẩn Python (16 <= fh <= 18)
    if 23 <= fh or fh <= 4:
        traffic_factor = 0.45  # Đêm khuya xe nghỉ, không khí trong lành
    elif (7 <= fh <= 9) or (16 <= fh <= 18):
        traffic_factor = 2.25  # Cao điểm kẹt xe đi làm và tan tầm
    elif (11 <= fh <= 13):
        traffic_factor = 1.95  # Trưa nắng sinh Ozone cục bộ
    else:
        traffic_factor = 1.25  # Giờ hành chính bình thường

    if fd_weekday >= 5: traffic_factor *= 0.8

    h_pm25 = max(5.0, base_pm25 * traffic_factor)
    h_pm10 = max(8.0, base_pm10 * traffic_factor)
    h_no2  = max(2.0, base_no2 * traffic_factor)
    h_co   = max(100.0, base_co * traffic_factor)

    input_vals = [t, hh, base_pres, w, fh, now.month, fd_weekday, h_pm25, h_pm10, h_no2, h_co]
    input_feat = ['Temperature','Humidity','Pressure','Wind_Speed','Hour','Month','Day','PM2_5','PM10','NO2','CO']
    
    if trained_features:
        use_vals = [input_vals[input_feat.index(f)] if f in input_feat else 0.0 for f in trained_features]
        X = pd.DataFrame([use_vals], columns=trained_features)
    else:
        X = pd.DataFrame([input_vals], columns=input_feat)
        
    p = float(np.clip(model.predict(X)[0], 1.0, 5.0))

    lbl, icon, color, _ = aqi_info(p)
    labels.append(ft_str)
    preds.append(round(p, 2))
    colors_list.append(color)
    labels_list.append(lbl)
    weather_temps.append(round(t, 1))
    weather_rains.append(round(rain_h, 1))
    weather_icons_list.append(weather_icon(cid_h))

# ═══════════════════════════════════════════════════════
#  CẢNH BÁO THÔNG MINH
# ═══════════════════════════════════════════════════════
bad_hours = [(labels[i], preds[i], labels_list[i]) for i in range(24) if preds[i] >= safe_limit]
if bad_hours:
    st.markdown('<div class="section-title">⚠️ Cảnh báo AQI thông minh (Chọn lọc mốc trọng điểm)</div>', unsafe_allow_html=True)
    filtered_warnings = []
    last_label = ""
    for lbl_h, p_h, label_h in bad_hours:
        if label_h != last_label or "08:" in lbl_h or "12:" in lbl_h or "17:" in lbl_h:
            filtered_warnings.append((lbl_h, p_h, label_h))
            last_label = label_h

    for lbl_h, p_h, label_h in filtered_warnings[:7]:
        _, _, clr, bg = aqi_info(p_h)
        if "Shipper" in user_type: msg = f"🏍️ Khung {lbl_h}: AQI {p_h:.1f} ({label_h}) — Bắt buộc đeo N95, có thể nghỉ ngắn giữa ca."
        elif "cao tuổi" in user_type or "Trẻ em" in user_type: msg = f"👵 Khung {lbl_h}: AQI {p_h:.1f} ({label_h}) — Không vận động mạnh ngoài trời, đóng bớt cửa lộ."
        else: msg = f"🌍 Khung {lbl_h}: AQI {p_h:.1f} ({label_h}) — Không khí ô nhiễm cục bộ, đeo khẩu trang khi ra đường."
        st.markdown(f'<div class="warning-card" style="--c:{clr};background:{bg};border-color:{clr};"><span style="color:{clr};font-weight:600;">{msg}</span></div>', unsafe_allow_html=True)
else:
    st.success(f"✅ 24 giờ tới không khí luôn mát mẻ và an toàn cho **{user_type}**.")

# ═══════════════════════════════════════════════════════
#  KHUNG GIỜ VÀNG
# ═══════════════════════════════════════════════════════
st.markdown('<div class="section-title">⭐ Khung giờ vàng — Thời điểm tốt nhất ra ngoài</div>', unsafe_allow_html=True)
sorted_idx = sorted(range(24), key=lambda i: (preds[i], weather_rains[i]))
golden, used = [], set()
for idx in sorted_idx:
    if idx not in used and len(golden) < 3:
        group = [idx]
        for d in [-1, 1]:
            nidx = (idx+d) % 24
            if nidx in sorted_idx[:10] and nidx not in used: group.append(nidx)
        group = sorted(set(group))
        for g in group: used.add(g)
        golden.append((labels[group[0]], labels[group[-1]], float(np.mean([preds[x] for x in group])), float(np.mean([weather_rains[x] for x in group]))))

gcols = st.columns(3)
ranks = ["🥇 Tốt nhất", "🥈 Tốt thứ 2", "🥉 Tốt thứ 3"]
for i, (col, (st_t, en_t, avg_p, avg_rain)) in enumerate(zip(gcols, golden)):
    lbl, _, clr, _ = aqi_info(avg_p)
    with col:
        st.markdown(f"""<div class="golden-card">
            <div style="font-size:11px;color:#2ecc71;font-weight:600;margin-bottom:4px;">{ranks[i]}</div>
            <div style="font-size:1.5rem;font-weight:700;color:#fff;">{st_t if st_t==en_t else f"{st_t}–{en_t}"}</div>
            <div style="font-size:13px;color:{clr};margin-top:4px;">AQI {avg_p:.1f} — {lbl}</div>
            <div style="font-size:11px;color:#4a6a82;margin-top:6px;">Ưu tiên ra ngoài ✓</div>
        </div>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════
#  METRICS TOTAL
# ═══════════════════════════════════════════════════════
st.markdown("---")
c1, c2, c3, c4, c5 = st.columns(5)
with c1: st.markdown(f'<div class="metric-card"><div class="metric-label">😰 AQI Cao nhất</div><div class="metric-value" style="color:{colors_list[int(np.argmax(preds))]};">{labels[int(np.argmax(preds))]}</div><div class="metric-label">AQI {np.max(preds):.1f}</div></div>', unsafe_allow_html=True)
with c2: st.markdown(f'<div class="metric-card"><div class="metric-label">😊 AQI Thấp nhất</div><div class="metric-value" style="color:{colors_list[int(np.argmin(preds))]};">{labels[int(np.argmin(preds))]}</div><div class="metric-label">AQI {np.min(preds):.1f}</div></div>', unsafe_allow_html=True)
with c3: st.markdown(f'<div class="metric-card"><div class="metric-label">📊 AQI Trung bình</div><div class="metric-value" style="color:{aqi_info(np.mean(preds))[2]};">{np.mean(preds):.1f}</div><div class="metric-label">{aqi_info(np.mean(preds))[0]}</div></div>', unsafe_allow_html=True)
with c4: st.markdown(f'<div class="metric-card"><div class="metric-label">✅ Giờ an toàn</div><div class="metric-value">{sum(1 for p in preds if p < safe_limit)}/24</div><div class="metric-label">Giờ thoải mái</div></div>', unsafe_allow_html=True)
with c5: st.markdown(f'<div class="metric-card"><div class="metric-label">🌧️ Tổng lượng mưa</div><div class="metric-value" style="color:#4fc3f7;">{sum(weather_rains):.1f} mm</div><div class="metric-label">Trong 24h</div></div>', unsafe_allow_html=True)

# ── Biểu đồ Plotly ──
st.markdown('<div class="section-title">📈 Biểu đồ AQI & Thời tiết 24h</div>', unsafe_allow_html=True)
if HAS_PLOTLY:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.6, 0.4], subplot_titles=("AQI biến thiên theo giờ sinh hoạt đô thị", "Nhiệt độ khí quyển & Lượng mưa"), vertical_spacing=0.08)
    fig.add_trace(go.Bar(x=labels, y=preds, marker_color=colors_list, text=[f"{p:.1f}" for p in preds], textposition='outside', name="AQI dự báo"), row=1, col=1)
    fig.add_hline(y=safe_limit, line_dash="dash", line_color="#e67e22", line_width=1.5, row=1, col=1)
    fig.add_trace(go.Scatter(x=labels, y=weather_temps, mode='lines+markers', line=dict(color="#ff8a65", width=2), name="Nhiệt độ (°C)"), row=2, col=1)
    fig.add_trace(go.Bar(x=labels, y=weather_rains, marker_color="rgba(79,195,247,0.55)", name="Mưa (mm)"), row=2, col=1)
    fig.update_layout(template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(13,31,51,0.5)', height=520, margin=dict(l=10,r=10,t=40,b=10), showlegend=True)
    st.plotly_chart(fig, use_container_width=True)

# ── Timeline từng giờ ──
st.markdown('<div class="section-title">🕐 Timeline thời tiết từng giờ</div>', unsafe_allow_html=True)
timeline_html = '<div style="display:flex;gap:10px;overflow-x:auto;padding-bottom:8px;">'
for i in range(24):
    aqi_p = preds[i]
    _, _, aclr, abg = aqi_info(aqi_p)
    timeline_html += f"""<div style="min-width:75px;text-align:center;background:{abg};border:1px solid {aclr}55;border-radius:10px;padding:8px 4px;">
        <div style="font-size:11px;color:#8ab4d4;">{labels[i]}</div>
        <div style="font-size:1.4rem;">{weather_icons_list[i]}</div>
        <div style="font-size:13px;font-weight:700;color:{aclr};">AQI {aqi_p:.1f}</div>
        <div style="font-size:12px;color:#4fc3f7;">{weather_temps[i]}°C</div>
    </div>"""
timeline_html += '</div>'
st.markdown(timeline_html, unsafe_allow_html=True)

# ── BẢNG CHI TIẾT ──
st.markdown('<div class="section-title">📋 Bảng dự báo chi tiết 24 giờ</div>', unsafe_allow_html=True)
forecast_df = pd.DataFrame({'Giờ': labels, 'Nhiệt độ': [f"{x}°C" for x in weather_temps], 'Mưa (mm)': weather_rains, 'AQI dự báo': preds, 'Mức độ ảnh hưởng': labels_list, 'Khuyến nghị': [health_advice(p) for p in preds]})
st.dataframe(forecast_df, use_container_width=True, hide_index=True)
st.caption(f"📡 Dữ liệu từ OpenWeatherMap API · Vị trí: {lat:.4f}°N, {lon:.4f}°E · Cập nhật: {now.strftime('%H:%M %d/%m/%Y')}")