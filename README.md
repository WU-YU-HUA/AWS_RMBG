## 建立Docker Container
docker build -t aws .

docker run -p 8000:8000 aws

## Testing Run
docker run --rm -p 8000:8000 aws

## FASTAPI Doc
http://localhost:8000/docs