#!/bin/sh
# SPDX-License-Identifier: LicenseRef-MITNC-1.0
set -eu
: "${1:?pass the path of a new results directory}"
mkdir "$1"
output=$(cd "$1" && pwd)
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B experiment.py "$output"
python3 -B impact.py "$output"
python3 -B neural.py "$output"
python3 -B arm.py "$output"
python3 -B controls.py "$output"
python3 -B figure.py "$output"
python3 -B onset.py "$output"
