"""NiftyReg for Python: the programs reg_aladin, reg_f3d, reg_resample and reg_transform, installed with the package, and a small interface to run them.

This package carries the compiled programs of NiftyReg (a CPU build, the same on Linux and Windows) and starts them for you; it does not
re-implement them. Images are passed as files, exactly as on the command line.

    import niftyreg
    matrix = niftyreg.aladin("reference.nii.gz", "floating.nii.gz", "affine.txt", rigid=True)     # 4 x 4 matrix, a list of lists
    niftyreg.resample("reference.nii.gz", "floating.nii.gz", "result.nii.gz", transform="affine.txt", interpolation=0)

The programs are also on the command line of the Python environment where the package is installed: reg_aladin, reg_f3d, reg_resample, reg_transform.
NiftyReg is made by the NiftyReg developers (University College London and others) and is free software under the BSD 3-clause licence.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Iterable, Optional, Sequence, Union

__version__ = "@VERSION@"
__all__ = ["bin_dir", "executable", "run", "aladin", "f3d", "resample", "transform", "read_matrix"]

PathLike = Union[str, "os.PathLike[str]"]


def bin_dir() -> Path:
    """The folder of the installed programs."""
    return Path(__file__).resolve().parent / "bin"


def executable(name: str) -> Path:
    """The full path of one of the programs ('reg_aladin', 'reg_resample' or 'reg_transform')."""
    path = bin_dir() / (name + (".exe" if os.name == "nt" else ""))
    if not path.is_file():
        raise FileNotFoundError(f"The program {name} is not in {bin_dir()}; reinstall the package niftyreg.")
    return path


def run(name: str, *arguments: PathLike, check: bool = True) -> subprocess.CompletedProcess:
    """Start one of the programs with the arguments of its command line; returns the finished process with its output as text (stdout and stderr together)."""
    command = [str(executable(name))] + [str(a) for a in arguments]
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=None)
    if check and done.returncode != 0:
        raise RuntimeError(f"{name} stopped with code {done.returncode}:\n{done.stdout[-2000:]}")
    return done


def read_matrix(path: PathLike) -> list:
    """A 4 x 4 transformation matrix written by NiftyReg, as a list of four lists of numbers (the matrix is in millimetres, RAS)."""
    rows = [[float(v) for v in line.split()] for line in Path(path).read_text().splitlines() if line.strip()]
    if len(rows) != 4 or any(len(r) != 4 for r in rows):
        raise ValueError(f"{path} does not hold a 4 x 4 matrix.")
    return rows


def aladin(reference: PathLike, floating: PathLike, affine: PathLike, result: Optional[PathLike] = None, *, rigid: bool = False,
           levels: int = 3, levels_run: Optional[int] = None, iterations: int = 5, interpolation: int = 3,
           block_percent: Optional[int] = None, threads: Optional[int] = None, extra: Sequence[PathLike] = ()) -> list:
    """Block-matching registration of the floating image to the reference image (reg_aladin).

    affine: the file the 4 x 4 matrix is written to. result: the floating image resampled onto the reference (optional).
    rigid: rotation and translation only (otherwise rigid, then affine). levels / levels_run: the pyramid (-ln, -lp). iterations: per level (-maxit).
    interpolation: 0 nearest neighbour (label maps), 1 linear, 3 cubic. threads: OpenMP threads. extra: any further options of the program.
    Returns the matrix, which maps a point of the reference image to the floating image."""
    args = ["-ref", reference, "-flo", floating, "-aff", affine, "-ln", levels, "-maxit", iterations, "-interp", interpolation, "-voff"]
    if result is not None:
        args += ["-res", result]
    if rigid:
        args.append("-rigOnly")
    if levels_run is not None:
        args += ["-lp", levels_run]
    if block_percent is not None:
        args += ["-pv", block_percent]
    if threads is not None:
        args += ["-omp", threads]
    run("reg_aladin", *args, *extra)
    return read_matrix(affine)


def f3d(reference: PathLike, floating: PathLike, result: PathLike, control_points: PathLike, *, iterations: Optional[int] = None,
        spacing: Optional[float] = None, levels: Optional[int] = None, initial_affine: Optional[PathLike] = None,
        threads: Optional[int] = None, extra: Sequence[PathLike] = ()) -> None:
    """Free-form deformation of the floating image onto the reference image (reg_f3d).

    control_points: the file the deformation (a grid of control points) is written to. result: the floating image deformed onto the reference.
    iterations: per level (-maxit). spacing: the grid spacing in millimetres, or a negative number for a percentage of the image size (-sx).
    levels: the pyramid (-ln, -lp). initial_affine: a transformation file applied first (-aff). threads: OpenMP threads."""
    args = ["-ref", reference, "-flo", floating, "-res", result, "-cpp", control_points, "-voff"]
    if iterations is not None:
        args += ["-maxit", iterations]
    if spacing is not None:
        args += ["-sx", spacing]
    if levels is not None:
        args += ["-ln", levels, "-lp", levels]
    if initial_affine is not None:
        args += ["-aff", initial_affine]
    if threads is not None:
        args += ["-omp", threads]
    run("reg_f3d", *args, *extra)


def resample(reference: PathLike, floating: PathLike, result: PathLike, *, transform: Optional[PathLike] = None, interpolation: int = 3,
             padding: Optional[float] = None, threads: Optional[int] = None, extra: Sequence[PathLike] = ()) -> None:
    """Resample the floating image onto the grid of the reference image (reg_resample), through a transformation file if one is given.
    interpolation: 0 nearest neighbour, 1 linear, 3 cubic spline."""
    args = ["-ref", reference, "-flo", floating, "-res", result, "-inter", interpolation, "-voff"]
    if transform is not None:
        args += ["-trans", transform]
    if padding is not None:
        args += ["-pad", padding]
    if threads is not None:
        args += ["-omp", threads]
    run("reg_resample", *args, *extra)


def transform(*arguments: PathLike) -> subprocess.CompletedProcess:
    """Start reg_transform with the arguments of its command line, for example transform('-aff2rig', 'affine.txt', 'rigid.txt')."""
    return run("reg_transform", *arguments)


def _launch(name: str) -> None:
    """The command-line entry of a program: runs it with the arguments given to the command."""
    path = str(executable(name))
    raise SystemExit(subprocess.call([path] + sys.argv[1:]))


def main_reg_aladin() -> None:
    _launch("reg_aladin")


def main_reg_f3d() -> None:
    _launch("reg_f3d")


def main_reg_resample() -> None:
    _launch("reg_resample")


def main_reg_transform() -> None:
    _launch("reg_transform")
