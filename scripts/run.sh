#!/bin/bash
cd ~/booktelling
source ~/.bashrc  # 确保加载 GEMINI_API_KEY

# 使用明确的 Python 3.11
python3.11 src/main.py "$@"
