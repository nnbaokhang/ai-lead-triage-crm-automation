FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && groupadd -g 10001 app && useradd -u 10001 -g app app && mkdir /data && chown app:app /data
COPY triage.py app.py worker.py index.html ./
USER app
ENV PYTHONDONTWRITEBYTECODE=1 DB_PATH=/data/triage.db
EXPOSE 8080
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8080"]
