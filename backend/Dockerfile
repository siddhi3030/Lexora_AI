FROM python:3.12-slim

RUN pip install --no-cache-dir uv

# scan/extraction.py's OCR engine (Phase B, 2026-07-28: switched from rapidocr-onnxruntime
# to Tesseract — see that module's docstring for why). pytesseract shells out to a system
# `tesseract` binary rather than bundling a model in the Python package, so it has to be
# installed here explicitly; tesseract-ocr-hin is the Devanagari trained-data pack that
# makes Hindi/mixed-script scans work at all.
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-hin \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY generation ./generation
COPY retrieval ./retrieval
COPY ingestion ./ingestion
COPY accounts ./accounts
COPY conversations ./conversations
COPY scan ./scan
COPY services ./services

RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD ["uv", "run", "--frozen", "--no-dev", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
