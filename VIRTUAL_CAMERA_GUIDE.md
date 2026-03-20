# 虚拟摄像头使用指南 - 接入B站直播和微信视频

## 方案一：OBS虚拟摄像头 (推荐 ⭐)

适用于 Windows/Mac/Linux，兼容性最好，支持微信、钉钉、腾讯会议、B站直播等所有软件。

### 安装步骤

1. **安装OBS Studio**
   - 下载地址: https://obsproject.com/download
   - 安装时勾选"虚拟摄像头"组件

2. **安装Python依赖**
   ```bash
   pip install opencv-python numpy
   ```

3. **启动虚拟摄像头**
   ```bash
   # 命令行模式
   python virtual_camera_obs.py
   
   # 图形界面模式
   python virtual_camera_obs.py --gui
   ```

4. **在OBS中设置**
   - 打开OBS Studio
   - 来源面板点击 `+` → `窗口捕获`
   - 选择窗口: "虚拟摄像头 - 人脸模糊..."
   - 调整窗口大小适应画布
   - 菜单栏: `工具` → `虚拟摄像头` → `启动`

5. **在直播/聊天软件中选择摄像头**
   - **微信视频**: 设置 → 视频 → 摄像头 → 选择 "OBS Virtual Camera"
   - **钉钉**: 设置 → 视频 → 摄像头 → 选择 "OBS Virtual Camera"
   - **腾讯会议**: 设置 → 视频 → 摄像头 → 选择 "OBS Virtual Camera"
   - **B站直播姬**: 直播设置 → 视频 → 摄像头 → 选择 "OBS Virtual Camera"
   - **抖音直播**: 同样选择 "OBS Virtual Camera"

### 快捷键

| 按键 | 功能 |
|------|------|
| Q | 退出 |
| S | 切换模糊方法 (高斯/像素化) |
| +/- | 调整模糊强度 |
| F | 全屏切换 |

---

## 方案二：直接虚拟摄像头 (pyvirtualcam)

适用于需要直接创建虚拟摄像头设备的场景。

### Windows 安装步骤

1. **安装虚拟摄像头驱动** (二选一)
   
   **选项A: OBS Virtual Camera** (推荐)
   - 安装OBS Studio后自带
   
   **选项B: UnityCapture** (轻量级)
   - 下载: https://github.com/schellingb/UnityCapture
   - 解压后运行 `Install.bat`

2. **安装Python依赖**
   ```bash
   pip install pyvirtualcam opencv-python numpy
   ```

3. **启动虚拟摄像头**
   ```bash
   python virtual_camera.py
   ```

4. **在软件中选择摄像头**
   - 选择 "OBS Virtual Camera" 或 "Unity Video Capture"

### Mac 安装步骤

1. **安装 OBS Virtual Camera**
   ```bash
   brew install obs
   ```

2. **安装Python依赖**
   ```bash
   pip install pyvirtualcam opencv-python numpy
   ```

3. **启动**
   ```bash
   python virtual_camera.py
   ```

### Linux 安装步骤

1. **安装 v4l2loopback**
   ```bash
   # Ubuntu/Debian
   sudo apt-get install v4l2loopback-dkms
   
   # 加载模块
   sudo modprobe v4l2loopback devices=1
   ```

2. **安装Python依赖**
   ```bash
   pip install pyvirtualcam opencv-python numpy
   ```

3. **启动**
   ```bash
   python virtual_camera.py
   ```

---

## 命令行参数

### virtual_camera.py 参数

```bash
python virtual_camera.py [选项]

选项:
  -f, --face PATH         人脸检测模型路径 (默认: opencv-face-blurring/face_detector)
  -d, --device ID         摄像头设备ID (默认: 0)
  -m, --method METHOD     模糊方法: simple(高斯) 或 pixelated(像素化) (默认: simple)
  --factor FLOAT          高斯模糊强度 1.0-10.0 (默认: 3.0)
  --blocks INT            像素化块数 5-50 (默认: 20)
  -c, --confidence FLOAT  人脸检测置信度 0.0-1.0 (默认: 0.5)
  --width INT             输出宽度 (默认: 1280)
  --height INT            输出高度 (默认: 720)
  --fps INT               输出帧率 (默认: 30)
```

### 使用示例

```bash
# 基本使用
python virtual_camera.py

# 使用像素化模糊
python virtual_camera.py --method pixelated --blocks 15

# 指定摄像头和分辨率
python virtual_camera.py --device 1 --width 1920 --height 1080

# 更强的模糊效果
python virtual_camera.py --factor 5.0
```

### virtual_camera_obs.py 参数

```bash
python virtual_camera_obs.py [选项]

选项:
  --gui                   使用图形界面
  -d, --device ID         摄像头设备ID
  -m, --method METHOD     模糊方法
  --width INT             宽度
  --height INT            高度
  # 其他参数同上
```

---

## 各平台软件兼容性

| 软件 | OBS方案 | pyvirtualcam方案 | 备注 |
|------|---------|------------------|------|
| 微信PC版 | ✅ 完美 | ✅ 完美 | 微信3.9+支持 |
| 微信Web版 | ✅ 完美 | ✅ 完美 | 浏览器中选择 |
| 钉钉 | ✅ 完美 | ✅ 完美 | |
| 腾讯会议 | ✅ 完美 | ✅ 完美 | |
| 飞书 | ✅ 完美 | ✅ 完美 | |
| B站直播姬 | ✅ 完美 | ✅ 完美 | 推荐OBS方案 |
| 抖音直播伴侣 | ✅ 完美 | ✅ 完美 | |
| OBS Studio | ✅ 完美 | ✅ 完美 | 套娃警告 |
| Zoom | ✅ 完美 | ✅ 完美 | |
| Teams | ✅ 完美 | ✅ 完美 | |
| Skype | ✅ 完美 | ✅ 完美 | |
| QQ视频 | ✅ 完美 | ✅ 完美 | |

---

## 常见问题

### Q: 微信检测不到虚拟摄像头？

**A:** 微信PC版有时会限制虚拟摄像头。解决方法：
1. 使用OBS方案，选择 "OBS Virtual Camera"
2. 确保OBS虚拟摄像头已启动
3. 重启微信
4. 如果仍不行，尝试使用网页版微信

### Q: 画面卡顿？

**A:** 
1. 降低分辨率: `--width 640 --height 480`
2. 降低帧率: `--fps 15`
3. 降低人脸检测频率
4. 关闭其他占用摄像头的程序

### Q: 人脸检测不准确？

**A:**
1. 调整置信度: `-c 0.3` (降低阈值检测更多人脸)
2. 确保光线充足
3. 正对摄像头

### Q: 如何只模糊特定区域？

**A:** 目前自动检测所有人脸。如需只模糊特定区域，可以修改代码添加ROI限制。

### Q: 模糊效果不够强？

**A:**
- 高斯模糊: `--factor 10.0` (最大)
- 像素化: `--blocks 5` (块数越少越模糊)

### Q: 如何保存处理后的视频？

**A:** 可以配合OBS的录制功能，或使用以下命令：
```bash
# 使用ffmpeg录制虚拟摄像头
ffmpeg -f dshow -i video="OBS Virtual Camera" output.mp4
```

---

## 性能优化建议

1. **分辨率**: 720p足够，1080p会占用更多CPU
2. **帧率**: 25-30fps即可，不需要60fps
3. **检测频率**: 可以每2-3帧检测一次人脸，而不是每帧都检测
4. **硬件加速**: 如果有NVIDIA显卡，可以使用CUDA加速OpenCV

---

## 安全提示

⚠️ **重要**: 本工具仅用于保护隐私，请勿用于：
- 逃避监控的非法活动
- 欺骗他人进行诈骗
- 任何违法行为

使用本工具产生的任何后果由使用者自行承担。

---

## 技术支持

如有问题，请检查：
1. 摄像头是否被其他程序占用
2. 模型文件是否存在
3. Python依赖是否正确安装
4. 虚拟摄像头驱动是否正确安装
