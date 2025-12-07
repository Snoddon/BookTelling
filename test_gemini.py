import os
import google.generativeai as genai

# 设置 API Key
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("❌ 请先设置 GEMINI_API_KEY 环境变量")

print(api_key)

genai.configure(api_key=api_key)

# 测试正确模型
model = genai.GenerativeModel("gemini-3-pro-preview")  # ← 关键！

try:
    response = model.generate_content("What is the capital of France?")
    print("✅ 成功！响应:", response.text.strip())
except Exception as e:
    print("❌ 失败:", str(e))
