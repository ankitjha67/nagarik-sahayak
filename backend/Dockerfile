# Nagarik Sahayak backend - FastAPI + Prisma (MongoDB) + Tesseract OCR.
# Builds and runs with NO secret keys; DEMO_MODE is set by docker-compose.
FROM python:3.11-slim

# Tesseract (with Hindi) is a real system dependency for reading scanned forms.
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-hin curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# emergentintegrations is an optional, non-PyPI provider the app lazy-imports;
# drop it so the image builds from public PyPI alone.
COPY requirements.txt ./
RUN grep -v '^emergentintegrations' requirements.txt > requirements.docker.txt \
    && pip install --no-cache-dir -r requirements.docker.txt

# prisma-client-py needs BOTH node and npm for `prisma generate`. Debian installs
# the binary as `nodejs` (no `node` symlink) and ships npm separately - without
# both on PATH, Prisma falls back to nodeenv, which breaks on newer Node version
# tags. Install node + npm and expose `node` so Prisma uses the global binaries.
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm \
    && { [ -e /usr/bin/node ] || ln -s "$(command -v nodejs)" /usr/bin/node; } \
    && node --version && npm --version \
    && rm -rf /var/lib/apt/lists/*

COPY . .
RUN python -m prisma generate

EXPOSE 8001

# Wait for the replica-set primary, push the schema, seed the demo citizen, serve.
CMD ["sh", "-c", "\
  python -m prisma db push --skip-generate && \
  (python scripts/seed_demo.py || true) && \
  python -m uvicorn server:app --host 0.0.0.0 --port 8001"]
