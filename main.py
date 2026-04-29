import os
from dotenv import load_dotenv
import boto3
import uuid
import requests
from io import BytesIO
from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from rembg import remove, new_session
from PIL import Image
from fastapi.responses import StreamingResponse  # 必須匯入這個

load_dotenv()
app = FastAPI()

# --- 1. 預載入模型 ---
print("正在啟動 AI 模型 (silueta & birefnet-general)...")
sessions = {
    "silueta": new_session("silueta"),
    "birefnet": new_session("birefnet-general")
}

# --- 2. AWS S3 設定 (建議透過環境變數傳入) ---
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", None)
S3_REGION = os.getenv("AWS_REGION", None)

s3_client = boto3.client('s3')

# --- 3. 核心共用邏輯 ---

def process_and_upload(image_bytes: bytes, model_type: str):
    """核心邏輯：去背 -> 上傳 S3 -> 回傳網址"""
    try:
        input_image = Image.open(BytesIO(image_bytes))
        # 針對手機 App，1024px 或 1280px 通常綽綽有餘
        MAX_SIZE = 1024 
        if max(input_image.size) > MAX_SIZE:
            # thumbnail 會自動維持比例
            input_image.thumbnail((MAX_SIZE, MAX_SIZE), Image.Resampling.LANCZOS)
        # 執行去背
        output_image = remove(input_image, session=sessions[model_type])
        
        # 轉為 PNG
        buffer = BytesIO()
        output_image.save(buffer, format="PNG")
        buffer.seek(0)
        
        # 上傳 S3
        file_extension = "png"
        if S3_BUCKET_NAME and S3_REGION:
            s3_key = f"processed/{uuid.uuid4()}.{file_extension}"
            
            s3_client.upload_fileobj(
                buffer,
                S3_BUCKET_NAME,
                s3_key,
                ExtraArgs={'ContentType': 'image/png'}
            )
            
            return f"https://{S3_BUCKET_NAME}.s3.{S3_REGION}.amazonaws.com/{s3_key}"

        return buffer  # 本地測試用，實際部署時應該上傳 S3 並回傳 URL
    
    except Exception as e:
        print(f"處理失敗: {e}")
        return None

# --- 4. API 端點 ---

# 形式 2: 直接傳照片 -> 使用 silueta (快速)
@app.post("/remove-bg/upload/")
async def from_file(file: UploadFile = File(...)):
    """傳入本地照片，使用快速模型 (silueta)"""
    content = await file.read()
    result = process_and_upload(content, "silueta")
    
    if not result:
        raise HTTPException(status_code=500, detail="圖片處理或上傳失敗")
        
    if isinstance(result, str):
        # 如果是網址，回傳 JSON
        return {"status": "success", "model": "silueta", "url": result}
    else:
        # 如果是 BytesIO (本地模式)，回傳圖片串流，讓 Postman 直接顯示圖
        return StreamingResponse(result, media_type="image/png")

# 形式 1: 傳入網址 -> 使用 birefnet-general (高品質)
@app.post("/remove-bg/url/")
async def from_url(image_url: str = Body(..., embed=True)):
    """傳入圖片網址，使用高品質模型 (birefnet-general)"""
    try:
        response = requests.get(image_url, timeout=10)
        response.raise_for_status()
        content = response.content
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"無法從網址取得圖片: {e}")
    
    result = process_and_upload(content, "birefnet")
    
    if not result:
        raise HTTPException(status_code=500, detail="高品質模型處理失敗")
        
    if isinstance(result, str):
        # 如果是網址，回傳 JSON
        return {"status": "success", "model": "silueta", "url": result}
    else:
        # 如果是 BytesIO (本地模式)，回傳圖片串流，讓 Postman 直接顯示圖
        return StreamingResponse(result, media_type="image/png")