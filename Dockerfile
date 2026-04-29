# 1. 使用輕量級 Python 映像檔
FROM python:3.11-slim

# 2. 設定工作目錄
WORKDIR /app

# 3. 安裝系統依賴 (rembg 底層 OpenCV 需要這些)
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 4. 複製套件清單並安裝
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. 複製所有程式碼
COPY . .

# 6. 【關鍵】在 Build 階段就下載 AI 模型
# rembg 預設會存放在 /root/.u2net/
RUN python download_models.py

# 7. 開放 8000 埠口
EXPOSE 8000

# 8. 啟動指令 (使用 1 個 Worker 以節省 CPU 資源)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]