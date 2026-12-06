# Hosted KitProof: local Tesseract OCR, accounts with durable workspaces
# (Vercel Blob when BLOB_READ_WRITE_TOKEN is set) and optional Hugging Face
# model features (HF_TOKEN). Guests get a private sample workspace per browser. Run locally with:
#   docker build -t kitproof . && docker run -p 7860:7860 kitproof
FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 kitproof
WORKDIR /app

COPY requirements.txt requirements-hosted.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements-hosted.txt

COPY --chown=kitproof:kitproof kitproof ./kitproof
COPY --chown=kitproof:kitproof fixtures ./fixtures
COPY --chown=kitproof:kitproof data/dev ./data/dev
COPY --chown=kitproof:kitproof run_mcp.py ./

USER kitproof
ENV PYTHONUNBUFFERED=1 PORT=7860
EXPOSE 7860
# The server listens on $PORT (Vercel, Cloud Run, Fly) and falls back to 7860.
CMD ["python", "-m", "kitproof.web", "--public", "--host", "0.0.0.0", "--db", "/tmp/kitproof/template.sqlite3"]
