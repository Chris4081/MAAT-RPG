#!/bin/bash
cd -- "$(dirname -- "$0")" || exit 1
exec bash packaging/setup/bootstrap.sh --qwen4 "$@"
