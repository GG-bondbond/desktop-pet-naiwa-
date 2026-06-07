#!/bin/bash
# ============================================================
#  奶蛙桌面宠物 - macOS DMG 构建脚本
#  用法: chmod +x build_mac.sh && ./build_mac.sh
# ============================================================
set -e

echo "🐸 奶蛙桌面宠物 - macOS DMG 构建"
echo "========================================"

# --- 检查环境 ---
if [[ "$(uname)" != "Darwin" ]]; then
    echo "❌ 此脚本仅支持在 macOS 上运行"
    exit 1
fi

PYTHON=$(which python3 2>/dev/null || echo "")
if [ -z "$PYTHON" ]; then
    echo "❌ 未找到 python3，请先安装 Python（brew install python）"
    exit 1
fi
echo "✅ Python: $($PYTHON --version)"

# --- 安装依赖 ---
echo ""
echo "📦 安装 Python 依赖..."
$PYTHON -m pip install -r requirements.txt

# --- 创建 .icns 图标（从 PNG）---
echo ""
if [ -f "图标1.icns" ]; then
    echo "📌 图标已存在，跳过转换"
else
    echo "🖼️  生成 macOS 图标 (.icns)..."
    ICONSET_DIR="图标1.iconset"
    rm -rf "$ICONSET_DIR"
    mkdir -p "$ICONSET_DIR"

    # 从 PNG 生成各尺寸图标
    if [ -f "图标1.png" ]; then
        SRC_PNG="图标1.png"
    else
        echo "⚠️  未找到 图标1.png，尝试使用 icon.ico 转换..."
        # 用 Python 提取 ico 为 png
        $PYTHON -c "
from PIL import Image
img = Image.open('icon.ico')
img.save('_temp_icon.png')
"
        SRC_PNG="_temp_icon.png"
    fi

    # 生成各尺寸
    for size in 16 32 64 128 256 512; do
        sips -z $size $size "$SRC_PNG" --out "$ICONSET_DIR/icon_${size}x${size}.png" 2>/dev/null
        sips -z $((size*2)) $((size*2)) "$SRC_PNG" --out "$ICONSET_DIR/icon_${size}x${size}@2x.png" 2>/dev/null
    done

    iconutil -c icns "$ICONSET_DIR" -o "图标1.icns"
    rm -rf "$ICONSET_DIR" _temp_icon.png 2>/dev/null
    echo "✅ .icns 图标已生成"
fi

# --- PyInstaller 构建 ---
echo ""
echo "🔨 使用 PyInstaller 构建 .app..."
$PYTHON -m PyInstaller --clean --noconfirm "桌宠-奶蛙-mac.spec"

# --- 创建 DMG ---
echo ""
echo "💿 创建 DMG 安装包..."

APP_PATH="dist/奶蛙桌面宠物.app"
DMG_NAME="奶蛙桌面宠物-macOS.dmg"
DMG_PATH="dist/$DMG_NAME"

if [ ! -d "$APP_PATH" ]; then
    echo "❌ .app 未生成，检查 PyInstaller 构建日志"
    exit 1
fi

# 删除旧的 DMG
rm -f "$DMG_PATH"

# 创建 DMG
hdiutil create -volname "奶蛙桌面宠物" \
    -srcfolder "dist/奶蛙桌面宠物.app" \
    -ov -format UDZO \
    "$DMG_PATH"

echo ""
echo "========================================"
echo "✅ 构建完成！"
echo ""
echo "📁 .app 位置: dist/奶蛙桌面宠物.app"
echo "💿 DMG 位置: $DMG_PATH"
echo ""
echo "你可以将 DMG 文件分享给其他 Mac 用户"
echo "用户只需将 .app 拖入 /Applications 即可使用"
echo ""
echo "🧪 点击 dist/奶蛙桌面宠物.app 即可测试运行"
echo "========================================"

# --- 复制 DMG 到项目根目录 ---
cp "$DMG_PATH" "../奶蛙桌面宠物-macOS.dmg" 2>/dev/null || true
