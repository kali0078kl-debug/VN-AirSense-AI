import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

def analyze():
    # 1. Đọc dữ liệu từ file CSV
    try:
        df = pd.read_csv("air_quality_data.csv")
    except FileNotFoundError:
        print("Chưa có file dữ liệu! Hãy chạy collect_data.py trước.")
        return

    print("--- THÔNG TIN DỮ LIỆU HIỆN TẠI ---")
    print(df.info())
    print("\n5 dòng dữ liệu đầu tiên:")
    print(df.head())

    # 2. Vẽ biểu đồ (Nếu chỉ có 1 dòng thì sẽ hiện điểm, có nhiều dòng sẽ hiện đường)
    plt.figure(figsize=(10, 6))
    sns.set_style("whitegrid")

    # Vẽ biểu đồ Nhiệt độ và Độ ẩm
    plt.subplot(2, 1, 1)
    plt.plot(df['Timestamp'], df['Temperature'], marker='o', label='Nhiệt độ (°C)', color='orange')
    plt.plot(df['Timestamp'], df['Humidity'], marker='s', label='Độ ẩm (%)', color='blue')
    plt.title("Biến động Nhiệt độ và Độ ẩm")
    plt.legend()
    plt.xticks(rotation=45)

    # Vẽ biểu đồ AQI
    plt.subplot(2, 1, 2)
    plt.bar(df['Timestamp'], df['OWM_AQI'], color='green', alpha=0.6, label='Chỉ số AQI (OpenWeather)')
    plt.title("Chỉ số Chất lượng Không khí (AQI)")
    plt.legend()
    plt.xticks(rotation=45)

    plt.tight_layout()
    
    # Lưu biểu đồ ra file ảnh để sau này đưa vào báo cáo
    plt.savefig("data_analysis_chart.png")
    print("\n✅ Đã tạo biểu đồ phân tích: data_analysis_chart.png")
    plt.show()

if __name__ == "__main__":
    analyze()
