# Anubhav for a server (Linux). Works on Hugging Face Spaces with the Docker option.
FROM node:22-slim AS site
WORKDIR /app/site
COPY site/package.json site/package-lock.json ./
RUN npm ci
COPY site/ ./
RUN npm run build

FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libssl3 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY scripts/get_ai.py scripts/
RUN python scripts/get_ai.py
COPY . .
COPY --from=site /app/anubhav/dist anubhav/dist
RUN mkdir -p /data-live && chown user /app/data /app/data/model /data-live
USER user
# Set ANUBHAV_SECRET and ANUBHAV_DESK_KEY as secrets on the server. Without a disk, accounts are lost at each restart.
ENV HOST=0.0.0.0 PORT=7860 ANUBHAV_DB=/data-live/anubhav.db
EXPOSE 7860
CMD ["python", "run.py"]
