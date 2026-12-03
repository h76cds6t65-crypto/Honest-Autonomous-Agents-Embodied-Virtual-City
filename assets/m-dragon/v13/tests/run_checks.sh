#!/usr/bin/env bash
set -eu
package_dir="$(cd "$(dirname "$0")/.." && pwd)"
testwork="$(mktemp -d "${TMPDIR:-/tmp}/dragon-m13-XXXXXXXX")"
blender_bin="${BLENDER_BIN:-blender}"
original=""
if [ "$#" -gt 0 ]; then original="$(realpath "$1")"; fi
export OPENBLAS_NUM_THREADS=1
cd "$testwork"
mkdir -p work/M/src work/M/qa work/M/rest work/M/ref outputs/dragon-m13
cp "$package_dir"/tests/*.py "$package_dir"/tests/cc.c work/M/src/
ln -s "$package_dir/Dragon_M_v13.blend" outputs/dragon-m13/Dragon_M_v13.blend
ln -s "$package_dir/textures" work/M/ref/textures
if [ -n "$original" ]; then ln -s "$original" work/M/ref/Dragon_Large_v12b.blend; fi
cc -O2 -shared -fPIC work/M/src/cc.c -o work/M/src/cc.so
for frame in 1 25 49 73; do
 "$blender_bin" -b "$package_dir/Dragon_M_v13.blend" --disable-autoexec -t 3 --python-exit-code 7 -P work/M/src/poses.py -- "$frame"
done
for name in inventory outfit thickness; do
 "$blender_bin" -b --factory-startup --disable-autoexec -t 2 --python-exit-code 7 -P "work/M/src/$name.py"
done
"$blender_bin" -b "$package_dir/Dragon_M_v13.blend" --disable-autoexec -t 3 --python-exit-code 7 -P work/M/src/pressure.py
python3 work/M/src/verify.py
echo "JSON measurements: $testwork/work/M/qa"
