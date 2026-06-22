# utils.py - Các hàm dùng chung cho toàn bộ app

AQI_MAP = {
    1: ("Tốt",        "🟢", "#2ecc71", "#0d2b1a"),
    2: ("Khá tốt",    "🟡", "#f1c40f", "#2b2500"),
    3: ("Trung bình", "🟠", "#e67e22", "#2b1500"),
    4: ("Kém",        "🔴", "#e74c3c", "#2b0d0d"),
    5: ("Rất kém",    "🟣", "#8e44ad", "#1a0d2b"),
}

def aqi_info(val):
    key = max(1, min(5, int(round(float(val)))))
    return AQI_MAP.get(key, ("Không rõ", "⚪", "#95a5a6", "#1a1a1a"))

def health_advice(val):
    advices = {
        1: "Không khí trong lành. Thích hợp cho mọi hoạt động ngoài trời.",
        2: "Chất lượng chấp nhận được. Người nhạy cảm nên hạn chế ở ngoài lâu.",
        3: "Ô nhiễm trung bình. Trẻ em và người già nên hạn chế ra ngoài.",
        4: "Chất lượng kém. Đeo khẩu trang khi ra ngoài, hạn chế vận động mạnh.",
        5: "Nguy hiểm! Ở trong nhà, đóng cửa sổ, dùng máy lọc không khí.",
    }
    key = max(1, min(5, int(round(float(val)))))
    return advices.get(key, "Không có dữ liệu.")

def sidebar_info():
    """Hiển thị sidebar chung"""
    import streamlit as st
    import joblib, os
    from datetime import datetime
    with st.sidebar:
        st.markdown("## 🌬️ VN-AirSense")
        st.markdown("**Dự báo Ô nhiễm & Sức khỏe Đô thị**")
        st.divider()
        # ĐÃ ĐỔI: Cập nhật thông tin thành viên mới theo đúng yêu cầu của bạn
        st.markdown("👨‍💻 **Thành viên:** Quốc Huy, Nhật Huy")
        st.markdown("🏫 **Trường:** ĐH Nguyễn Tất Thành")
        st.markdown("📅 **Cuộc thi:** IT Solution Challenge 2026")
        st.divider()
        if os.path.exists("airsense_model.pkl"):
            data = joblib.load("airsense_model.pkl")
            if isinstance(data, dict):
                mae = data.get('mae')
                r2  = data.get('r2')
                st.success("✅ Mô hình AI đã sẵn sàng")
                c1, c2 = st.columns(2)
                with c1: st.metric("MAE", f"{mae:.3f}" if mae else "—")
                with c2: st.metric("R²",  f"{r2*100:.1f}%" if r2 else "—")
        st.divider()
        st.caption(f"🕐 {datetime.now().strftime('%d/%m/%Y %H:%M')}")