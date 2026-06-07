# 🐸 桌宠 - 奶蛙

一个可爱的桌面宠物小奶蛙，基于 Python + tkinter 实现，支持 **Windows** 和 **macOS**。

## ✨ 功能

- 🧍 **待机动画** — 呼吸式上下浮动
- 🚶 **走路动画** — 乒乓循环播放
- 😂 **捧腹大笑** — 24 帧大笑序列
- 🔄 **变换形态** — 奶虫 → 奶蹦 → 奶吉 → 奶熊 → 奶涂 → 奶donk
- 😛 **比耶吐舌头** — 双击切换
- 🧘 **自动状态链** — 待机 → 打坐 → 躺下 → 趴下（自动切换）
- 👋 **隐藏/托盘** — 右键菜单操作
- 🖱️ **拖拽移动** — 左键拖拽随意摆放

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 直接运行

```bash
python idle_pet.py
```

### Windows 用户

双击 `run_pet.vbs` 即可无窗口后台启动，或直接运行 `奶蛙桌面宠物.exe`。

### macOS 用户

```bash
python3 idle_pet.py
```

## 📦 构建打包

### Windows (.exe)

```bash
pyinstaller --clean --noconfirm 桌宠-奶蛙.spec
# 输出: dist/奶蛙桌面宠物.exe
```

### macOS (.dmg)

**在 Mac 上执行：**

```bash
chmod +x build_mac.sh
./build_mac.sh
```

脚本会自动完成：
1. 安装依赖
2. 从 PNG 生成 .icns 图标
3. 用 PyInstaller 构建 .app
4. 打包为 .dmg 文件

**输出：**
- `dist/奶蛙桌面宠物.app` — 可直接运行
- `dist/奶蛙桌面宠物-macOS.dmg` — 可分发的安装包

## 📁 项目结构

```
桌宠（奶蛙）/
├── idle_pet.py              # 主程序
├── run_pet.vbs              # Windows 无窗口启动脚本
├── 桌宠-奶蛙.spec            # PyInstaller 打包配置 (Windows)
├── 桌宠-奶蛙-mac.spec        # PyInstaller 打包配置 (macOS)
├── build_mac.sh             # macOS DMG 构建脚本
├── requirements.txt         # Python 依赖
├── walk_frames/             # 走路帧动画 (40 帧)
├── laugh_frames/            # 大笑帧动画 (24 帧)
├── 奶蛙桌面宠物.exe          # Windows 已构建版本
├── icon.ico / 图标1.ico     # Windows 图标
└── *.png / *.jpg / *.mp4   # 各状态素材
```

## 🛠️ 技术栈

- **GUI**: Tkinter（透明窗口 + 绿幕抠图）
- **图像处理**: Pillow + NumPy（背景去除、形态处理）
- **打包**: PyInstaller
- **单实例**: UDP socket 通信

## 📄 License

MIT
