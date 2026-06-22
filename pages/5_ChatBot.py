import streamlit as st
import pandas as pd
import requests, os, sys
import json
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import aqi_info, health_advice, sidebar_info

st.set_page_config(page_title="Trợ lý Y tế Ảo", page_icon="💬", layout="wide")

# ==========================================
# CẤU HÌNH CÁC KHỐI STYLE GIAO DIỆN INTER (NÂNG CẤP UI)
# ==========================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, div, p, span { font-family: 'Inter', sans-serif !important; }

    /* ── ĐỒNG BỘ GIAO DIỆN NATIVE STREAMLIT ── */
    #MainMenu, footer, 
    [data-testid="stSidebarCollapseButton"], 
    [data-testid="collapsedControl"],
    div[class*="st-emotion-cache"] button { 
        display: none !important;
        visibility: hidden !important; 
    }

    [data-testid="stSidebar"] + section {
        padding-top: 4rem !important;
    }

    /* Đổi chữ menu app thành Trang chủ */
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

    .section-title {
        font-size: 16px; font-weight: 600; color: #8ab4d4;
        margin: 1.2rem 0 0.5rem;
        border-left: 3px solid #2d7dd2; padding-left: 10px;
    }
    
    /* Tăng độ tương phản cho Box bệnh nền */
    .medical-status-box {
        background: rgba(245, 34, 45, 0.08);
        border: 1px dashed rgba(245, 34, 45, 0.5);
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 15px;
    }

    /* Tối ưu hóa giao diện hiển thị văn bản của Bác sĩ AI để dễ đọc */
    [data-testid="stChatMessage"] {
        font-size: 15px !important;
        line-height: 1.6 !important;
    }
</style>
""", unsafe_allow_html=True)

# Gọi hàm sidebar mặc định của hệ thống
sidebar_info()

# ==========================================
# GIAO DIỆN SIDEBAR: CẬP NHẬT HỒ SƠ BỆNH NỀN
# ==========================================
with st.sidebar:
    st.markdown("---")
    st.markdown("### 🩺 Hồ sơ Sức khỏe & Bệnh nền")
    st.write("Cung cấp thông tin để Trợ lý AI đưa ra các cảnh báo lâm sàng cá nhân hóa chính xác hơn.")
    
    has_asthma = st.checkbox("Hen suyễn (Asthma)", value=False, help="Nhóm cực kỳ nhạy cảm với bụi mịn và khí NO2")
    has_copd = st.checkbox("Viêm phế quản mãn tính / COPD", value=False)
    has_cardio = st.checkbox("Bệnh lý tim mạch / Cao huyết áp", value=False)
    is_pregnant = st.checkbox("Phụ nữ mang thai", value=False)
    has_children = st.checkbox("Nhà có trẻ sơ sinh / Trẻ nhỏ dưới 6 tuổi", value=False)
    has_elderly = st.checkbox("Người cao tuổi (Trên 65 tuổi)", value=False)
    
    other_medical = st.text_input("Tiền sử bệnh lý hô hấp khác nếu có:", placeholder="vd: Viêm xoang sàng dị ứng...")

    medical_profile = []
    if has_asthma: medical_profile.append("Bệnh Hen suyễn mãn tính")
    if has_copd: medical_profile.append("Bệnh phổi tắc nghẽn mãn tính (COPD)")
    if has_cardio: medical_profile.append("Bệnh lý tim mạch/Huyết áp")
    if is_pregnant: medical_profile.append("Đang trong thai kỳ (Phụ nữ mang thai)")
    if has_children: medical_profile.append("Trẻ sơ sinh hoặc trẻ nhỏ")
    if has_elderly: medical_profile.append("Người cao tuổi hệ miễn dịch kém")
    if other_medical.strip(): medical_profile.append(other_medical.strip())
    
    st.session_state["medical_profile_text"] = ", ".join(medical_profile) if medical_profile else "Khỏe mạnh, không có bệnh nền nhạy cảm hô hấp."

# ==========================================
# NẠP DỮ LIỆU LIÊN KẾT BẢN ĐỒ & DỰ BÁO AI
# ==========================================
current_data = {}
station_name = "Toàn TP.HCM"

# Kiểm tra xem người dùng có chọn vị trí cụ thể từ trang Bản đồ không
if "selected_station_data" in st.session_state and st.session_state["selected_station_data"]:
    current_data = st.session_state["selected_station_data"]
    station_name = st.session_state.get("selected_station_name", "Trạm vừa chọn")
elif os.path.exists("air_quality_data.csv"):
    try:
        df_c = pd.read_csv("air_quality_data.csv")
        if not df_c.empty:
            current_data = df_c.iloc[-1].to_dict()
            station_name = current_data.get('Station_Name', 'Trạm mặc định')
    except Exception as e:
        st.sidebar.error(f"⚠️ Không thể đọc file dữ liệu trạm nền: {e}")

# Lấy thêm dữ liệu dự báo AI từ session nếu có để đưa vào ngữ cảnh của chatbot
ai_forecast_ctx = "Hệ thống chưa nạp dữ liệu dự báo hoặc chưa chạy mô hình dự báo AI."
if "forecast_data_24h" in st.session_state and st.session_state["forecast_data_24h"]:
    ai_forecast_ctx = f"Kết quả từ Mô hình Dự báo AI của hệ thống trong 24h tới: {st.session_state['forecast_data_24h']}"

# ==========================================
# GIAO DIỆN CHÍNH CỦA CHATBOT
# ==========================================
st.title("💬 Chatbot Trợ lý Y tế Ảo & Không khí")
st.markdown("Hỏi AI chuyên sâu về tác động chất lượng không khí lên hồ sơ bệnh nền cá nhân")
st.divider()

# Hiển thị trạng thái dữ liệu khí quyển đồng bộ theo vị trí thực tế
if current_data:
    aqi_now = current_data.get('OWM_AQI', 2)
    lbl_now, icon_now, clr_now, _ = aqi_info(aqi_now)
    st.markdown(f"""
    <div style="background:#0d1f33;border:1px solid {clr_now};border-radius:10px;
                padding:0.8rem 1.2rem;margin-bottom:1rem;">
        📡 <b>Dữ liệu đồng bộ theo Vị trí ({station_name}):</b> &nbsp;
        🌡️ <b>{current_data.get('Temperature')}°C</b> &nbsp;|&nbsp;
        💧 <b>{current_data.get('Humidity')}%</b> &nbsp;|&nbsp;
        💨 <b>{current_data.get('Wind_Speed')} m/s</b> &nbsp;|&nbsp;
        AQI: <b style="color:{clr_now};">{icon_now} {int(aqi_now)} — {lbl_now}</b>
    </div>""", unsafe_allow_html=True)

if medical_profile:
    st.markdown(f"""
    <div class="medical-status-box">
        ⚠️ <b>Hồ sơ bệnh nền đang áp dụng:</b> <span style="color: #ff4d4f; font-weight: 600;">{st.session_state["medical_profile_text"]}</span><br>
        <small><i>*Trợ lý AI sẽ tự động phân tích câu hỏi dựa trên các rủi ro y tế của nhóm bệnh này.</i></small>
    </div>
    """, unsafe_allow_html=True)

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ==========================================
# THIẾT LẬP SYSTEM PROMPT CHUYÊN SÂU LÂM SÀNG
# ==========================================
def build_system_prompt():
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    med_ctx = st.session_state.get("medical_profile_text", "Khỏe mạnh, không có bệnh nền.")
    
    if current_data:
        lbl, _, _, _ = aqi_info(current_data.get('OWM_AQI', 2))
        ctx = f"""Dữ liệu khí tượng và ô nhiễm thực tế tại khu vực [{station_name}] lúc ({now}):
- Nhiệt độ: {current_data.get('Temperature')}°C
- Độ ẩm: {current_data.get('Humidity')}%
- Áp suất: {current_data.get('Pressure')} hPa
- Tốc độ gió: {current_data.get('Wind_Speed')} m/s
- Chỉ số AQI thực tế: {current_data.get('OWM_AQI')} ({lbl})
- Nồng độ bụi mịn PM2.5: {current_data.get('PM2_5', 'N/A')} µg/m³
- Nồng độ bụi mịn PM10: {current_data.get('PM10', 'N/A')} µg/m³
- Khí độc hạ tầng NO2: {current_data.get('NO2', 'N/A')} µg/m³

[BỐI CẢNH DỰ BÁO TỪ MÔ HÌNH AI VN-AIRSENSE]:
{ai_forecast_ctx}"""
    else:
        ctx = f"Thời gian: {now}. Hệ thống chưa kết nối được dữ liệu trạm khí tượng."

    return f"""Bạn là Bác sĩ Trợ lý Y tế Ảo cao cấp tích hợp trong hệ thống VN-AirSense tại Việt Nam.
Nhiệm vụ cốt lõi của bạn là tư vấn bảo vệ sức khỏe hệ hô hấp và tim mạch dựa trên sự kết hợp giữa: dữ liệu ô nhiễm môi trường thực tế tại từng trạm, xu hướng dự báo của mô hình AI và hồ sơ bệnh lý cụ thể của bệnh nhân.

[HỒ SƠ BỆNH LÝ CỦA NGƯỜI DÙNG HIỆN TẠI]:
👉 {med_ctx}

[BỐI CẢNH KHÍ QUYỂN THỰC TẾ & XU HƯỚNG]:
{ctx}

HƯỚNG DẪN XỬ LÝ LÂM SÀNG:
1. ĐÁNH GIÁ NGUY CƠ RIÊNG BIỆT: Đối chiếu trực tiếp mức độ bụi mịn (PM2.5) hoặc khí độc với bệnh lý của họ. Ví dụ: Nếu họ bị "Hen suyễn" mà AQI từ mức Trung bình trở lên, hãy cảnh báo nguy cơ co thắt phế quản cấp. Kết hợp với xu hướng dự báo tương lai để dặn dò họ chuẩn bị trước thuốc xịt.
2. KHUYẾN NGHỊ CÓ ĐỊNH LƯỢNG: Đưa ra hành động cụ thể (Sử dụng máy lọc không khí màng HEPA, sử dụng khẩu trang chuẩn N95/FFP2 thay vì khẩu trang vải thông thường).
3. ĐIỀU HƯỚNG AN TOÀN TUYỆT ĐỐI: Bạn KHÔNG ĐƯỢC tự ý kê đơn thuốc đặc trị. Hãy luôn chèn câu nhắc nhở mang tính y khoa: Nếu xuất hiện các dấu hiệu nghiêm trọng như thở dốc, đau thắt ngực, hãy lập tức liên hệ cơ sở y tế gần nhất.
4. GIỚI HẠN PHẠM VI: Chỉ tư vấn sức khỏe liên quan môi trường, thời tiết. Từ chối lịch sự nếu hỏi chủ đề khác.

PHONG CÁCH PHẢN HỒI:
- Trả lời bằng tiếng Việt, ngôn từ điềm tĩnh, chuyên nghiệp như bác sĩ chuyên khoa hô hấp, ngắn gọn, gạch đầu dòng rõ ràng để dễ đọc khi đang mệt mỏi hoặc khó thở."""

# ==========================================
# CƠ CHẾ GỌI API STREAMING
# ==========================================
def call_claude_stream(messages, system):
    try:
        api_key = None
        try:
            if "OPENROUTER_API_KEY" in st.secrets:
                api_key = st.secrets["OPENROUTER_API_KEY"]
        except Exception:
            pass
            
        if not api_key:
            api_key = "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"
        
        formatted_messages = [{"role": "system", "content": system}]
        for m in messages[-6:]:
            formatted_messages.append({"role": m["role"], "content": m["content"]})

        res = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openrouter/auto", 
                "messages": formatted_messages,
                "temperature": 0.3,
                "stream": True
            },
            stream=True,
            timeout=30
        )
        
        for line in res.iter_lines():
            if line:
                line_str = line.decode('utf-8').strip()
                if line_str.startswith("data: "):
                    data_content = line_str[6:]
                    if data_content == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_content)
                        if 'choices' in chunk and len(chunk['choices']) > 0:
                            delta = chunk['choices'][0].get('delta', {})
                            if 'content' in delta:
                                yield delta['content']
                    except:
                        pass
    except Exception as e:
        yield f"⚠️ Lỗi kết nối hệ thống dữ liệu: {str(e)}"

# ==========================================
# XỬ LÝ TIN NHẮN GỢI Ý & KHUNG CHAT
# ==========================================
st.markdown('<div class="section-title">💡 Câu hỏi gợi ý hỏi Trợ lý Y tế</div>', unsafe_allow_html=True)
suggestions = [
    ("🌬️", f"Chỉ số không khí hiện tại tại {station_name} có an toàn cho tôi không?"),
    ("🫁", "Nếu mô hình AI dự báo ô nhiễm tăng cao vào giờ cao điểm, tôi cần chuẩn bị gì?"),
    ("😷", "Loại khẩu trang nào bảo vệ hệ hô hấp tốt nhất trước bụi mịn PM2.5?"),
]

if "suggestion_clicked" not in st.session_state:
    st.session_state.suggestion_clicked = None

cols = st.columns(3)
for i, (icon, sug) in enumerate(suggestions):
    if cols[i % 3].button(f"{icon} {sug}", use_container_width=True, key=f"sug_{i}"):
        st.session_state.suggestion_clicked = sug
        st.rerun()

if st.session_state.suggestion_clicked:
    user_query = st.session_state.suggestion_clicked
    st.session_state.suggestion_clicked = None 
    st.session_state.chat_history.append({"role": "user", "content": user_query})
    st.rerun()

# ── HIỂN THỊ TOÀN BỘ LỊCH SỬ CHAT TẬP TRUNG ──
for msg in st.session_state.chat_history:
    avatar = "🧑" if msg["role"] == "user" else "🤖"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# ── CƠ CHẾ KÍCH HOẠT XỬ LÝ AI STREAMING ──
if st.session_state.chat_history and st.session_state.chat_history[-1]["role"] == "user":
    with st.chat_message("assistant", avatar="🤖"):
        reply = st.write_stream(call_claude_stream(st.session_state.chat_history, build_system_prompt()))
    st.session_state.chat_history.append({"role": "assistant", "content": reply})
    st.rerun()

# ── Ô NHẬP CHAT CHÍNH THỨC ──
if prompt := st.chat_input("Nhập câu hỏi của bạn về tình trạng sức khỏe và khói bụi..."):
    st.session_state.chat_history.append({"role": "user", "content": prompt})
    st.rerun()

# ── NÚT XÓA LỊCH SỬ CHAT ──
if st.session_state.get("chat_history"):
    st.markdown("---")
    if st.button("🗑️ Xóa lịch sử tư vấn", type="secondary"):
        st.session_state.chat_history = []
        st.rerun()