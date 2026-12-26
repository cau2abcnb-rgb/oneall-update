#!/bin/sh
set -eu
APP_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
[ -x "$APP_DIR/oneall" ] && "$APP_DIR/oneall" --restore-all || true
echo "Da khoi phuc app da an. Gio co the xoa thu muc: $APP_DIR (va ONE_ALL_RESTORE neu muon)."
