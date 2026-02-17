# Template for the modern Fortran wrapper for SLATEC

This repository provides a template for building a modern Fortran
wrapper around selected routines from the SLATEC numerical library.

The goal of this template is to offer a simple starting point for:

- wrapping legacy Fortran routines in modern module-based interfaces
- providing safer and clearer APIs
- building static/shared libraries

This project is intentionally lightweight and not fully structured as a
production-ready library.

---

## Scope

This repository is a template and reference implementation. It demonstrates:

- wrapping legacy SLATEC routines with modern Fortran modules
- symbol prefixing to avoid naming collisions
- automatic retrieval of original sources from Netlib

**It does provide complete SLATEC coverage.**

---

## Requirements

- Fortran compiler
  - GNU Fortran (`gfortran`) recommended
  - Intel `ifx` supported
- Python 3
- GNU Make (only required for test programs)

---

## Build

The library is built using the Python build script:

```bash
./build_slatec.py
```

### Compiler selection

Default (gfortran):

```bash
./build_slatec.py
```

Intel compiler:

```bash
./build_slatec.py --fc ifx
```

### Notes

- The script automatically downloads required SLATEC sources from **Netlib**.
- Build artifacts are placed under the `build/` directory.
- No manual source preparation is required.

---

## Tests

Test programs are built separately.

```bash
cd tests
make
```

or with Intel compiler:

```bash
cd tests
make FC=ifx
```

---

## Installation

An explicit install prefix can be specified via the build script:

```bash
./build_slatec.py --install /path/to/install
```

Installed files typically include:

- `lib/libslatec.so`
- `lib/libslatec.a`
- module files (`mod_slatec.mod`) in `include/`

---

## Repository layout

```
src/        original or prepared SLATEC sources
tests/      example and validation programs
build_slatec.py  build script
```

---

## Notes on SLATEC

This template includes routines originating from the SLATEC library
distributed via Netlib. https://www.netlib.org/

Please retain original headers and acknowledgements from SLATEC sources when redistributing modified code.

This repository contains or generates source code originating from the SLATEC library distributed via Netlib.
The original SLATEC routines remain under their original Netlib distribution terms and authorship.

---

## License

This wrapper/template code is intended to be released under a permissive
license (e.g., BSD 3-Clause or MIT).

Please add a `LICENSE` file before publishing the repository.

---

## Status

Early-stage template — structure and interfaces may change.
