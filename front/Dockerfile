# =========================================================
# Code & Bite - Streamlit Frontend
# 컨테이너 내부 포트: 8501 (Streamlit 기본)
# =========================================================
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 8501

# Streamlit 을 0.0.0.0 으로 바인딩하여 외부에서 접근 가능하게 함
# CORS / XSRF 보호는 EC2 단일 호스트 환경에서 비활성화 (간단한 데모 목적)
CMD ["streamlit", "run", "app.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true", \
     "--browser.gatherUsageStats=false"]
