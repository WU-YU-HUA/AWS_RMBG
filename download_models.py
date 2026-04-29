# download_models.py
from rembg import new_session

# 定義你要使用的模型
models = ["silueta", "birefnet-general"]

for model in models:
    print(f"正在預下載模型: {model}...")
    new_session(model)
print("模型下載完成！")