#!/bin/sh
# SPDX-License-Identifier: LicenseRef-MITNC-1.0
set -eu
: "${1:?Humanoit checkout}" "${2:?Blender binary}" "${3:?intersect.cpp}" "${4:?new output directory}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd)
python3 -B "$here/launch.py" "$1" "$4"
out=$(cd "$4" && pwd)
"$2" --factory-startup -t 2 -b -noaudio --disable-autoexec --python-exit-code 1 -P "$here/roundtrip.py" -- "$out"
python3 -B "$here/crossings.py" "$out" "$3"
python3 -B "$here/sole.py" "$out"
python3 -B "$here/verify.py" "$out" "$here/results.json"
