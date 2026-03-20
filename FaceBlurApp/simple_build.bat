@echo off
chcp 65001 >nul
echo ========================================
echo 人脸模糊虚拟摄像头 - 打包工具
echo ========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请确保Python已安装并添加到PATH
    pause
    exit /b 1
)

:: 检查PyInstaller
pyinstaller --version >nul 2>&1
if errorlevel 1 (
    echo [信息] 正在安装PyInstaller...
    pip install pyinstaller
)

echo [1/4] 清理旧构建...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist *.spec del *.spec

echo [2/4] 打包应用程序...
pyinstaller --name="FaceBlurApp" ^
    --windowed ^
    --onefile ^
    --add-data "..\opencv-face-blurring\face_detector;face_detector" ^
    --hidden-import=cv2 ^
    --hidden-import=numpy ^
    --hidden-import=PyQt6 ^
    --hidden-import=PyQt6.QtCore ^
    --hidden-import=PyQt6.QtGui ^
    --hidden-import=PyQt6.QtWidgets ^
    --noconfirm ^
    main_app.py

if errorlevel 1 (
    echo [错误] 打包失败！
    pause
    exit /b 1
)

echo [3/4] 复制资源文件...
if not exist "dist\FaceBlurApp\face_detector" (
    xcopy /s /i /y "..\opencv-face-blurring\face_detector" "dist\FaceBlurApp\face_detector"
)

echo [4/4] 创建启动脚本...
echo @echo off > "dist\FaceBlurApp\启动人脸模糊虚拟摄像头.bat"
echo chcp 65001 ^>nul >> "dist\FaceBlurApp\启动人脸模糊虚拟摄像头.bat"
echo start "" "%%~dp0FaceBlurApp.exe" >> "dist\FaceBlurApp\启动人脸模糊虚拟摄像头.bat"

echo.
echo ========================================
echo 打包完成！
echo 输出目录: %CD%\dist\FaceBlurApp
echo.
echo 文件说明:
echo   - FaceBlurApp.exe: 主程序
echo   - 启动人脸模糊虚拟摄像头.bat: 启动脚本
echo   - face_detector/: 人脸检测模型
echo ========================================
pause
