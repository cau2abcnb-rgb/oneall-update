#!/bin/sh
# Phim kiem hiep (kenh YouTube chinh thuc): dung chung trinh phat cua Giai tri.
export GIAITRI_START=kiemhiep
exec sh "$(cd "$(dirname "$0")" && pwd)/../GiaiTri/launch.sh"
