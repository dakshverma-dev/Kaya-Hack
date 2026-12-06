# Hosted KitProof demonstration: local Tesseract OCR, SQLite and a private
# sample workspace per browser. Run locally with:
#   docker build -t kitproof . && docker run -p 7860:7860 kitproof
FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 kitproof
WORKDIR /app

COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=kitproof:kitproof kitproof ./kitproof
COPY --chown=kitproof:kitproof fixtures ./fixtures
COPY --chown=kitproof:kitproof run_mcp.py ./

USER kitproof
ENV PYTHONUNBUFFERED=1 PORT=7860
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/health')"
CMD ["python", "-m", "kitproof.web", "--public", "--host", "0.0.0.0", "--port", "7860", "--db", "/tmp/kitproof/template.sqlite3"]
