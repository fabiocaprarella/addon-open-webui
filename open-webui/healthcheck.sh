#!/bin/bash
set -u

OPTIONS_FILE="${OPTIONS_FILE:-/data/options.json}"

read_option() {
    jq -r --arg key "$1" '.[$key] // empty' "$OPTIONS_FILE" 2>/dev/null | head -n 1
}

read_env_var() {
    jq -r --arg name "$1" '.env_vars[]? | select(.name == $name) | .value' "$OPTIONS_FILE" 2>/dev/null | head -n 1
}

port="$(read_env_var PORT)"
if [ -z "$port" ]; then
    port="$(read_option port)"
fi
port="${port:-8080}"

scheme="http"
curl_args=(-fsS --max-time 5)
if [ -n "$(read_env_var UVICORN_SSL_CERTFILE)" ] && [ -n "$(read_env_var UVICORN_SSL_KEYFILE)" ]; then
    scheme="https"
    # The certificate is issued for the public hostname, not 127.0.0.1.
    # This local check only verifies that the TLS server is responding.
    curl_args+=(--insecure)
fi

curl "${curl_args[@]}" "${scheme}://127.0.0.1:${port}/health" | jq -e '.status == true' >/dev/null
