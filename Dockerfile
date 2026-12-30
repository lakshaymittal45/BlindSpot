FROM python:3.11-slim
WORKDIR /lab
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/ ./backend/
COPY web web
COPY results results
COPY data/count.jsonl data/tasks.zip ./data/
ENV BLINDSPOT_DB=/store/runs.sqlite
VOLUME /store
CMD ["python","-m","uvicorn","server:app","--app-dir","backend","--host","0.0.0.0","--port","8765"]

