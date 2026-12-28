FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY *.py ./
COPY market ./market
COPY sql ./sql
COPY research ./research
CMD ["python", "scheduler.py"]
