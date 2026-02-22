FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies for PDF processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    # Tesseract OCR (with Turkish and English)
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-tur \
    # Poppler (for pdf2image)
    poppler-utils \
    # OpenCV dependencies (updated for Debian Trixie)
    libgl1 \
    libglib2.0-0 \
    # Ghostscript (for Camelot)
    ghostscript \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY app /app/app

RUN mkdir -p /app/data/uploads

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
