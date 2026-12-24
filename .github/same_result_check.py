"""One rigid registration on a synthetic image pair, to see that every system gives the same result.

    python same_result_check.py <folder with reg_aladin> <output file>

Writes two small NIfTI images (only +, -, *, / and the correctly rounded float32 conversion are used to make them, so every system makes the same
images), registers them with reg_aladin (rigid, 3 levels, 1 thread) and writes the 4 x 4 matrix (with all digits) and a hash of the resampled image.
"""
import hashlib
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

N = 64
BLOBS = [(32.0, 30.0, 34.0, 10.0, 6.0, 8.0, 1.0), (20.0, 40.0, 28.0, 5.0, 9.0, 6.0, 0.8), (44.0, 24.0, 38.0, 7.0, 5.0, 9.0, 0.9),
         (30.0, 20.0, 20.0, 6.0, 6.0, 4.0, 0.7), (38.0, 44.0, 42.0, 4.0, 8.0, 5.0, 0.6)]
R = [[0.9988, -0.0499, 0.0010], [0.0499, 0.9987, -0.0120], [0.0010, 0.0120, 0.9999]]    # about 2.9 degrees; constants, no sin or cos
T = [1.5, -2.0, 1.0]
C = [32.0, 32.0, 32.0]


def value(x, y, z):
    total = 0.0
    for cx, cy, cz, sx, sy, sz, a in BLOBS:
        q = (x - cx) * (x - cx) / (sx * sx) + (y - cy) * (y - cy) / (sy * sy) + (z - cz) * (z - cz) / (sz * sz)
        total += a / ((1.0 + q) * (1.0 + q))
    return total


def header() -> bytes:
    h = struct.pack("<i10s18sihcc8h3fhhhh8ffffhccffffii80s24shh3f3f4f4f4f16s4s",
                    348, b"", b"", 0, 0, b"r", b"\0",                                      # sizeof_hdr, data_type, db_name, extents, session_error, regular, dim_info
                    3, N, N, N, 1, 1, 1, 1,                                                # dim
                    0.0, 0.0, 0.0, 0, 16, 32, 0,                                           # intent_p1..3, intent_code, datatype (float32), bitpix, slice_start
                    1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0,                                # pixdim: 1 mm
                    352.0, 1.0, 0.0, 0, b"\0", b"\x02",                                    # vox_offset, scl_slope, scl_inter, slice_end, slice_code, xyzt_units (mm)
                    0.0, 0.0, 0.0, 0.0, 0, 0, b"synthetic", b"",                           # cal_max, cal_min, slice_duration, toffset, glmax, glmin, descrip, aux_file
                    0, 1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,                                    # qform_code, sform_code, quatern_b..d, qoffset_x..z
                    1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0,            # srow_x, srow_y, srow_z
                    b"", b"n+1\0")                                                         # intent_name, magic
    assert len(h) == 348, len(h)
    return h + b"\0\0\0\0"


def write(path: Path, moved: bool) -> None:
    values = []
    for k in range(N):
        for j in range(N):
            for i in range(N):
                x, y, z = float(i), float(j), float(k)
                if moved:
                    dx, dy, dz = x - C[0], y - C[1], z - C[2]
                    x, y, z = (R[0][0] * dx + R[0][1] * dy + R[0][2] * dz + C[0] + T[0], R[1][0] * dx + R[1][1] * dy + R[1][2] * dz + C[1] + T[1],
                               R[2][0] * dx + R[2][1] * dy + R[2][2] * dz + C[2] + T[2])
                values.append(value(x, y, z))
    path.write_bytes(header() + struct.pack(f"<{len(values)}f", *values))


def main() -> None:
    programs, out = Path(sys.argv[1]), Path(sys.argv[2])
    exe = programs / "reg_aladin"
    if not exe.exists():
        exe = programs / "reg_aladin.exe"
    work = Path(tempfile.mkdtemp(prefix="same_result_"))
    write(work / "ref.nii", False)
    write(work / "flo.nii", True)
    run = subprocess.run([str(exe), "-ref", str(work / "ref.nii"), "-flo", str(work / "flo.nii"), "-aff", str(work / "aff.txt"), "-res", str(work / "res.nii"),
                          "-rigOnly", "-ln", "3", "-maxit", "5", "-interp", "3", "-omp", "1", "-voff"], capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(f"reg_aladin stopped with code {run.returncode}: {run.stdout[-500:]} {run.stderr[-500:]}")
    rows = [[float(v) for v in line.split()] for line in (work / "aff.txt").read_text().splitlines() if line.strip()]
    text = "\n".join(" ".join(repr(v) for v in row) for row in rows)
    digest = hashlib.sha256((work / "res.nii").read_bytes()).hexdigest()
    inputs = "inputs " + hashlib.sha256((work / "ref.nii").read_bytes()).hexdigest()[:16] + " " + hashlib.sha256((work / "flo.nii").read_bytes()).hexdigest()[:16]
    with open(out, "w", newline="\n") as f:
        f.write(inputs + "\n" + text + "\nimage " + digest + "\n")
    print(inputs + "\n" + text + "\nimage " + digest)


main()
