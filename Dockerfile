FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends cups cups-client curl tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir flask gunicorn pymupdf pillow

WORKDIR /app
COPY printhub /app/printhub
COPY app.py /app/app.py
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENV DATA_DIR=/data
VOLUME ["/data"]
EXPOSE 8095

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8095/health || exit 1

CMD ["/app/entrypoint.sh"]
