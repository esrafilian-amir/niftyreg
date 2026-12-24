"""Build the wheel of the Python package niftyreg from a folder of compiled programs (no other tool is needed: a wheel is a zip file).

    python make_wheel.py --programs <folder with reg_aladin, reg_f3d, reg_resample, reg_transform (and any library next to them)>
                         --platform manylinux_2_35_x86_64 | win_amd64  --version 2.1.4  --out dist
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import stat
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "niftyreg"
PROGRAMS = ("reg_aladin", "reg_f3d", "reg_resample", "reg_transform")
SUMMARY = "NiftyReg programs (reg_aladin, reg_f3d, reg_resample, reg_transform), CPU build, with a small Python interface"


def digest(data: bytes) -> str:
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def build(programs: Path, platform: str, version: str, out: Path) -> Path:
    windows = platform.startswith("win")
    files: list[tuple[str, bytes, int]] = []                       # (path in the wheel, content, unix mode)
    source = (HERE / NAME / "__init__.py").read_text(encoding="utf-8").replace("@VERSION@", version)
    files.append((f"{NAME}/__init__.py", source.encode("utf-8"), 0o644))
    for p in sorted(programs.iterdir()):
        if not p.is_file() or p.name in ("README.txt", "LICENSE.txt") or p.suffix in (".sha256", ".txt") or "cuda" in p.name.lower():
            continue          # the wheel is the CPU build: the GPU plug-in is left out
        files.append((f"{NAME}/bin/{p.name}", p.read_bytes(), 0o755))
    names = {Path(n).name for n, _, _ in files}
    missing = [p for p in PROGRAMS if p + (".exe" if windows else "") not in names]
    if missing:
        raise SystemExit(f"The folder {programs} lacks: {', '.join(missing)}")
    dist = f"{NAME}-{version}.dist-info"
    licence = (ROOT / "LICENSE.txt").read_bytes()
    notices = (HERE / "THIRD_PARTY_NOTICES.txt").read_bytes()
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    metadata = "\n".join([
        "Metadata-Version: 2.1", f"Name: {NAME}", f"Version: {version}", f"Summary: {SUMMARY}",
        "Home-page: https://github.com/esrafilian-amir/niftyreg", "License: BSD-3-Clause", "Requires-Python: >=3.8",
        "Classifier: License :: OSI Approved :: BSD License", "Classifier: Intended Audience :: Science/Research",
        "Classifier: Topic :: Scientific/Engineering :: Medical Science Apps.", "License-File: LICENSE.txt",
        "License-File: THIRD_PARTY_NOTICES.txt", "Description-Content-Type: text/markdown", "", readme]) + "\n"
    wheel = "\n".join(["Wheel-Version: 1.0", "Generator: niftyreg make_wheel.py", "Root-Is-Purelib: false", f"Tag: py3-none-{platform}"]) + "\n"
    entries = "[console_scripts]\n" + "".join(f"{p} = {NAME}:main_{p}\n" for p in PROGRAMS)
    files += [(f"{dist}/METADATA", metadata.encode("utf-8"), 0o644), (f"{dist}/WHEEL", wheel.encode("utf-8"), 0o644),
              (f"{dist}/entry_points.txt", entries.encode("utf-8"), 0o644), (f"{dist}/LICENSE.txt", licence, 0o644),
              (f"{dist}/THIRD_PARTY_NOTICES.txt", notices, 0o644)]
    record = io.StringIO()
    for path, data, _ in files:
        record.write(f"{path},{digest(data)},{len(data)}\n")
    record.write(f"{dist}/RECORD,,\n")
    files.append((f"{dist}/RECORD", record.getvalue().encode("utf-8"), 0o644))
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{NAME}-{version}-py3-none-{platform}.whl"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for path, data, mode in files:
            info = zipfile.ZipInfo(path, date_time=(2020, 1, 1, 0, 0, 0))   # a fixed date: the same files give the same wheel
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return target


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--programs", required=True, type=Path)
    ap.add_argument("--platform", required=True, help="manylinux_2_35_x86_64 or win_amd64")
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", default=Path("dist"), type=Path)
    a = ap.parse_args()
    print(build(a.programs, a.platform, a.version, a.out))
