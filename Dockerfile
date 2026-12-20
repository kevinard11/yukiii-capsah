FROM python:3.12-alpine3.25 AS api
WORKDIR /app
RUN apk upgrade --no-cache
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
USER 10001:10001
CMD ["sh","-ec","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]

FROM api AS test
USER root
RUN pip install --no-cache-dir pytest ruff
USER 10001:10001
CMD ["python","-m","pytest","-p","no:cacheprovider"]

# Aset Vue bersifat statis. Jalankan Node secara native, tanpa emulasi QEMU.
FROM --platform=$BUILDPLATFORM node:22-alpine AS web
WORKDIR /src
COPY frontend/package*.json .
RUN npm ci --ignore-scripts
COPY frontend/ .
RUN npm run build

FROM api AS runtime
COPY --from=web /src/dist ./dist
EXPOSE 8000
