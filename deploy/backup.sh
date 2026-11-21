#!/bin/sh
set -eu
umask 077

: "${OVELAH_PRIVATE_ENV:?Set the private Compose environment path}"
: "${OVELAH_COMPOSE_PROJECT:?Set the exact Compose project to back up}"
: "${OVELAH_BACKUP_OBJECT_SOURCE:?Set the read-only rclone source for the private app bucket}"
: "${RESTIC_REPOSITORY:?Set an independent, private backup repository}"
: "${RESTIC_PASSWORD_FILE:?Set the path to the backup encryption password file}"

cd "$(dirname "$0")/.."
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
compose() {
    docker compose -p "$OVELAH_COMPOSE_PROJECT" --env-file "$OVELAH_PRIVATE_ENV" \
        -f docker-compose.yml -f compose.production.yml "$@"
}

compose exec -T postgres sh -ec 'pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "$scratch/database.dump"
compose exec -T postgres pg_restore --list < "$scratch/database.dump" > /dev/null
mkdir "$scratch/objects"
# Object keys are immutable. Copy after the dump to include everything it references.
rclone copy "$OVELAH_BACKUP_OBJECT_SOURCE" "$scratch/objects"
(cd "$scratch" && restic backup --tag ovelah-production -- database.dump objects)
