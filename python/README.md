# NiftyReg for Python

The NiftyReg programs `reg_aladin`, `reg_f3d`, `reg_resample` and `reg_transform` (CPU build, Linux, Windows and macOS), installed with `pip`, and a small
Python interface to run them.

```python
import niftyreg
matrix = niftyreg.aladin("reference.nii.gz", "floating.nii.gz", "affine.txt", rigid=True)   # a 4 x 4 matrix
niftyreg.resample("reference.nii.gz", "floating.nii.gz", "result.nii.gz", transform="affine.txt", interpolation=0)
```

The three programs are also available on the command line of the Python environment. The package runs the compiled programs; images are passed as
files. The Linux wheel needs glibc 2.35 or newer and `libgomp1`; the Windows wheel needs the Visual C++ Redistributable 2015-2022 (x64);
the macOS wheels (Apple chip and Intel) carry the libraries they need and run on the macOS version in their file name or newer.

NiftyReg is made by the NiftyReg developers (University College London and others) and is free software under the BSD 3-clause licence
(`LICENSE.txt`). Original project: https://github.com/KCL-BMEIS/niftyreg. This build comes from the fork esrafilian-amir/niftyreg. Its changes to the original are a version fallback for builds without a git tag,
and that the sums of the SSE lanes are added in the same order on every compiler, so that Windows and Linux give the same result.
