FROM python:3.12-slim
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION
RUN useradd --uid 10001 --no-create-home app && mkdir /data && chown app /data
WORKDIR /srv
COPY app.py .
USER app
EXPOSE 8000
CMD ["python", "app.py"]
