#!/bin/bash
set -eo pipefail  # Fail on errors and pipeline errors

INPUT_FILE="/data/options.json"

# Single pass processing combining both env sources
while IFS= read -r line; do
    [[ -z "$line" ]] && continue  # Skip empty lines
    key="${line%%=*}"
    value="${line#*=}"

    case "$key" in
        *KEY*|*TOKEN*|*SECRET*|*PASSWORD*)
            echo "Setting environment variable: $key=<redacted>"
            ;;
        *)
            echo "Setting environment variable: $key=${value@Q}"
            ;;
    esac
    export "$key"="$value"
done < <(
    < "$INPUT_FILE" jq -r \
    '(
        to_entries[] |
        select(.key != "env_vars") |
        "\(.key)=\(.value | tostring)"
    ),
    (
        .env_vars[]? |
        "\(.name)=\(.value | tostring)"
    )'
)

# Normalize port environment variable for upstream Open WebUI
# Many upstream scripts expect PORT/WEBUI_PORT/OPEN_WEBUI_PORT rather than lowercase 'port'
# If the user explicitly set PORT via env_vars, honor that; otherwise, force PORT to match the add-on 'port'.
user_defined_port_env="$({ < "$INPUT_FILE" jq -r '.env_vars[]? | select(.name == "PORT") | .value' || true; } | head -n 1)"
if [ -n "${port:-}" ]; then
    if [ -z "$user_defined_port_env" ]; then
        export PORT="$port"
    fi
    export WEBUI_PORT="${WEBUI_PORT:-$port}"
    export OPEN_WEBUI_PORT="${OPEN_WEBUI_PORT:-$port}"
    echo "Using port: ${PORT} (WEBUI_PORT=${WEBUI_PORT}, OPEN_WEBUI_PORT=${OPEN_WEBUI_PORT})"
fi

# Persist the generated secret key in the add-on data folder. Upstream
# otherwise writes .webui_secret_key in the container working directory,
# which is lost when the container is recreated.
if [ -z "${WEBUI_SECRET_KEY:-}" ] && [ -z "${WEBUI_SECRET_KEY_FILE:-}" ]; then
    export WEBUI_SECRET_KEY_FILE="/app/backend/data/.webui_secret_key"
    echo "Using persistent WEBUI_SECRET_KEY_FILE: ${WEBUI_SECRET_KEY_FILE}"
fi

# Direct HTTPS through Uvicorn requires both certificate and key. Fail with a
# clear message instead of letting Uvicorn report a bare FileNotFoundError.
if [ -n "${UVICORN_SSL_CERTFILE:-}" ] || [ -n "${UVICORN_SSL_KEYFILE:-}" ]; then
    if [ -z "${UVICORN_SSL_CERTFILE:-}" ] || [ -z "${UVICORN_SSL_KEYFILE:-}" ]; then
        echo "ERROR: UVICORN_SSL_CERTFILE and UVICORN_SSL_KEYFILE must both be set for direct HTTPS." >&2
        exit 1
    fi
    if [ ! -r "$UVICORN_SSL_CERTFILE" ]; then
        echo "ERROR: UVICORN_SSL_CERTFILE is not readable inside the add-on: $UVICORN_SSL_CERTFILE" >&2
        exit 1
    fi
    if [ ! -r "$UVICORN_SSL_KEYFILE" ]; then
        echo "ERROR: UVICORN_SSL_KEYFILE is not readable inside the add-on: $UVICORN_SSL_KEYFILE" >&2
        exit 1
    fi
    echo "Direct HTTPS enabled with certificate: $UVICORN_SSL_CERTFILE"
fi

cd /app/backend
exec ./start.sh
