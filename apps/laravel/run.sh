#!/bin/sh
cd "$(dirname "$0")"
export APP_URL=http://127.0.0.1 APP_ENV=production APP_DEBUG=false LOG_LEVEL=error OTEL_SDK_DISABLED=true
export SERVER_HOST=127.0.0.1 DB_MAX_CONNECTIONS=16
export SERVER_PORT="${PORT:-8000}"
exec ./target/release/laravel
