#!/bin/sh
D="$(cd "$(dirname "$0")" && pwd)"
export APP_PY="$D/main.py"
exec sh "$D/../GiaiTri/launch.sh" "$@"
