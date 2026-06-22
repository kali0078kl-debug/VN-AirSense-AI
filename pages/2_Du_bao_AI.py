import streamlit as st
import pandas as pd
import numpy as np
import joblib, os, sys, requests
from datetime import datetime
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import aqi_info, health_advice, sidebar_info

try:
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

st.set_page_config(page_title="Du bao AI", page_icon="🤖", layout="wide")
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

.section-title {
    font-size: 15px; font-weight: 600; color: #8ab4d4;
    margin: 1.2rem 0 0.8rem;
    border-left: 3px solid #2d7dd2; padding-left: 10px;
}
.aqi-box { border-radius: 16px; padding: 2rem; text-align: center; margin: 1rem 0; }
.user-card {
    background: linear-gradient(145deg, #0d1f35, #091524);
    border: 1px solid rgba(45,90,142,0.3);
    border-radius: 12px; padding: 1rem 1.2rem; margin-bottom: 0.8rem;
}
.advice-box {
    border-radius: 12px; padding: 1.2rem 1.5rem; margin: 0.5rem 0;
    border-left: 4px solid var(--c);
    background: linear-gradient(90deg, rgba(255,255,255,0.03), transparent);
}
.metric-card {
    background: linear-gradient(145deg, #0d1f35, #091524);
    border: 1px solid rgba(45,90,142,0.3);
    border-radius: 12px; padding: 1rem; text-align: center;
}
.metric-label { font-size: 12px; color: #8ab4d4; margin-bottom: 4px; }
.metric-value { font-size: 22px; font-weight: bold; color: #fff; }
.location-card {
    background: linear-gradient(135deg, #0a1f35, #091a2e);
    border: 1px solid rgba(79,195,247,0.3);
    border-radius: 12px; padding: 1rem 1.2rem; margin-bottom: 0.8rem;
}
</style>
""", unsafe_allow_html=True)

sidebar_info()

OWM_KEY = "6ae910144596d6a30cd7ca89fe35d6ed"

USER_PROFILES = {
    "🏍️ Shipper / Người lao động ngoài trời": {
        "color": "#ff7043", "warning_aqi": 2,
        "desc": "Làm việc ngoài trời 6-8 tiếng/ngày, tiếp xúc liên tục với không khí",
        "advices": {
            1: "✅ Không khí tốt. Có thể làm việc bình thường, không cần khẩu trang đặc biệt.",
            2: "🟡 Nên đeo khẩu trang vải khi di chuyển. Uống đủ nước, nghỉ ngơi ở nơi thoáng.",
            3: "🟠 CẢNH BÁO: Bắt buộc đeo khẩu trang N95. Thay mỗi 4 tiếng. Nghỉ trong nhà.",
            4: "🔴 NGUY HIỂM: Không làm ngoài trời hơn 2 tiếng. Đeo N95 + kính bảo hộ.",
            5: "🟣 CỰC KỲ NGUY HIỂM: Dừng làm ngoài trời. Nếu bắt buộc, giới hạn 30 phút/lần.",
        }
    },
    "👴 Người cao tuổi (trên 60 tuổi)": {
        "color": "#ffd54f", "warning_aqi": 2,
        "desc": "Hệ miễn dịch và hô hấp yếu hơn, nhạy cảm với ô nhiễm không khí",
        "advices": {
            1: "✅ Không khí tốt. Có thể đi dạo, tập thể dục nhẹ ngoài trời bình thường.",
            2: "🟡 Hạn chế hoạt động mạnh ngoài trời. Nên tập trong nhà vào buổi sáng.",
            3: "🟠 Không nên ra ngoài. Đóng cửa sổ, dùng quạt lọc không khí.",
            4: "🔴 Ở trong nhà hoàn toàn. Gọi bác sĩ nếu thấy khó thở.",
            5: "🟣 Không ra ngoài. Đóng kín cửa. Liên hệ người thân hỗ trợ.",
        }
    },
    "👶 Trẻ em (dưới 12 tuổi)": {
        "color": "#81c784", "warning_aqi": 2,
        "desc": "Phổi đang phát triển, hít thở nhiều hơn người lớn theo tỷ lệ cơ thể",
        "advices": {
            1: "✅ Không khí trong lành. Trẻ có thể vui chơi ngoài trời thoải mái.",
            2: "🟡 Hạn chế vận động mạnh ngoài trời. Tránh giờ cao điểm giao thông.",
            3: "🟠 Không cho trẻ chơi ngoài. Hủy hoạt động thể thao ngoài trời.",
            4: "🔴 Giữ trẻ trong nhà. Theo dõi nếu trẻ ho hoặc khó thở.",
            5: "🟣 Cực kỳ nguy hiểm. Đến cơ sở y tế nếu trẻ có triệu chứng.",
        }
    },
    "🤰 Phụ nữ mang thai": {
        "color": "#f48fb1", "warning_aqi": 2,
        "desc": "Ô nhiễm không khí ảnh hưởng đến cả mẹ và thai nhi đang phát triển",
        "advices": {
            1: "✅ Không khí tốt. Có thể đi bộ nhẹ ngoài trời.",
            2: "🟡 Hạn chế ra ngoài giờ cao điểm. Đeo khẩu trang.",
            3: "🟠 Hạn chế ra ngoài. Tránh khu vực đông xe. Tham khảo bác sĩ.",
            4: "🔴 Ở trong nhà. Mức này ảnh hưởng đến thai nhi.",
            5: "🟣 Không ra ngoài. Gọi bác sĩ nếu khó thở hoặc chóng mặt.",
        }
    },
    "🎓 Sinh viên / Người đi học": {
        "color": "#4fc3f7", "warning_aqi": 3,
        "desc": "Di chuyển hàng ngày, thường xuyên ở ngoài trời và trong phòng học",
        "advices": {
            1: "✅ Không khí tốt. Đi học bình thường, không cần lo.",
            2: "🟡 Đeo khẩu trang khi đi xe. Tránh đứng gần xe nhả khói.",
            3: "🟠 Đeo N95 khi di chuyển. Hạn chế ở ngoài lâu.",
            4: "🔴 Đeo khẩu trang bắt buộc. Nên học online nếu được.",
            5: "🟣 Ở nhà học online. Nếu phải đến trường, di chuyển nhanh nhất.",
        }
    },
    "💪 Người tập thể thao": {
        "color": "#ce93d8", "warning_aqi": 2,
        "desc": "Tập ngoài trời làm tăng nhịp thở, hít nhiều không khí hơn 10-20 lần",
        "advices": {
            1: "✅ Điều kiện lý tưởng để tập ngoài trời!",
            2: "🟡 Có thể tập nhẹ. Tránh tập cường độ cao trên 1 tiếng.",
            3: "🟠 Chuyển vào tập trong nhà. Nếu bắt buộc, giảm cường độ 50%.",
            4: "🔴 Không tập ngoài. Tập trong phòng đóng cửa.",
            5: "🟣 Hoãn tất cả hoạt động ngoài trời.",
        }
    },
}

# ── Load model ──
@st.cache_resource
def load_model():
    if os.path.exists("airsense_model.pkl"):
        data = joblib.load("airsense_model.pkl")
        if isinstance(data, dict):
            return (data['model'], data.get('mae'), data.get('r2'),
                    data.get('features', []), data.get('has_pm_data', False),
                    data.get('model_name', 'Random Forest'),
                    data.get('trained_at', ''), data.get('n_real_rows', 0))
        return data, None, None, [], False, 'Random Forest', '', 0
    return None, None, None, [], False, 'Random Forest', '', 0

model, mae, r2, features, has_pm, model_name, trained_at, n_real = load_model()

# ── Lấy thời tiết thực từ địa điểm ──
@st.cache_data(ttl=1800)
def get_weather_by_location(query):
    try:
        geo = requests.get(
            f"http://api.openweathermap.org/geo/1.0/direct"
            f"?q={query},Vietnam&limit=1&appid={OWM_KEY}", timeout=8).json()
        if not geo:
            return None, None, None
        lat, lon = geo[0]['lat'], geo[0]['lon']
        name = geo[0].get('local_names', {}).get('vi', geo[0]['name'])

        w = requests.get(
            f"http://api.openweathermap.org/data/2.5/weather"
            f"?lat={lat}&lon={lon}&appid={OWM_KEY}&units=metric", timeout=8).json()

        aq = requests.get(
            f"http://api.openweathermap.org/data/2.5/air_pollution"
            f"?lat={lat}&lon={lon}&appid={OWM_KEY}", timeout=8).json()
        comp = aq['list'][0]['components']

        return name, {
            'temp':     w['main']['temp'],
            'humidity': w['main']['humidity'],
            'pressure': w['main']['pressure'],
            'wind':     w['wind']['speed'],
            'pm25':     round(comp.get('pm2_5', 0), 1),
            'pm10':     round(comp.get('pm10', 0), 1),
            'no2':      round(comp.get('no2', 0), 1),
            'co':       round(comp.get('co', 0), 1),
        }, lat
    except:
        return None, None, None

# ══════════════════════════════════════════════
st.title("🤖 Dự báo AQI theo Đối tượng")
st.markdown("AI dự báo & khuyến nghị **cá nhân hóa** — tích hợp **dữ liệu thời tiết thực** từ địa điểm bất kỳ")
st.divider()

if model is None:
    st.error("❌ Chưa có mô hình AI. Hãy chạy train_ai.py trước!")
    st.stop()

# ── Thông tin model ──
col_m1, col_m2, col_m3, col_m4 = st.columns(4)
with col_m1:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">🤖 Model AI</div>
        <div style="font-size:14px;font-weight:600;color:#4fc3f7;">{model_name}</div>
    </div>""", unsafe_allow_html=True)
with col_m2:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">📏 Sai số MAE</div>
        <div class="metric-value">{mae:.3f}</div>
    </div>""", unsafe_allow_html=True)
with col_m3:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">🎯 Độ chính xác R²</div>
        <div class="metric-value">{r2*100:.1f}%</div>
    </div>""", unsafe_allow_html=True)
with col_m4:
    pm_badge = "✅ Có PM2.5/PM10" if has_pm else "⚠️ Chưa có PM"
    pm_clr   = "#2ecc71" if has_pm else "#e67e22"
    st.markdown(f"""<div class="metric-card">
        <div class="metric-label">📊 Dữ liệu thật</div>
        <div style="font-size:14px;font-weight:600;color:{pm_clr};">{pm_badge}</div>
        <div class="metric-label">{n_real} dòng thực tế</div>
    </div>""", unsafe_allow_html=True)

st.markdown("---")

# ── Khởi tạo bộ nhớ Session State điều khiển Sliders đồng bộ ──
if 'loc_data_dict' not in st.session_state:
    st.session_state['loc_data_dict'] = None
if 'loc_name_str' not in st.session_state:
    st.session_state['loc_name_str'] = ""

# ── Chọn đối tượng + nhập địa điểm ──
col_u, col_loc = st.columns([1, 1])
with col_u:
    st.markdown('<div class="section-title">👤 Chọn đối tượng người dùng</div>',
                unsafe_allow_html=True)
    selected_user = st.selectbox("", list(USER_PROFILES.keys()),
                                 label_visibility="collapsed")
    profile = USER_PROFILES[selected_user]
    st.markdown(f"""
    <div class="user-card" style="border-left:3px solid {profile['color']};">
        <div style="font-size:13px;color:#8ab4d4;">📋 Đặc điểm:</div>
        <div style="font-size:13px;color:#cde4f5;margin-top:4px;">{profile['desc']}</div>
    </div>""", unsafe_allow_html=True)

with col_loc:
    st.markdown('<div class="section-title">📍 Lấy thông số thực từ địa điểm</div>',
                unsafe_allow_html=True)
    loc_col, btn_col = st.columns([3, 1])
    with loc_col:
        location_input = st.text_input("", placeholder="VD: Quận 1, Bình Thạnh, Thủ Đức, Hà Nội...",
                                        label_visibility="collapsed")
    with btn_col:
        fetch_btn = st.button("📡 Lấy dữ liệu", use_container_width=True)

    if fetch_btn and location_input:
        with st.spinner("Đang lấy dữ liệu thực tế..."):
            loc_name, location_data, _ = get_weather_by_location(location_input)
            if location_data:
                st.session_state['loc_data_dict'] = location_data
                st.session_state['loc_name_str'] = loc_name
                st.rerun() # ÉP TRÌNH DUYỆT ĐỒNG BỘ LẠI ĐỂ GIẢI KẸT SLIDERS NGAY LẬP TỨC
            else:
                st.warning("Không tìm thấy địa điểm!")

    if st.session_state['loc_data_dict']:
        st.markdown(f"""
        <div class="location-card">
            <div style="font-size:13px;color:#4fc3f7;font-weight:600;">
                📍 Dữ liệu thực tế tại: {st.session_state['loc_name_str']}</div>
            <div style="font-size:13px;color:#cde4f5;margin-top:6px;">
                🌡️ {st.session_state['loc_data_dict']['temp']}°C &nbsp;·&nbsp;
                💧 {st.session_state['loc_data_dict']['humidity']}% &nbsp;·&nbsp;
                💨 {st.session_state['loc_data_dict']['wind']} m/s &nbsp;·&nbsp;
                🔴 PM2.5: {st.session_state['loc_data_dict']['pm25']} µg/m³
            </div>
        </div>""", unsafe_allow_html=True)

st.markdown("---")

# ── Thông số đầu vào + kết quả ──
col_left, col_right = st.columns([1, 1], gap="large")

# Nạp giá trị phân phối trực tiếp từ trạm khí tượng đã giải kẹt
if st.session_state['loc_data_dict']:
    default_temp = st.session_state['loc_data_dict']['temp']
    default_hum  = st.session_state['loc_data_dict']['humidity']
    default_pres = st.session_state['loc_data_dict'].get('pressure', 1010.0)
    default_wind = st.session_state['loc_data_dict']['wind']
    default_pm25 = st.session_state['loc_data_dict'].get('pm25', 10.0)
    default_pm10 = st.session_state['loc_data_dict'].get('pm10', 12.0)
    default_no2  = st.session_state['loc_data_dict'].get('no2', 5.0)
    default_co   = st.session_state['loc_data_dict'].get('co', 300.0)
else:
    default_temp, default_hum, default_pres, default_wind = 30.0, 80.0, 1010.0, 2.0
    default_pm25, default_pm10, default_no2, default_co = 10.0, 12.0, 5.0, 300.0
    
    if os.path.exists("air_quality_data.csv"):
        try:
            df_r = pd.read_csv("air_quality_data.csv")
            if len(df_r) > 0:
                lt = df_r.iloc[-1]
                default_temp = float(lt['Temperature'])
                default_hum  = float(lt['Humidity'])
                default_pres = float(lt.get('Pressure', 1010.0))
                default_wind = float(lt['Wind_Speed'])
                default_pm25 = float(lt.get('PM2_5', 10.0))
                default_pm10 = float(lt.get('PM10', 12.0))
        except:
            pass

with col_left:
    st.markdown('<div class="section-title">⚙️ Thông số thời tiết</div>', unsafe_allow_html=True)
    temp_i  = st.slider("🌡️ Nhiệt độ (°C)",   20.0, 42.0, float(default_temp),  0.1)
    hum_i   = st.slider("💧 Độ ẩm (%)",        30.0, 100.0, float(default_hum),  1.0)
    pres_i  = st.slider("🔵 Áp suất (hPa)",    990.0, 1030.0, float(default_pres), 0.5)
    wind_i  = st.slider("💨 Tốc độ gió (m/s)", 0.0, 10.0, float(default_wind), 0.1)
    hour_i  = st.slider("🕐 Giờ trong ngày",   0, 23, datetime.now().hour)
    month_i = st.slider("📅 Tháng",            1, 12, datetime.now().month)

    st.markdown('<div class="section-title">🔬 Chỉ số ô nhiễm (µg/m³)</div>', unsafe_allow_html=True)
    pm25_i = st.slider("🔴 PM2.5", 0.0, 150.0, float(default_pm25), 0.5)
    pm10_i = st.slider("🟠 PM10",  0.0, 200.0, float(default_pm10), 0.5)
    no2_i  = st.slider("🟡 NO2",   0.0, 100.0, float(default_no2), 0.5)
    co_i   = st.slider("⚫ CO",    0.0, 2000.0, float(default_co), 10.0)

    day_i = datetime.now().weekday()
    btn   = st.button("🔍 Dự báo & Tư vấn ngay", type="primary", use_container_width=True)

with col_right:
    st.markdown('<div class="section-title">📊 Kết quả dự báo</div>', unsafe_allow_html=True)
    if btn:
        input_vals = [temp_i, hum_i, pres_i, wind_i, hour_i, month_i, day_i, pm25_i, pm10_i, no2_i, co_i]
        input_feat = ['Temperature','Humidity','Pressure','Wind_Speed','Hour','Month','Day','PM2_5','PM10','NO2','CO']

        use_feat = [f for f in features if f in input_feat]
        use_vals = []
        for f in features:
            if f in input_feat:
                use_vals.append(input_vals[input_feat.index(f)])
            else:
                use_vals.append(0.0)

        X = pd.DataFrame([use_vals], columns=features)
        pred  = float(np.clip(model.predict(X)[0], 1, 5))
        label, icon, color, bg = aqi_info(pred)
        user_advice = profile['advices'].get(int(round(pred)), health_advice(pred))

        if pred >= profile['warning_aqi'] + 1:
            st.error(f"⚠️ CẢNH BÁO: AQI vượt ngưỡng an toàn cho **{selected_user}**!")

        st.markdown(f"""
        <div class="aqi-box" style="background:{bg};border:2px solid {color};">
            <div style="font-size:3.5rem;">{icon}</div>
            <div style="font-size:2.5rem;font-weight:bold;color:{color};">
                AQI: {pred:.1f} / 5</div>
            <div style="font-size:1.4rem;color:{color};margin-top:6px;">{label}</div>
            <div style="font-size:13px;color:#8ab4d4;margin-top:8px;">
                Dự báo cho: <b style="color:{profile['color']};">{selected_user}</b>
            </div>
        </div>""", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="advice-box" style="--c:{profile['color']};border-color:{profile['color']};">
            <div style="font-size:13px;color:{profile['color']};font-weight:600;margin-bottom:6px;">
                💊 Khuyến nghị cho {selected_user}:</div>
            <div style="font-size:14px;color:#cde4f5;line-height:1.7;">{user_advice}</div>
        </div>""", unsafe_allow_html=True)

        if HAS_PLOTLY:
            fig_g = go.Figure(go.Indicator(
                mode="gauge+number", value=pred,
                title={'text': "Mức AQI", 'font': {'color': 'white'}},
                number={'font': {'color': color}},
                gauge={
                    'axis': {'range': [1,5], 'tickvals': [1,2,3,4,5]},
                    'bar': {'color': color},
                    'steps': [
                        {'range':[1,2],'color':'#1a3a1a'},
                        {'range':[2,3],'color':'#3a3a00'},
                        {'range':[3,4],'color':'#3a1a00'},
                        {'range':[4,5],'color':'#3a0000'},
                    ],
                    'threshold': {'line':{'color':'white','width':2},'thickness':0.75,'value':pred}
                }
            ))
            fig_g.update_layout(template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)',
                height=250, margin=dict(l=20,r=20,t=50,b=10), font=dict(color='white'))
            st.plotly_chart(fig_g, use_container_width=True)
    else:
        st.markdown("""
        <div style="text-align:center;padding:4rem 2rem;color:#4a6fa5;
                    border:1px dashed #2d5a8e;border-radius:12px;margin-top:1rem;">
            <div style="font-size:3rem;">🤖</div>
            <div style="margin-top:1rem;font-size:15px;">
                Chọn đối tượng & thông số bên trái<br>
                rồi nhấn <b>Dự báo & Tư vấn ngay</b>
            </div>
        </div>""", unsafe_allow_html=True)

# ── So sánh các nhóm + thực tế ──
if btn:
    st.markdown("---")
    st.markdown('<div class="section-title">👥 Mức độ ảnh hưởng theo từng nhóm</div>', unsafe_allow_html=True)
    cols = st.columns(len(USER_PROFILES))
    for col, (name, prof) in zip(cols, USER_PROFILES.items()):
        risk = max(0, int(round(pred)) - prof['warning_aqi'])
        risk_text = ["🟢 Bình thường","🟡 Chú ý","🟠 Cảnh báo","🔴 Nguy hiểm","🟣 Rất nguy hiểm"][min(risk,4)]
        with col:
            st.markdown(f"""
            <div class="metric-card" style="border-top:2px solid {prof['color']};">
                <div style="font-size:1.5rem;">{name.split()[0]}</div>
                <div style="font-size:11px;color:#8ab4d4;margin:4px 0;">
                    {' '.join(name.split()[1:])}</div>
                <div style="font-size:12px;font-weight:600;color:{prof['color']};">
                    {risk_text}</div>
            </div>""", unsafe_allow_html=True)

    if os.path.exists("air_quality_data.csv"):
        try:
            df_r2 = pd.read_csv("air_quality_data.csv")
            if len(df_r2) > 0:
                real_aqi = float(df_r2.iloc[-1]['OWM_AQI'])
                diff = abs(pred - real_aqi)
                st.markdown("---")
                st.markdown('<div class="section-title">🔎 So sánh AI vs Thực tế</div>', unsafe_allow_html=True)
                c1, c2, c3, c4 = st.columns(4)
                with c1: st.metric("🤖 AI dự báo", f"{pred:.1f}")
                with c2: st.metric("📡 Thực tế CSV", f"{real_aqi:.0f}")
                with c3: st.metric("📏 Sai lệch", f"{diff:.1f}",
                                   delta="Tốt ✅" if diff <= 0.5 else "Chấp nhận")
                with c4: st.metric("🎯 Độ chính xác", f"{max(0,(1-diff/5)*100):.0f}%")
        except:
            pass