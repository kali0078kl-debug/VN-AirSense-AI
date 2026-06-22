@echo off
title VN-AirSense - Thu thap du lieu tu dong
echo ================================================
echo   VN-AirSense: Dang khoi dong thu thap du lieu
echo   Lay du lieu moi 30 phut tu dong
echo   Khong dong cua so nay!
echo ================================================
echo.

:: Chuyển vào thư mục chứa project (đổi đường dẫn nếu cần)
cd /d "%~dp0"

:: Chạy Python
python collect_data.py

:: Nếu bị lỗi thì dừng lại để xem thông báo
pause
