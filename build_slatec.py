#!/usr/bin/env python3
# build_slatec.py
#
# Options (FIXED as you specified):
#   -h, --help         show this help message and exit
#   --fc {gfortran,ifx}  Fortran compiler to use (default: gfortran)
#   --install PREFIX   Install built libraries to system
#   --clean            Remove build/ directory
#
# Default behavior:
#   - If src/raw has sources, download is skipped automatically (even without --no-download).
#   - Compile .f only when .o is missing or older than the .f (timestamp-based).
#   - Apply symbol prefix rewriting to SLATEC legacy objects (safe against double-prefix).
#   - Build both libslatec.a and libslatec.so

import shutil
import subprocess
import argparse
from pathlib import Path

# -----------------------------
# Compiler flags (STRICT for legacy SLATEC)
# -----------------------------
FC = "gfortran"
FFLAGS_BASE = ["-O2", "-fPIC"]
FFLAGS_LEGACY = ["-std=legacy", "-fallow-argument-mismatch"]
FFLAGS_MODULE = ["-J"]
FFLAGS_DYNAMIC_EXTRA = []  # keep empty unless you know you need something extra

FC_IFX = "ifx"
FFLAGS_BASE_IFX = ["-O2", "-fPIC"]
FFLAGS_LEGACY_IFX = ["-stand", "none", "-diag-disable=10448"]
FFLAGS_MODULE_IFX = ["-module"]
FFLAGS_DYNAMIC_EXTRA_IFX = []


# -----------------------------
# Symbol prefixing
# -----------------------------
SYMBOL_PREFIX = "slatec_"

# -----------------------------
# Netlib sources
# -----------------------------
NETLIB_BASE = "https://www.netlib.org/slatec"
SLATEC_SRC_TGZ = f"{NETLIB_BASE}/slatec_src.tgz"

DIRS_TO_FETCH = {
    "lin":     f"{NETLIB_BASE}/lin/",
    "fishfft": f"{NETLIB_BASE}/fishfft/",
    "fnlib":   f"{NETLIB_BASE}/fnlib/",
    "pchip":   f"{NETLIB_BASE}/pchip/",
}

# BLAS machine constants (must override)
BLAS_BASE = "https://www.netlib.org/blas"
BLAS_MACH = {
    "i1mach.f": f"{BLAS_BASE}/i1mach.f",
    "r1mach.f": f"{BLAS_BASE}/r1mach.f",
    "d1mach.f": f"{BLAS_BASE}/d1mach.f",
}

# -----------------------------
# Paths
# -----------------------------
ROOT = Path.cwd()
SRC = ROOT / "src"
RAW = SRC / "raw"
BUILD_DIR = ROOT / "build"
OBJ_DIR = BUILD_DIR / "obj"
LIB_DIR = BUILD_DIR / "lib"
INC_DIR = BUILD_DIR / "include"

LIB_STATIC = LIB_DIR / "libslatec.a"
LIB_DYNAMIC = LIB_DIR / "libslatec.so"

# Modern wrapper source (must be alongside this script)
MOD_SLATEC_SRC = SRC / "mod_slatec.f90"
MOD_SLATEC_OBJ = BUILD_DIR / "mod_slatec.o"
MOD_SLATEC_MODFILE = INC_DIR / "mod_slatec.mod"

# EXCLUDE from library
EXCLUDE_FILES = {
    "bvsup.f", "exbvp.f", "bvpor.f", "rkfab.f", "bvder.f",
    "dbvsup.f", "dexbvp.f", "dbvpor.f", "drkfab.f", "dbvder.f",
}

# -----------------------------
# CLI
# -----------------------------
def parse_args():
    p = argparse.ArgumentParser(
        description="Build SLATEC library with symbol prefixing and wrapper with modern fortran."
    )
    p.add_argument("--fc", choices=["gfortran", "ifx"], default="gfortran",
                   help="Fortran compiler to use (gfortran/ifx)")
    p.add_argument(
        "--install",
        metavar="PREFIX",
        type=Path,
        help="Install built libraries to system (copies to PREFIX/lib and PREFIX/include)", 
    )
    p.add_argument(
        "--clean",
        action="store_true",
        help="Remove build/ directory",
    )
    return p.parse_args()

# -----------------------------
# Helpers
# -----------------------------
def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)

def require_tools():
    for tool in ("wget", "tar", FC, "ar", "nm", "objcopy"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"Required tool not found in PATH: {tool}")

def run(cmd, cwd=None, silently=False):
    if(not silently):
      print("+", " ".join(str(c) for c in cmd))
    subprocess.check_call([str(c) for c in cmd], cwd=str(cwd) if cwd else None)

def safe_unlink(p: Path):
    if p.is_symlink() or p.exists():
        p.unlink()

def has_any_fortran_sources(raw_dir: Path) -> bool:
    return raw_dir.is_dir() and any(raw_dir.glob("*.f"))

def has_any_objects(obj_dir: Path) -> bool:
    return obj_dir.is_dir() and any(obj_dir.glob("*.o"))

def is_newer(obj: Path, src: Path) -> bool:
    return obj.exists() and obj.stat().st_mtime >= src.stat().st_mtime

# -----------------------------
# Download / fetch
# -----------------------------
def fetch_directory_f77(url_dir: str, dst_dir: Path):
    """Fetch *.f from a netlib directory page into dst_dir (flattened)."""
    ensure_dir(dst_dir)
    run([
        "wget",
        "-r", "-np", "-l", "1",
        "-A", "*.f",
        "-nd",
        "--no-host-directories",
        "--tries=3",
        "--timeout=20",
        "-P", str(dst_dir),
        url_dir
    ])

def fetch_file(url: str, out_path: Path, overwrite: bool):
    ensure_dir(out_path.parent)
    if out_path.exists() and not overwrite:
        return
    run(["wget", "-O", str(out_path), url])

def extract_slatec_src_tgz(raw_dir: Path):
    """
    Download slatec_src.tgz into ./src and act its 'src/*.f' into ./src/raw (flattened).
    Extraction happens under ./src/_extract_slatec_src/
    """
    ensure_dir(raw_dir)

    tgz = SRC / "slatec_src.tgz"
    fetch_file(SLATEC_SRC_TGZ, tgz, overwrite=False)

    extract_dir = SRC / "_extract_slatec_src_dir"
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    ensure_dir(extract_dir)

    run(["tar", "xzf", str(tgz), "-C", str(extract_dir)])

    inner = extract_dir / "src"
    if not inner.is_dir():
        raise RuntimeError(f"Unexpected archive layout: missing {inner}")

    # Copy core src/*.f -> ./src/raw/*.f (do not overwrite)
    for f in sorted(inner.glob("*.f")):
        dst = raw_dir / f.name
        if not dst.exists():
            shutil.copy2(f, dst)

    shutil.rmtree(extract_dir)

def override_mach_with_blas(raw_dir: Path):
    """Force overwrite of i1mach/r1mach/d1mach with BLAS versions into RAW/."""
    ensure_dir(raw_dir)
    for name, url in BLAS_MACH.items():
        fetch_file(url, raw_dir / name, overwrite=True)

def ensure_sources_downloaded():
    """
    Policy: If src/raw already has any *.f, skip downloading automatically.
    """
    ensure_dir(RAW)
    if has_any_fortran_sources(RAW):
        print(f"Download skipped: {RAW} already contains *.f")
        return

    print(f"Downloading Netlib SLATEC sources into {RAW} ...")
    extract_slatec_src_tgz(RAW)
    for _, url in DIRS_TO_FETCH.items():
        fetch_directory_f77(url, RAW)
    override_mach_with_blas(RAW)

# -----------------------------
# Source enumeration
# -----------------------------
def list_fortran_sources(raw_dir: Path, exclude_names=None):
    """Enumerate ./src/raw/*.f only."""
    srcs = sorted([p for p in raw_dir.glob("*.f") if p.is_file()])
    if not exclude_names:
        return srcs
    excl = {n.lower() for n in exclude_names}
    return [p for p in srcs if p.name.lower() not in excl]

# -----------------------------
# Compile (incremental)
# -----------------------------
def compile_objects_no_prefix(src_dir: Path, out_dir: Path, fflags: list[str], exclude_names=None) -> list[Path]:
    """
    Compile ./src/raw/*.f into out_dir WITHOUT symbol renaming.
    Incremental: skip compile if obj newer than src.
    """
    ensure_dir(out_dir)
    objs = []
    print("Compiling Fortran sources with no prefix (legacy SLATEC) ...")
    for f in list_fortran_sources(src_dir,exclude_names=exclude_names):
        obj = out_dir / (f.stem + ".o")
        run([FC, *fflags, "-c", str(f), "-o", str(obj)])
        objs.append(obj)
    print(" done")
    return objs

# -----------------------------
# nm helpers
# -----------------------------
def nm_defined_globals(obj: Path) -> set[str]:
    out = subprocess.check_output(["nm", "-g", "--defined-only", str(obj)], text=True)
    syms = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3:
            sym = parts[2]
            if sym and not sym.startswith("."):
                syms.add(sym)
    return syms

def nm_undefined_globals(obj: Path) -> set[str]:
    out = subprocess.check_output(["nm", "-g", "--undefined-only", str(obj)], text=True)
    syms = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            sym = parts[-1]
            if sym and not sym.startswith("."):
                syms.add(sym)
    return syms

def build_provided_symbol_set(objs: list[Path]) -> set[str]:
    print("Building symbol set to be prefixed ...")
    provided = set()
    for o in objs:
        provided |= nm_defined_globals(o)
    print(f" Total provided symbols: {len(provided)}")
    return provided

def apply_prefix_maps(objs: list[Path], provided: set[str]):
    """
    For each object:
      - rename every defined global s -> slatec_s
      - rename every undefined u -> slatec_u only if u in provided
    Safe against double-prefix: if s/u already startswith slatec_, skip it.
    """
    print("Appling prefix ...")
    for o in objs:
        defined = nm_defined_globals(o)
        undef = nm_undefined_globals(o)

        mapfile = o.with_suffix(".redefine_syms")
        with mapfile.open("w", encoding="utf-8") as f:
            for s in sorted(defined):
                if s.startswith(SYMBOL_PREFIX):
                    print(f"\r Already prefixed :" + str(s), end="", flush=True)
                    # print(str(s) + " is already prefixed.")
                    continue
                f.write(f"{s} {SYMBOL_PREFIX}{s}\n")

            for u in sorted(undef):
                if u.startswith(SYMBOL_PREFIX):
                    print(f"\r Already prefixed :" + str(s), end="", flush=True)
                    # print(str(s) + "is already prefixed.")
                    continue
                if u in provided:
                    f.write(f"{u} {SYMBOL_PREFIX}{u}\n")

        if mapfile.stat().st_size > 0:
            run(["objcopy", f"--redefine-syms={mapfile}", str(o)])

        mapfile.unlink(missing_ok=True)
    print("\r\033[K done")


# -----------------------------
# Build steps
# -----------------------------
def compile_slatec():
    if has_any_objects(OBJ_DIR):
        print("Compile skipped: " + str(OBJ_DIR) + " already contain *.o")
        return
    ensure_dir(OBJ_DIR)

    fflags = [*FFLAGS_BASE, *FFLAGS_LEGACY]
    objs = compile_objects_no_prefix(RAW, OBJ_DIR, fflags, exclude_names=EXCLUDE_FILES)
    provided = build_provided_symbol_set(objs)
    apply_prefix_maps(objs, provided)

# -----------------------------
# mod_slatec compile
# -----------------------------
def compile_mod_slatec(out_obj: Path, fflags: list[str]):
    if not MOD_SLATEC_SRC.exists():
        raise RuntimeError(f"Missing {MOD_SLATEC_SRC}. Place mod_slatec.f90 in {SRC}.")

    ensure_dir(out_obj.parent)

    if out_obj.exists() and is_newer(out_obj, MOD_SLATEC_SRC) and MOD_SLATEC_MODFILE.exists():
        print(f"{out_obj} and {MOD_SLATEC_MODFILE} are newer than {MOD_SLATEC_SRC}, skipping compilation.")
        return

    if MOD_SLATEC_MODFILE.exists():
        MOD_SLATEC_MODFILE.unlink()

    run([FC, *fflags, "-c", str(MOD_SLATEC_SRC), "-o", str(out_obj), *FFLAGS_MODULE, str(INC_DIR)])

# -----------------------------
# link mod_slatec with existing objects
# -----------------------------
def mod_slatec_link():
    """
    compile mod_slatec.f90 and link with existing SLATEC objects.
    Assumes OBJ_DIR already contain prefixed legacy objects.
    """
    objs = sorted([p for p in OBJ_DIR.glob("*.o") if p.is_file()])
    if not objs:
        raise RuntimeError(f"No objects in {OBJ_DIR}. Run normal build first.")

    ensure_dir(INC_DIR)
    ensure_dir(LIB_DIR)
    compile_mod_slatec(MOD_SLATEC_OBJ, FFLAGS_BASE)

    # if mod_slatec.o is newer than the existing libs, or if libs do not exist, relink.
    if (LIB_STATIC.exists() and LIB_STATIC.stat().st_mtime >= MOD_SLATEC_OBJ.stat().st_mtime) and \
       (LIB_DYNAMIC.exists() and LIB_DYNAMIC.stat().st_mtime >= MOD_SLATEC_OBJ.stat().st_mtime):
        print(f"Link skipped: {LIB_STATIC} and {LIB_DYNAMIC} are newer than {MOD_SLATEC_OBJ}")
        return
    # link  archive: include all .o
    print("Linking static/shared libraries ...")
    run(["ar", "rcs", str(LIB_STATIC), *map(str, objs), str(MOD_SLATEC_OBJ)], silently=True)
    run([FC, "-fPIC", "-shared", "-o", str(LIB_DYNAMIC), *map(str, objs), str(MOD_SLATEC_OBJ)], silently=True)


def install_to_system(prefix: Path):
    # check if LIB_STATIC and LIB_DYNAMIC, and MOD_SLATEC_MODFILE exist
    if not LIB_STATIC.exists() or not LIB_DYNAMIC.exists() or not MOD_SLATEC_MODFILE.exists():
        raise RuntimeError("Build artifacts not found. Run build_slatec.py before installing.")
    
    lib_dst = prefix / "lib"
    inc_dst = prefix / "include"
    ensure_dir(lib_dst)
    ensure_dir(inc_dst)

    shutil.copy2(LIB_STATIC, lib_dst / LIB_STATIC.name)
    shutil.copy2(LIB_DYNAMIC, lib_dst / LIB_DYNAMIC.name)
    shutil.copy2(MOD_SLATEC_MODFILE, inc_dst / MOD_SLATEC_MODFILE.name)

# -----------------------------
# Clean
# -----------------------------
def do_clean():
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
        print("removed build/")

# -----------------------------
# main
# -----------------------------
def main():
    args = parse_args()

    # select compiler/flags at runtime
    global FC, FFLAGS_BASE, FFLAGS_LEGACY, FFLAGS_MODULE, FFLAGS_DYNAMIC_EXTRA
    if args.fc == "ifx":
        FC = FC_IFX
        FFLAGS_BASE = FFLAGS_BASE_IFX
        FFLAGS_LEGACY = FFLAGS_LEGACY_IFX
        FFLAGS_MODULE = FFLAGS_MODULE_IFX
        FFLAGS_DYNAMIC_EXTRA = FFLAGS_DYNAMIC_EXTRA_IFX

    require_tools()

    if args.clean:
        do_clean()
        return 0
    
    if args.install:
        install_to_system(args.install)
        print(f"Installed to {args.install}")
        return 0

    ensure_sources_downloaded()
    compile_slatec()
    mod_slatec_link()

    print("DONE")
    print(f"  sources(raw)     : {RAW}")
    print(f"  symbol prefix    : {SYMBOL_PREFIX} (defined + internal-undefined rewired)")
    print(f"  mod_slatec       : {MOD_SLATEC_MODFILE}")
    print(f"  static           : {LIB_STATIC}")
    print(f"  dynamic          : {LIB_DYNAMIC}")
    print()
    print("To install to system, run with --install PREFIX (copies to PREFIX/lib and PREFIX/include)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
