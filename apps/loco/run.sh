#!/bin/sh
cd "$(dirname "$0")"
export LOCO_ENV=production
exec ./target/release/loco-cli start
