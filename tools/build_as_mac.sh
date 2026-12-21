#!/usr/bin/env bash
# Build MuPDF and OpenCV for an Intel or AMD Linux machine so that a plate is
# drawn and its pictures worked on as the Mac does, pixel for pixel, and put
# them in a checkout's .venv, with the Tesseract the Mac has.
#
#     tools/build_as_mac.sh [work folder]      # default ~/bsgx-build; run from the checkout, after `uv sync`
#
# The Mac's libraries multiply and add in one step, rounded once (clang fuses
# `a + b*c` on Apple silicon); the Linux ones in two, rounded twice. That
# moved a pixel a level here and there on 20 of the core set's 154 plate
# pages, and in 801 of 1,030 pictures made smaller, and cached readings are
# found by the pixels shown (LESSONS.md). So: clang, with the processor's
# fused instructions; OpenJPEG without its hand-written SSE code, which is
# never fused; OpenCV for AVX2 and FMA3 throughout. Checked 2026-12-21: no
# pixel differs on those 154 pages or on 172 others; one pixel, by a level, in
# 10 of the 1,030; distances, straight lines and turned pictures are the same.
# `cv2.resize` by exactly half and its linear and cubic modes still differ.
# Ubuntu's Tesseract (5.3.4) read 35 clippings of plates otherwise than the
# Mac's 5.5.3 in 2,216 words of 3,016; 5.5.3 there, in 9.
# Check again when either library changes. `uv sync` puts the stock libraries
# back if it reinstalls them: run this again after it.
#
# Needs curl, uv, git, a processor with FMA, and mamba for the compilers.
set -euo pipefail

MUPDF=1.28.6
MUPDF_SHA256=dc85000640a45d90ca9b77b061f6ca67cce0c4d4fbecf8819647baf573eef101
TESSERACT=5.5.3         # what `tesseract --version` says on the Mac
WORK=${1:-$HOME/bsgx-build}
CHECKOUT=$PWD
PY=$CHECKOUT/.venv/bin/python

[ "$(uname -sm)" = "Linux x86_64" ] || { echo "for Linux on Intel or AMD only"; exit 1; }
grep -qw fma /proc/cpuinfo || { echo "this processor has no fused multiply-add"; exit 1; }
LIB=$("$PY" -c "
import os, pymupdf
assert pymupdf.mupdf_version == '$MUPDF', f'PyMuPDF here is built on MuPDF {pymupdf.mupdf_version}, not $MUPDF: change MUPDF and MUPDF_SHA256, and check the pixels again'
print(os.path.join(os.path.dirname(pymupdf.__file__), 'libmupdf.so.' + '$MUPDF'.split('.', 1)[1]))")
[ -f "$LIB" ] || { echo "no $LIB"; exit 1; }

mkdir -p "$WORK/src"
MAMBA=$(command -v mamba || echo "$HOME/miniforge3/bin/mamba")
if [ ! -x "$WORK/env/bin/clang++" ]; then       # OpenCV does not compile with clang 18 and a newer libstdc++ than 13
    "$MAMBA" create -y -q -p "$WORK/env" -c conda-forge clang=18 clangxx=18 lld=18 make \
        gcc_impl_linux-64=13 libstdcxx-devel_linux-64=13 > "$WORK/mamba.log" 2>&1
fi
export PATH="$WORK/env/bin:$PATH" CC="$WORK/env/bin/clang" CXX="$WORK/env/bin/clang++"

# ---- MuPDF
cd "$WORK/src"
[ -f mupdf.tar.gz ] || curl -sfL -o mupdf.tar.gz "https://mupdf.com/downloads/archive/mupdf-$MUPDF-source.tar.gz"
echo "$MUPDF_SHA256  mupdf.tar.gz" | sha256sum -c --quiet
[ -d "mupdf-$MUPDF-source" ] || tar xzf mupdf.tar.gz
FLAGS="-DTOFU_CJK_EXT -mfma -ffp-contract=on"       # TOFU_CJK_EXT as PyMuPDF's own setup.py sets it
( cd "mupdf-$MUPDF-source"
  make -j"$(nproc)" build=release shared=yes HAVE_X11=no HAVE_GLUT=no CC="$CC" CXX="$CXX" OUT=build/shared-as-mac \
    XCFLAGS="$FLAGS" XCXXFLAGS="$FLAGS" \
    OPENJPEG_BUILD_CFLAGS="-Ithirdparty/openjpeg/src/lib/openjp2 -DMUTEX_pthread=0 -U__SSE__ -U__SSE2__ -U__SSE3__" \
    libs > "$WORK/mupdf.log" 2>&1 ) || { tail -20 "$WORK/mupdf.log"; exit 1; }
rm -f "$LIB"        # uv links it to its own cache: a new file, not a change to that one
cp "mupdf-$MUPDF-source/build/shared-as-mac/$(basename "$LIB")" "$LIB"

# ---- OpenCV, the version uv.lock has, checked by its hash there
read -r CV_URL CV_SHA256 < <("$PY" -c "
import tomllib
p = next(p for p in tomllib.load(open('$CHECKOUT/uv.lock', 'rb'))['package'] if p['name'] == 'opencv-python-headless')
print(p['sdist']['url'], p['sdist']['hash'].removeprefix('sha256:'))")
[ -f opencv.tar.gz ] && echo "$CV_SHA256  opencv.tar.gz" | sha256sum -c --status || curl -sfL -o opencv.tar.gz "$CV_URL"
echo "$CV_SHA256  opencv.tar.gz" | sha256sum -c --quiet
WHEELS=$WORK/wheels-$CV_SHA256
if ! ls "$WHEELS"/*.whl > /dev/null 2>&1; then
    uv venv -q --clear --python "$PY" "$WORK/venv"
    uv pip install -q --python "$WORK/venv/bin/python" pip "numpy==$("$PY" -c 'import numpy; print(numpy.__version__)')"
    CFLAGS="-mavx2 -mfma -ffp-contract=on" CXXFLAGS="-mavx2 -mfma -ffp-contract=on" ENABLE_HEADLESS=1 \
        CMAKE_BUILD_PARALLEL_LEVEL=$(( $(nproc) * 2 / 3 )) MAKEFLAGS=-j$(( $(nproc) * 2 / 3 )) \
        CMAKE_ARGS="-DCPU_BASELINE=AVX2,FMA3 -DCPU_DISPATCH= -DWITH_IPP=OFF -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF" \
        "$WORK/venv/bin/python" -m pip wheel --no-deps -w "$WHEELS" opencv.tar.gz > "$WORK/opencv.log" 2>&1 \
        || { tail -20 "$WORK/opencv.log"; exit 1; }
fi
uv pip install -q --python "$PY" --reinstall --no-deps "$WHEELS"/*.whl

# ---- Tesseract, found before the system's by whatever has the .venv on its PATH
if ! "$WORK/tesseract/bin/tesseract" --version 2>&1 | grep -q "^tesseract $TESSERACT"; then
    "$MAMBA" create -y -q -p "$WORK/tesseract" -c conda-forge "tesseract=$TESSERACT" > "$WORK/tesseract.log" 2>&1
fi
ln -sf "$WORK/tesseract/bin/tesseract" "$CHECKOUT/.venv/bin/tesseract"

"$CHECKOUT/.venv/bin/tesseract" --version 2>&1 | head -1
"$PY" -c "
import cv2, pymupdf
pymupdf.open().new_page().get_pixmap()
print('in place: MuPDF', pymupdf.mupdf_version, 'and OpenCV', cv2.__version__)"
