#!/bin/bash
set -e

echo "🔧 安装系统依赖..."
sudo dnf install -y \
    python3.11 python3.11-pip \
    ffmpeg libX11 libXext libXrender libXinerama libXrandr \
    libXcursor alsa-lib mesa-libGL

echo "📦 安装 Python 依赖..."
pip3.11 install --user -r ~/booktelling/requirements.txt

echo "✅ 依赖安装完成！"
