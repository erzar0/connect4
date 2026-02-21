"""
setup_connect4.py
~~~~~~~~~~~~~~~~~
Build the `connect4_python` Cython extension.

Sources live under  src/extensions/
Third-party headers are fetched from  src/third-party/

Usage (from the src/ directory):
    python3 setup_connect4.py build_ext --inplace

Environment variables:
    WIDTH   – board width  (default 7)
    HEIGHT  – board height (default 6)
"""

import os
from pathlib import Path

from Cython.Build import cythonize
from setuptools import Extension, setup

# ── directories ────────────────────────────────────────────────────────────
SRC_DIR        = Path(__file__).parent.resolve()          # …/src
EXT_DIR        = SRC_DIR / "extensions"                   # …/src/extensions
THIRD_PARTY    = SRC_DIR / "third-party" / "Connect4-Strong-Solver" / "src" / "connect4" / "probe"

# ── board dimensions (override via env) ────────────────────────────────────
WIDTH  = os.environ.get("WIDTH",  "7")
HEIGHT = os.environ.get("HEIGHT", "6")

# ── extension ──────────────────────────────────────────────────────────────
extensions = [
    Extension(
        # Module name – .so lands in the directory where setup.py is run (src/)
        name="connect4_python",
        sources=[
            str(EXT_DIR / "connect4_python.pyx"),
            str(EXT_DIR / "connect4_bridge.c"),
        ],
        define_macros=[("WIDTH", WIDTH), ("HEIGHT", HEIGHT)],
        include_dirs=[
            str(EXT_DIR),       # connect4_bridge.h for the .pyx file
            str(SRC_DIR),       # lets bridge.c resolve  "third-party/…"  via -I
            str(THIRD_PARTY),   # lets inner .c files do  #include "read.c"  etc.
        ],
        extra_compile_args=["-O3", "-march=native"],
    )
]

setup(
    name="connect4_python",
    ext_modules=cythonize(
        extensions,
        compiler_directives={"language_level": "3"},
    ),
)
