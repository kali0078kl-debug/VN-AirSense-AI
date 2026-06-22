import streamlit as st
import folium
from streamlit_folium import st_folium
from geopy.distance import geodesic

st.set_page_config(layout="wide", page_title="Bản đồ không khí TP.HCM")

# --- CSS TÙY CHỈNH NÂNG CẤP: LOADER GÓC PHẢI SIÊU NHẠY VÀ GIỮ NGUYÊN STYLE CŨ ---
st.markdown("""
    <style>
    /* Ẩn thanh header và footer gốc */
    header { visibility: hidden; }
    footer { visibility: hidden; }
    
    /* ── 🛠️ HIỆU ỨNG LOADING GÓC PHẢI MÀN HÌNH (MỚI CẬP NHẬT) ── */
    .custom-loader {
        position: fixed;
        top: 24px;
        right: 24px;
        z-index: 999999;
        display: none; /* Mặc định ẩn */
        align-items: center;
        background: #1E293B;
        padding: 10px 16px;
        border-radius: 30px;
        border: 1px solid #38BDF8; /* Viền xanh sáng loé */
        box-shadow: 0 0 15px rgba(56, 189, 248, 0.4), 0 4px 12px rgba(0,0,0,0.5);
        color: #F8FAFC;
        font-family: 'Segoe UI', sans-serif;
        font-size: 13px;
        font-weight: 500;
        pointer-events: none;
        animation: pulse-border 2s infinite;
    }
    
    /* Hiệu ứng đập nhẹ phần viền cho đẹp */
    @keyframes pulse-border {
        0% { box-shadow: 0 0 0 0 rgba(56, 189, 248, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(56, 189, 248, 0); }
        100% { box-shadow: 0 0 0 0 rgba(56, 189, 248, 0); }
    }
    
    /* Vòng xoay CSS tinh chỉnh tốc độ nhanh hơn */
    .spinner {
        width: 16px;
        height: 16px;
        border: 2px solid rgba(56, 189, 248, 0.2);
        border-top-color: #38BDF8;
        border-radius: 50%;
        margin-right: 10px;
        animation: spin 0.6s linear infinite;
    }
    @keyframes spin {
        to { transform: rotate(360deg); }
    }
    
    /* BẮT TRẠNG THÁI RUNNING CỦA STREAMLIT ĐỂ BẬT LOADER */
    div[data-testid="stSpinner"] ~ .custom-loader,
    .stAppViewBlockContainer:empty ~ .custom-loader,
    iframe ~ .custom-loader,
    html[data-ws-connection-state="connecting"] .custom-loader,
    [data-testid="stAppWithSidebar"] [data-tight-loading="true"] ~ .custom-loader {
        display: flex !important;
    }
    
    /* ── CÁC STYLE KHÁC CỦA BẢN ĐỒ (GIỮ NGUYÊN CỦA ÔNG) ── */
    .modern-table { width: 100%; border-collapse: separate; border-spacing: 0; margin: 15px 0; border-radius: 12px; overflow: hidden; border: 1px solid rgba(255, 255, 255, 0.08); background: rgba(255, 255, 255, 0.02); }
    .modern-table th { background: rgba(255, 255, 255, 0.06); color: #E2E8F0; font-weight: 600; padding: 14px 16px; text-align: left; }
    .modern-table td { padding: 14px 16px; color: #CBD5E1; border-bottom: 1px solid rgba(255, 255, 255, 0.04); }
    .status-badge { display: inline-block; padding: 4px 10px; border-radius: 20px; font-weight: 600; font-size: 0.85rem; }
    .badge-good { background: rgba(0, 230, 118, 0.15); color: #00E676; border: 1px solid rgba(0, 230, 118, 0.3); }
    .badge-mod { background: rgba(255, 179, 0, 0.15); color: #FFB300; border: 1px solid rgba(255, 179, 0, 0.3); }
    .badge-poor { background: rgba(255, 82, 82, 0.15); color: #FF5252; border: 1px solid rgba(255, 82, 82, 0.3); }
    
    .info-box {
        background: rgba(30, 41, 59, 0.7);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 20px;
        margin-top: 20px;
        backdrop-filter: blur(8px);
    }
    
    /* Ẩn bớt thanh spinner mặc định quá thô của Streamlit để nhường chỗ cho khối custom */
    div[data-testid="stSpinner"] {
        display: none !important;
    }
    </style>
    
    <div class="custom-loader">
        <div class="spinner"></div>
        <span>VN-AirSense đang xử lý...</span>
    </div>
""", unsafe_allow_html=True)

# --- DỮ LIỆU CHUẨN NỀN ---
def get_nearby_data():
    return [
        {"name": "Quận 1", "lat": 10.7760, "lon": 106.7015, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 12.5, "temp": 31, "hum": 70, "wind": 2.5},
        {"name": "Quận 3", "lat": 10.7875, "lon": 106.6823, "aqi": 3, "status": "Kém", "badge": "badge-poor", "color": "#FF5252", "pm25": 45.7, "temp": 32, "hum": 68, "wind": 3.0},
        {"name": "Quận 4", "lat": 10.7539, "lon": 106.7003, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 22.1, "temp": 31, "hum": 70, "wind": 2.4},
        {"name": "Quận 5", "lat": 10.7554, "lon": 106.6713, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 24.5, "temp": 31, "hum": 70, "wind": 2.3},
        {"name": "Quận 6", "lat": 10.7483, "lon": 106.6436, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 26.8, "temp": 31, "hum": 71, "wind": 2.1},
        {"name": "Quận 7", "lat": 10.7370, "lon": 106.7265, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 10.2, "temp": 30, "hum": 72, "wind": 2.2},
        {"name": "Quận 8", "lat": 10.7335, "lon": 106.6575, "aqi": 3, "status": "Kém", "badge": "badge-poor", "color": "#FF5252", "pm25": 42.1, "temp": 32, "hum": 69, "wind": 2.6},
        {"name": "Quận 10", "lat": 10.7715, "lon": 106.6669, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 23.4, "temp": 31, "hum": 70, "wind": 2.4},
        {"name": "Quận 11", "lat": 10.7634, "lon": 106.6547, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 25.0, "temp": 31, "hum": 70, "wind": 2.2},
        {"name": "Quận 12", "lat": 10.8672, "lon": 106.6413, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 18.5, "temp": 30, "hum": 74, "wind": 2.9},
        {"name": "Bình Tân", "lat": 10.7654, "lon": 106.0411, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 27.2, "temp": 31, "hum": 72, "wind": 2.5},
        {"name": "Bình Thạnh", "lat": 10.8065, "lon": 106.7088, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 25.3, "temp": 31, "hum": 71, "wind": 2.8},
        {"name": "Gò Vấp", "lat": 10.8388, "lon": 106.6657, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 28.1, "temp": 30, "hum": 75, "wind": 2.0},
        {"name": "Phú Nhuận", "lat": 10.7963, "lon": 106.6814, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 14.8, "temp": 31, "hum": 70, "wind": 2.6},
        {"name": "Tân Bình", "lat": 10.7937, "lon": 106.6579, "aqi": 3, "status": "Kém", "badge": "badge-poor", "color": "#FF5252", "pm25": 48.0, "temp": 32, "hum": 69, "wind": 3.2},
        {"name": "Tân Phú", "lat": 10.7915, "lon": 106.6334, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 26.5, "temp": 31, "hum": 71, "wind": 2.7},
        {"name": "TP. Thủ Đức", "lat": 10.8490, "lon": 106.7570, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 15.5, "temp": 30, "hum": 73, "wind": 2.4},
        {"name": "Bình Chánh", "lat": 10.6650, "lon": 106.5700, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 11.2, "temp": 30, "hum": 76, "wind": 2.1},
        {"name": "Cần Giờ", "lat": 10.4000, "lon": 106.8500, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 8.5, "temp": 29, "hum": 80, "wind": 4.5},
        {"name": "Củ Chi", "lat": 10.9500, "lon": 106.4800, "aqi": 1, "status": "Tốt", "badge": "badge-good", "color": "#00E676", "pm25": 10.8, "temp": 30, "hum": 75, "wind": 2.5},
        {"name": "Hóc Môn", "lat": 10.8800, "lon": 106.5900, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 20.3, "temp": 30, "hum": 74, "wind": 2.3},
        {"name": "Nhà Bè", "lat": 10.6800, "lon": 106.7000, "aqi": 2, "status": "Trung bình", "badge": "badge-mod", "color": "#FFB300", "pm25": 22.8, "temp": 31, "hum": 73, "wind": 2.4}
    ]

def make_popup_content(r):
    return f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; width: 200px; padding: 5px;">
        <h4 style="margin: 0 0 8px 0; color: #1E293B; border-bottom: 2px solid {r['color']}; padding-bottom: 4px;">📍 {r['name']}</h4>
        <table style="width: 100%; border-collapse: collapse; font-size: 13px; color: #334155;">
            <tr><td style="padding: 3px 0; font-weight: bold;">Chỉ số AQI:</td><td style="text-align: right; color: {r['color']}; font-weight: bold;">{r['aqi']} ({r['status']})</td></tr>
            <tr><td style="padding: 3px 0; font-weight: bold;">Bụi PM2.5:</td><td style="text-align: right;">{r['pm25']} µg/m³</td></tr>
            <tr><td style="padding: 3px 0; font-weight: bold;">Nhiệt độ:</td><td style="text-align: right;">{r['temp']}°C</td></tr>
            <tr><td style="padding: 3px 0; font-weight: bold;">Độ ẩm:</td><td style="text-align: right;">{r['hum']}%</td></tr>
            <tr><td style="padding: 3px 0; font-weight: bold;">Tốc độ gió:</td><td style="text-align: right;">{r['wind']} m/s</td></tr>
        </table>
    </div>
    """

# --- KHỞI TẠO GIAO DIỆN CHÍNH ---
nearby_data = get_nearby_data()
st.markdown("# 🗺️ Bản đồ Ô nhiễm Không khí TP.HCM")

menu = st.radio("Chọn chế độ:", ["📊 Bản đồ trạm quan trắc chung", "🛣️ Mô phỏng lộ trình"], horizontal=True, key="map_view_menu")

if menu == "📊 Bản đồ trạm quan trắc chung":
    st.markdown("#### 📊 Bảng tổng hợp chất lượng không khí toàn TP.HCM")
    
    # Bộ lọc trạng thái ở sidebar
    filter_status = st.sidebar.multiselect(
        "⚡ Lọc nhanh theo Trạng thái khí quyển:",
        options=["Tốt", "Trung bình", "Kém"],
        default=["Tốt", "Trung bình", "Kém"]
    )
    
    # Vẽ bảng dữ liệu
    html = '<table class="modern-table"><thead><tr><th>Địa điểm</th><th>AQI</th><th>Trạng thái</th><th>PM2.5</th><th>Nhiệt độ</th><th>Độ ẩm</th><th>Gió</th></tr></thead><tbody>'
    for r in nearby_data:
        if r['status'] in filter_status:
            html += f"<tr><td>{r['name']}</td><td>{r['aqi']}</td><td><span class='status-badge {r['badge']}'>{r['status']}</span></td><td>{r['pm25']}</td><td>{r['temp']}°C</td><td>{r['hum']}%</td><td>{r['wind']} m/s</td></tr>"
    html += "</tbody></table>"
    st.markdown(html, unsafe_allow_html=True)

    # Hiển thị bản đồ tổng hợp
    with st.spinner(""):
        m = folium.Map(location=[10.78, 106.69], zoom_start=10, tiles="CartoDB dark_matter")
        
        for r in nearby_data:
            if r['status'] in filter_status:
                popup_html = make_popup_content(r)
                popup = folium.Popup(popup_html, max_width=250)
                
                icon_html = f"""
                <div style="
                    position: relative;
                    width: 24px;
                    height: 24px;
                    background: {r['color']};
                    border: 3px solid #ffffff;
                    border-radius: 50%;
                    box-shadow: 0 0 12px {r['color']}, 0 0 4px rgba(0,0,0,0.5);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    color: #000000;
                    font-weight: bold;
                    font-size: 11px;
                    cursor: pointer;
                ">
                    {r['aqi']}
                </div>
                """
                
                folium.Marker(
                    location=[r['lat'], r['lon']],
                    icon=folium.DivIcon(
                        html=icon_html,
                        icon_size=(24, 24),
                        icon_anchor=(12, 12)
                    ),
                    popup=popup,
                    tooltip=f"Xem thông số {r['name']}"
                ).add_to(m)
                
        map_data = st_folium(m, width="100%", height=450, key="general_map")

    # XỬ LÝ SỰ KIỆN CLICK CHUỘT TRÊN BẢN ĐỒ CHUNG (ĐỒNG BỘ SESSION CHO CHATBOT)
    if map_data and map_data.get("last_clicked"):
        click_lat = map_data["last_clicked"]["lat"]
        click_lon = map_data["last_clicked"]["lng"]
        
        closest_station = None
        min_distance = float("inf")
        
        for station in nearby_data:
            distance = geodesic((click_lat, click_lon), (station["lat"], station["lon"])).km
            if distance < min_distance:
                min_distance = distance
                closest_station = station
                
        if closest_station:
            # Lưu session state cho chatbot đọc dữ liệu ngữ cảnh
            st.session_state["selected_station_name"] = closest_station['name']
            st.session_state["selected_station_data"] = {
                "Temperature": closest_station['temp'],
                "Humidity": closest_station['hum'],
                "Pressure": 1010,
                "Wind_Speed": closest_station['wind'],
                "OWM_AQI": closest_station['aqi'],
                "PM2_5": closest_station['pm25'],
                "PM10": int(closest_station['pm25'] * 1.2),
                "NO2": 11.5
            }

            st.markdown(
                f"""
                <div class="info-box">
                    <h3 style='margin-top:0; color:#F8FAFC;'>🔍 Chi tiết khu vực bạn vừa chọn</h3>
                    <p style='color:#94A3B8; font-size:14px;'>Tọa độ nhấp chuột: <b>{click_lat:.4f}, {click_lon:.4f}</b> 
                    (Hệ thống đồng bộ dữ liệu từ trạm <b>{closest_station['name']}</b> cách đó {min_distance:.2f} km)</p>
                    <small style='color:#38BDF8;'>✨ Đã đồng bộ dữ liệu trạm này sang Chatbot Trợ lý Y tế.</small>
                </div>
                """, 
                unsafe_allow_html=True
            )
            
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric(label="Chất lượng không khí", value=f"AQI {closest_station['aqi']}", delta=closest_station['status'], delta_color="off")
            c2.metric(label="Nhiệt độ 🌡️", value=f"{closest_station['temp']} °C")
            c3.metric(label="Độ ẩm 💧", value=f"{closest_station['hum']} %")
            c4.metric(label="Bụi mịn PM2.5", value=f"{closest_station['pm25']} µg/m³")
            c5.metric(label="Tốc độ gió 💨", value=f"{closest_station['wind']} m/s")

else:
    st.subheader("🛣️ Mô phỏng lộ trình di chuyển")
    location_map = {item['name'].lower(): item for item in nearby_data}
    
    col1, col2 = st.columns(2)
    with col1:
        point_a_name = st.selectbox("Điểm xuất phát (A):", options=[d['name'] for d in nearby_data], key="start_point_selectbox")
    with col2:
        point_b_name = st.selectbox("Điểm đích (B):", options=[d['name'] for d in nearby_data], index=1, key="end_point_selectbox")
    
    data_a = location_map[point_a_name.lower()]
    data_b = location_map[point_b_name.lower()]
    
    st.write("---")
    col_a, col_b = st.columns(2)
    
    with col_a:
        st.markdown(f"#### 📍 Điểm A: {data_a['name']}")
        m1, m2, m3 = st.columns(3)
        m1.metric("AQI", data_a['aqi'])
        m2.metric("Nhiệt độ", f"{data_a['temp']}°C")
        m3.metric("Độ ẩm", f"{data_a['hum']}%")
        st.caption(f"Chỉ số bụi mịn PM2.5: {data_a['pm25']} µg/m³")

    with col_b:
        st.markdown(f"#### 📍 Điểm B: {data_b['name']}")
        m4, m5, m6 = st.columns(3)
        m4.metric("AQI", data_b['aqi'])
        m5.metric("Nhiệt độ", f"{data_b['temp']}°C")
        m6.metric("Độ ẩm", f"{data_b['hum']}%")
        st.caption(f"Chỉ số bụi mịn PM2.5: {data_b['pm25']} µg/m³")
    
    st.write("---")
    
    dist = geodesic((data_a['lat'], data_a['lon']), (data_b['lat'], data_b['lon'])).km
    st.success(f"📏 Khoảng cách ước tính giữa 2 điểm: **{dist:.2f} km**")

    # Render bản đồ tuyến đường lộ trình
    with st.spinner(""):
        m_route = folium.Map(location=[10.78, 106.69], zoom_start=11, tiles="CartoDB dark_matter")
        folium.PolyLine([(data_a['lat'], data_a['lon']), (data_b['lat'], data_b['lon'])], 
                        color="#29B6F6", weight=5, opacity=0.8).add_to(m_route)
        
        popup_a = folium.Popup(make_popup_content(data_a), max_width=250)
        popup_b = folium.Popup(make_popup_content(data_b), max_width=250)
        
        folium.Marker(
            (data_a['lat'], data_a['lon']), 
            popup=popup_a, 
            icon=folium.Icon(color='green', icon='play', prefix='fa'),
            tooltip=f"Xuất phát: {point_a_name} (Click xem thông số)"
        ).add_to(m_route)
        
        folium.Marker(
            (data_b['lat'], data_b['lon']), 
            popup=popup_b, 
            icon=folium.Icon(color='red', icon='flag-checkered', prefix='fa'),
            tooltip=f"Đích đến: {point_b_name} (Click xem thông số)"
        ).add_to(m_route)
        
        st_folium(m_route, width="100%", height=450, key="route_map")