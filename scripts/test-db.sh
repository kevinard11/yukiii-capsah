#!/bin/sh
# Gunakan cluster sementara tanpa port publik. Volume dibuang bersama container.
set -eu
name="capsah-check-$$"
trap 'docker stop "$name" >/dev/null' EXIT
docker run --rm -d --network none --name "$name" -e POSTGRES_USER=capsah -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18-alpine >/dev/null
for i in $(seq 1 30); do
    if docker exec "$name" pg_isready -h 127.0.0.1 -U capsah >/dev/null; then break; fi
    sleep 1
done
url=postgresql+psycopg://capsah@127.0.0.1/capsah
docker run --rm --network "container:$name" -e DATABASE_URL="$url" -e CAPSAH_TEST_DATABASE="$url" capsah-tests sh -ec 'alembic upgrade head && python -m pytest -p no:cacheprovider -q'
