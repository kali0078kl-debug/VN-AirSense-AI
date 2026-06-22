import requests
import pandas as pd
from datetime import datetime
import os
import time
import logging

# ============================================================
# CẤU HÌNH
# ============================================================
OPENWEATHER_KEY = "6ae910144596d6a30cd7ca89fe35d6ed"
IQAIR_KEY       = "fcd0db2c-4345-4b38-8c66-708092895521"
CITY    = "Ho Chi Minh City"
STATE   = "Ho Chi Minh City"
COUNTRY = "Vietnam"

# Lấy dữ liệu mỗi 30 phút (1800 giây)
# Đổi thành 3600 nếu muốn mỗi 1 tiếng
INTERVAL_SECONDS = 1800

CSV_FILE = "air_quality_data.csv"

# ============================================================
# CẤU HÌNH LOG (ghi lỗi ra file để dễ kiểm tra)
# ============================================================
logging.basicConfig(
    filename="collect_log.txt",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# ============================================================
# HÀM LẤY DỮ LIỆU
# ============================================================
def get_all_data():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[{now_str}] Đang thu thập dữ liệu...")
    logging.info("Bắt đầu thu thập dữ liệu")

    try:
        # 1. Lấy tọa độ từ OpenWeatherMap
        geo_url = (
            f"http://api.openweathermap.org/geo/1.0/direct"
            f"?q={CITY}&limit=1&appid={OPENWEATHER_KEY}"
        )
        geo_res = requests.get(geo_url, timeout=10).json()
        if not geo_res:
            print("❌ Không tìm thấy thành phố!")
            logging.error("Không tìm thấy thành phố")
            return False
        lat, lon = geo_res[0]['lat'], geo_res[0]['lon']

        # 2. Lấy dữ liệu ô nhiễm từ OpenWeatherMap
        owm_pollution = requests.get(
            f"http://api.openweathermap.org/data/2.5/air_pollution"
            f"?lat={lat}&lon={lon}&appid={OPENWEATHER_KEY}",
            timeout=10
        ).json()

        # 3. Lấy thời tiết từ OpenWeatherMap
        owm_weather = requests.get(
            f"http://api.openweathermap.org/data/2.5/weather"
            f"?lat={lat}&lon={lon}&appid={OPENWEATHER_KEY}&units=metric",
            timeout=10
        ).json()

        # 4. Lấy PM2.5, PM10 chi tiết từ OWM pollution
        components = owm_pollution['list'][0]['components']
        owm_aqi    = owm_pollution['list'][0]['main']['aqi']

        # 5. Lấy dữ liệu IQAir
        iqair_url = (
            f"http://api.airvisual.com/v2/city"
            f"?city={CITY}&state={STATE}&country={COUNTRY}&key={IQAIR_KEY}"
        )
        iqair_res = requests.get(iqair_url, timeout=10).json()
        iq_aqi, iq_main = "N/A", "N/A"
        if iqair_res.get('status') == 'success':
            pollution = iqair_res['data']['current']['pollution']
            iq_aqi  = pollution['aqius']
            iq_main = pollution['mainus']
        else:
            msg = iqair_res.get('data', {}).get('message', 'Chưa rõ')
            print(f"⚠️  IQAir: {msg}")
            logging.warning(f"IQAir không trả dữ liệu: {msg}")

        # 6. Tổng hợp vào 1 dòng
        data = {
            "Timestamp":    now_str,
            "Temperature":  owm_weather['main']['temp'],
            "Humidity":     owm_weather['main']['humidity'],
            "Pressure":     owm_weather['main']['pressure'],
            "Wind_Speed":   owm_weather['wind']['speed'],
            "OWM_AQI":      owm_aqi,
            # Chi tiết chất ô nhiễm (dùng cho biểu đồ nâng cao)
            "PM2_5":        round(components.get('pm2_5', 0), 2),
            "PM10":         round(components.get('pm10', 0), 2),
            "NO2":          round(components.get('no2', 0), 2),
            "CO":           round(components.get('co', 0), 2),
            "IQAir_AQI":    iq_aqi,
            "Main_Pollutant": iq_main,
        }

        df = pd.DataFrame([data])

        # 7. Ghi vào CSV
        file_exists = os.path.isfile(CSV_FILE)
        df.to_csv(CSV_FILE, mode='a', header=not file_exists, index=False)

        print(f"✅ Đã lưu | Nhiệt độ: {data['Temperature']}°C | "
              f"Độ ẩm: {data['Humidity']}% | AQI: {owm_aqi} | "
              f"PM2.5: {data['PM2_5']} | PM10: {data['PM10']}")
        logging.info(f"Lưu thành công | AQI={owm_aqi} | PM2.5={data['PM2_5']}")
        return True

    except requests.exceptions.Timeout:
        print("❌ Lỗi: API timeout, sẽ thử lại sau.")
        logging.error("API timeout")
        return False
    except Exception as e:
        print(f"❌ Lỗi hệ thống: {e}")
        logging.error(f"Lỗi hệ thống: {e}")
        return False

# ============================================================
# VÒNG LẶP CHÍNH
# ============================================================
if __name__ == "__main__":
    print("=" * 55)
    print("  VN-AIRSENSE: HỆ THỐNG THU THẬP DỮ LIỆU TỰ ĐỘNG")
    print(f"  Lấy dữ liệu mỗi {INTERVAL_SECONDS // 60} phút")
    print("  Nhấn Ctrl + C để dừng")
    print("=" * 55)

    while True:
        get_all_data()

        next_time = datetime.now()
        minutes   = INTERVAL_SECONDS // 60
        print(f"\n⏳ Lần tiếp theo sau {minutes} phút "
              f"(~{datetime.now().strftime('%H:%M')} + {minutes}p)...")

        time.sleep(INTERVAL_SECONDS)