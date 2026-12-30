FROM python:3.12-slim
RUN useradd --create-home app
WORKDIR /app
COPY app.py .
ENV PYTHONUNBUFFERED=1
USER app
CMD ["python", "app.py"]
