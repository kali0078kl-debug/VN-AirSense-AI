import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
import joblib
import os

# ============================================================
# BƯỚC 1: ĐỌC DỮ LIỆU THẬT
# ============================================================
def load_real_data():
    try:
        df = pd.read_csv("air_quality_data.csv")
        df['Timestamp'] = pd.to_datetime(df['Timestamp'])
        df['Hour']  = df['Timestamp'].dt.hour
        df['Month'] = df['Timestamp'].dt.month
        df['Day']   = df['Timestamp'].dt.dayofweek  # 0=Thứ 2, 6=Chủ nhật
        df = df.dropna(subset=['OWM_AQI'])
        print(f"✅ Đọc được {len(df)} dòng dữ liệu thật từ CSV")
        print(f"   Cột có sẵn: {list(df.columns)}")
        return df
    except FileNotFoundError:
        print("⚠️  Không tìm thấy air_quality_data.csv")
        return pd.DataFrame()

# ============================================================
# BƯỚC 2: SINH DỮ LIỆU MÔ PHỎNG CÓ LOGIC THỰC TẾ TPHCM
# ============================================================
def generate_realistic_data(n=3000):
    print(f"🔄 Đang sinh {n} mẫu dữ liệu mô phỏng thực tế TPHCM...")
    np.random.seed(42)

    hours  = np.random.randint(0, 24, n)
    months = np.random.randint(1, 13, n)
    days   = np.random.randint(0, 7, n)

    # Nhiệt độ: TPHCM 27-38°C
    temp = np.random.uniform(27, 38, n)
    temp += np.where((months >= 12) | (months <= 4), 1.5, 0)  # mùa khô nóng hơn

    # Độ ẩm: mùa mưa (5-11) ẩm hơn
    humidity_base = np.where((months >= 5) & (months <= 11), 78, 62)
    humidity = np.clip(humidity_base + np.random.normal(0, 8, n), 40, 98)

    # Áp suất
    pressure = np.random.normal(1010, 3, n)

    # Gió: mùa mưa gió mạnh hơn
    wind_base = np.where((months >= 5) & (months <= 11), 2.5, 1.5)
    wind_speed = np.clip(wind_base + np.random.exponential(1, n), 0.3, 8)

    # PM2.5: phụ thuộc giờ cao điểm + mùa
    rush_hour  = ((hours >= 7)  & (hours <= 9))  | ((hours >= 17) & (hours <= 19))
    dry_season = (months <= 4)  | (months >= 12)
    weekend    = days >= 5

    pm25_base = (
        12
        + rush_hour  * 8     # giờ cao điểm +8
        + dry_season * 5     # mùa khô +5
        - weekend    * 3     # cuối tuần ít xe -3
        - (wind_speed / 5) * 6  # gió mạnh làm sạch -6
        + np.random.normal(0, 4, n)
    )
    pm25 = np.clip(pm25_base, 2, 80)

    # PM10 ~ PM2.5 * 1.5
    pm10 = np.clip(pm25 * 1.5 + np.random.normal(0, 3, n), 3, 120)

    # NO2: cao vào giờ cao điểm
    no2 = np.clip(5 + rush_hour * 15 + np.random.normal(0, 5, n), 1, 60)

    # CO: liên quan đến xe cộ
    co = np.clip(200 + rush_hour * 150 + np.random.normal(0, 50, n), 100, 1000)

    # AQI (thang OWM 1-5) — dựa trên PM2.5 là chủ yếu
    aqi_base = (
        1.2
        + (pm25 / 20)        # PM2.5 càng cao AQI càng cao
        + rush_hour * 0.5
        + dry_season * 0.3
        - (wind_speed / 6) * 0.5
        + np.random.normal(0, 0.2, n)
    )
    aqi = np.clip(np.round(aqi_base), 1, 5).astype(int)

    df = pd.DataFrame({
        'Temperature': np.round(temp, 2),
        'Humidity':    np.round(humidity, 1),
        'Pressure':    np.round(pressure, 1),
        'Wind_Speed':  np.round(wind_speed, 2),
        'Hour':        hours,
        'Month':       months,
        'Day':         days,
        'PM2_5':       np.round(pm25, 2),
        'PM10':        np.round(pm10, 2),
        'NO2':         np.round(no2, 2),
        'CO':          np.round(co, 2),
        'OWM_AQI':     aqi
    })
    return df

# ============================================================
# BƯỚC 3: CHỌN FEATURES & HUẤN LUYỆN
# ============================================================
def train():
    print("=" * 55)
    print("  VN-AIRSENSE: HUẤN LUYỆN MODEL AI V2.0")
    print("  (Tích hợp PM2.5, PM10, NO2, CO)")
    print("=" * 55)

    real_df  = load_real_data()
    sim_df   = generate_realistic_data(n=3000)

    # Features đầy đủ (có PM2.5, PM10... nếu CSV có)
    FEATURES_FULL    = ['Temperature','Humidity','Pressure','Wind_Speed',
                        'Hour','Month','Day','PM2_5','PM10','NO2','CO']
    FEATURES_BASIC   = ['Temperature','Humidity','Pressure','Wind_Speed',
                        'Hour','Month','Day']

    # Gộp dữ liệu
    if not real_df.empty:
        # Xác định features có trong CSV thật
        real_has_pm = all(c in real_df.columns for c in ['PM2_5','PM10','NO2','CO'])
        if real_has_pm:
            features_use = FEATURES_FULL
            print(f"✅ CSV có đủ PM2.5/PM10/NO2/CO — dùng {len(features_use)} features!")
        else:
            features_use = FEATURES_BASIC
            print(f"⚠️  CSV chưa có PM2.5 — dùng {len(features_use)} features cơ bản")

        real_clean = real_df[features_use + ['OWM_AQI']].dropna()
        # Nhân trọng số dữ liệu thật x100
        real_weighted = pd.concat([real_clean] * 100, ignore_index=True)

        # Sim data chỉ dùng features tương ứng
        sim_clean = sim_df[features_use + ['OWM_AQI']]
        combined  = pd.concat([sim_clean, real_weighted], ignore_index=True)
        print(f"📊 Tổng: {len(sim_clean)} mẫu mô phỏng + {len(real_weighted)} mẫu thật (x100)")
    else:
        features_use = FEATURES_BASIC
        combined = sim_df[features_use + ['OWM_AQI']]
        print("ℹ️  Chỉ dùng dữ liệu mô phỏng")

    X = combined[features_use]
    y = combined['OWM_AQI']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42)

    # Huấn luyện Random Forest (chính)
    print("\n🌲 Đang huấn luyện Random Forest (300 cây)...")
    rf_model = RandomForestRegressor(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1
    )
    rf_model.fit(X_train, y_train)
    rf_preds = rf_model.predict(X_test)
    rf_mae   = mean_absolute_error(y_test, rf_preds)
    rf_r2    = r2_score(y_test, rf_preds)
    print(f"   RF  — MAE: {rf_mae:.3f} | R²: {rf_r2:.3f} ({rf_r2*100:.1f}%)")

    # Huấn luyện Gradient Boosting (so sánh)
    print("🚀 Đang huấn luyện Gradient Boosting...")
    gb_model = GradientBoostingRegressor(
        n_estimators=200,
        learning_rate=0.08,
        max_depth=6,
        random_state=42
    )
    gb_model.fit(X_train, y_train)
    gb_preds = gb_model.predict(X_test)
    gb_mae   = mean_absolute_error(y_test, gb_preds)
    gb_r2    = r2_score(y_test, gb_preds)
    print(f"   GB  — MAE: {gb_mae:.3f} | R²: {gb_r2:.3f} ({gb_r2*100:.1f}%)")

    # Chọn model tốt hơn
    if rf_r2 >= gb_r2:
        best_model = rf_model
        best_name  = "Random Forest"
        best_mae, best_r2 = rf_mae, rf_r2
    else:
        best_model = gb_model
        best_name  = "Gradient Boosting"
        best_mae, best_r2 = gb_mae, gb_r2
    print(f"\n🏆 Model tốt nhất: {best_name}")

    # Tầm quan trọng features
    importance = pd.Series(best_model.feature_importances_, index=features_use)
    importance = importance.sort_values(ascending=False)
    print(f"\n🔍 TẦM QUAN TRỌNG CÁC YẾU TỐ:")
    for feat, val in importance.items():
        bar = "█" * int(val * 50)
        print(f"   {feat:<15} {bar} {val:.3f}")

    # Lưu model + metadata
    model_data = {
        'model':        best_model,
        'model_name':   best_name,
        'features':     features_use,
        'has_pm_data':  'PM2_5' in features_use,
        'mae':          best_mae,
        'r2':           best_r2,
        'trained_at':   pd.Timestamp.now().strftime('%Y-%m-%d %H:%M'),
        'n_real_rows':  len(real_df) if not real_df.empty else 0,
    }
    joblib.dump(model_data, 'airsense_model.pkl')

    print(f"\n✅ Đã lưu model vào: airsense_model.pkl")
    print(f"   Model:    {best_name}")
    print(f"   MAE:      {best_mae:.3f} bậc AQI")
    print(f"   R²:       {best_r2*100:.1f}%")
    print(f"   Features: {len(features_use)} ({', '.join(features_use[:4])}...)")
    print(f"   Dữ liệu thật: {len(real_df)} dòng")
    print("=" * 55)
    print("  Chạy app.py để xem Dashboard!")
    print("=" * 55)

if __name__ == "__main__":
    train()