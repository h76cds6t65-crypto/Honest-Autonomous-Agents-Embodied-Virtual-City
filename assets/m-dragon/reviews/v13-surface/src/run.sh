#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 2 ]; then
  echo 'Usage: bash run.sh EXTRACTED_V13_RELEASE OUTPUT_DIRECTORY' >&2
  exit 2
fi
src=$(cd "$(dirname "$0")" && pwd)
release=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
cache="$out/geo"
qa="$out/qa"
build="$out/build"
mkdir -p "$qa" "$cache" "$build" "$out/views"
export OPENBLAS_NUM_THREADS=1
blender_bin="${BLENDER_BIN:-blender}"
blender_script() {
  "$blender_bin" --background --factory-startup -t 4 --python-exit-code 1 --python "$src/$1" -- "${@:2}"
}
c++ -std=c++17 -O3 -shared -fPIC "$src/intersect.cpp" -o "$build/intersect.so"
cc -O3 -shared -fPIC "$src/draw.c" -lm -o "$build/draw.so"
blender_script extract.py "$release" "$cache" surface 1 6 25 49 73
blender_script extract.py "$release" "$cache" dress 1
for frame in 1 25 49 73; do
  blender_script extract.py "$release" "$cache" organs "$frame"
  python3 "$src/meshcheck.py" "$cache" "$qa" "$build/intersect.so" "$frame"
done
for (( first=1; first<=97; first+=12 )); do
  last=$(( first + 11 ))
  if (( last > 97 )); then last=97; fi
  blender_script motion.py "$release" "$qa/motion" "$build/intersect.so" "$first" "$last"
done
python3 "$src/skin_topology.py" "$cache" "$qa" "$build/intersect.so"
blender_script wing_surface.py "$release" "$cache" "$qa"
blender_script verify.py "$release" "$cache" "$qa" "$build/intersect.so"
blender_script wing_study.py "$release" "$qa" "$build/intersect.so"
python3 "$src/summary.py" "$release" "$qa"
python3 "$src/plates.py" "$cache" "$qa" "$out/views" "$build/draw.so" six appearance layers atlas
python3 "$src/wing_map.py" "$cache" "$qa" "$out/views" "$build/draw.so"
python3 "$src/details.py" "$cache" "$qa" "$out/views" "$build/draw.so"
