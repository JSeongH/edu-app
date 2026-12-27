FROM python:3.12-slim
RUN useradd --create-home --uid 1000 app
WORKDIR /app
COPY app.py .
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER app
CMD ["python", "app.py"]
