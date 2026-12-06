#!/bin/bash
export TEST_BEFORE_ACQUIRE=0
exec "$(dirname "$0")/../axum/run.sh"
