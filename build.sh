#!/bin/bash
# build.sh <out dir>: libretro's Dolphin for iOS (arm64, no JIT) with ArmPlay's changes (patches/apply.py), as one dylib
set -euo pipefail
OUT="$1"; HERE="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$OUT"; W="$(mktemp -d)"; cd "$W"
git clone --depth 1 --recursive --shallow-submodules https://github.com/libretro/dolphin dolphin
echo "upstream: $(git -C dolphin rev-parse HEAD)" | tee "$OUT/UPSTREAM.txt"
python3 "$HERE/patches/apply.py" "$W/dolphin"
cmake -S dolphin -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DIOS=ON \
  -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0 -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=iphoneos -DCMAKE_SYSTEM_PROCESSOR=arm64 \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DLIBRETRO=ON
cmake --build build -j4
D=$(find build -name 'dolphin_libretro*.dylib' | head -1)
[ -n "$D" ] || { echo "no dolphin dylib was built"; exit 1; }
cp "$D" "$OUT/dolphin_libretro_ios.dylib"
