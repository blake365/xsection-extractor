#!/usr/bin/env bash
# Build MuPDF for an Intel or AMD Linux machine so that it draws a plate as
# the Mac does, pixel for pixel, and put it in a checkout's .venv.
#
#     tools/build_mupdf_linux.sh [work folder]      # default ~/bsgx-mupdf; run from the checkout, after `uv sync`
#
# PyMuPDF's Mac library multiplies and adds in one step, rounded once (clang
# fuses `a + b*c` on Apple silicon); its Linux library in two, rounded twice.
# That moved a pixel a level here and there on 20 of the core set's 154 plate
# pages, and cached readings are found by the pixels shown (LESSONS.md). So:
# clang, with the processor's fused instructions, and OpenJPEG without its
# hand-written SSE code, which is never fused. Checked 2026-12-21: no pixel
# differs on those 154 pages or on 172 others. Check again when PyMuPDF
# changes. `uv sync` puts the stock library back if it reinstalls PyMuPDF:
# run this again after it.
#
# Needs curl, a processor with FMA, and clang 18 and make: on the PATH, or by
# mamba into the work folder.
set -euo pipefail

VERSION=1.28.6
SHA256=dc85000640a45d90ca9b77b061f6ca67cce0c4d4fbecf8819647baf573eef101
WORK=${1:-$HOME/bsgx-mupdf}
CHECKOUT=$PWD
FLAGS="-DTOFU_CJK_EXT -mfma -ffp-contract=on"       # TOFU_CJK_EXT as PyMuPDF's own setup.py sets it

[ "$(uname -sm)" = "Linux x86_64" ] || { echo "for Linux on Intel or AMD only"; exit 1; }
grep -qw fma /proc/cpuinfo || { echo "this processor has no fused multiply-add"; exit 1; }
LIB=$("$CHECKOUT/.venv/bin/python" -c "
import os, pymupdf
assert pymupdf.mupdf_version == '$VERSION', f'PyMuPDF here is built on MuPDF {pymupdf.mupdf_version}, not $VERSION: change VERSION and SHA256, and check the pixels again'
print(os.path.join(os.path.dirname(pymupdf.__file__), 'libmupdf.so.' + '$VERSION'.split('.', 1)[1]))")
[ -f "$LIB" ] || { echo "no $LIB"; exit 1; }

mkdir -p "$WORK/src"
export PATH="$WORK/env/bin:$PATH"
if ! clang --version 2>/dev/null | grep -q "version 18\."; then
    MAMBA=$(command -v mamba || echo "$HOME/miniforge3/bin/mamba")
    "$MAMBA" create -y -q -p "$WORK/env" -c conda-forge clang=18 clangxx=18 lld=18 make > "$WORK/mamba.log" 2>&1
fi

cd "$WORK/src"
[ -f mupdf.tar.gz ] || curl -sfL -o mupdf.tar.gz "https://mupdf.com/downloads/archive/mupdf-$VERSION-source.tar.gz"
echo "$SHA256  mupdf.tar.gz" | sha256sum -c --quiet
[ -d "mupdf-$VERSION-source" ] || tar xzf mupdf.tar.gz
cd "mupdf-$VERSION-source"
make -j"$(nproc)" build=release shared=yes HAVE_X11=no HAVE_GLUT=no CC=clang CXX=clang++ OUT=build/shared-as-mac \
    XCFLAGS="$FLAGS" XCXXFLAGS="$FLAGS" \
    OPENJPEG_BUILD_CFLAGS="-Ithirdparty/openjpeg/src/lib/openjp2 -DMUTEX_pthread=0 -U__SSE__ -U__SSE2__ -U__SSE3__" \
    libs > "$WORK/build.log" 2>&1 || { tail -20 "$WORK/build.log"; exit 1; }

rm -f "$LIB"        # uv links it to its own cache: a new file, not a change to that one
cp "build/shared-as-mac/$(basename "$LIB")" "$LIB"
"$CHECKOUT/.venv/bin/python" -c "import pymupdf; pymupdf.open().new_page().get_pixmap(); print('in place:', pymupdf.mupdf_version)"
sha1sum "$LIB"
