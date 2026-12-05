# TypeProctor 웹 앱 (TensorFlow 불필요: NumPy 로 추론)
# python:3.12-slim 은 amd64 / arm64(M1 Mac) 모두 지원한다.
FROM python:3.12-slim

WORKDIR /srv
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt

COPY common/ common/
COPY app/ app/

ENV MODEL_DIR=/srv/models \
    DB_PATH=/srv/data/typeproctor.db \
    PYTHONUNBUFFERED=1

EXPOSE 8000
WORKDIR /srv/app
# macOS 는 5000번 포트를 AirPlay 가 쓰는 경우가 있어 8000번을 사용
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "app:app"]
