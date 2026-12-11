"""Compute the *oracle* spatially uniform approximation error from original IR data.

This is NOT a physics-model validation, fitted electro-thermal simulation,
or actual predictive error. At each frame the oracle is assigned the
measured spatial mean, which is the least-squares optimal uniform estimate.
The resulting RMSE is a spatial-representation lower bound on any uniform
surface-temperature prediction for that frame, subject to the supplied
pixel region (currently unmasked original MAT tensor).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
from scipy.io import loadmat

CHARGE_RATES = (2, 4, 6, 8, 10)


def single_numeric(path: Path, ndim: int) -> np.ndarray:
    mat = loadmat(path)
    matches = [(k, v) for k, v in mat.items() if not k.startswith("__")
               and isinstance(v, np.ndarray) and v.ndim == ndim
               and np.issubdtype(v.dtype, np.number)]
    if ndim == 2:
        matches = [(k, v) for k, v in matches if v.shape[1] == 4]
    if len(matches) != 1:
        raise ValueError(f"{path}: ambiguous {ndim}D variables: {[x[0] for x in matches]}")
    return matches[0][1].astype(float)


def quantify_case(path: Path) -> dict:
    electrical = single_numeric(path / "Expivium.mat", 2)
    raw = single_numeric(path / "ExpIR.mat", 3)
    n = len(electrical)
    axes = [i for i, size in enumerate(raw.shape) if size == n]
    if len(axes) != 1:
        raise ValueError(f"{path}: IR time axis not unambiguously aligned with electrical N={n}")
    ir = np.moveaxis(raw, axes[0], -1)
    if not np.isfinite(ir).all():
        raise ValueError(f"{path}: nonfinite IR pixels; no silent interpolation")
    pix = ir.reshape(-1, n)
    mean = pix.mean(axis=0)
    error = pix - mean[None, :]
    frame_rmse = np.sqrt(np.mean(error**2, axis=0))
    spatial_span = pix.max(axis=0) - pix.min(axis=0)
    result = {
        "case": path.parent.name + "/" + path.name,
        "n_frames": n,
        "n_pixels": pix.shape[0],
        "frame_uniform_oracle_rmse_C": {
            "mean": float(frame_rmse.mean()),
            "max": float(frame_rmse.max()),
            "final": float(frame_rmse[-1]),
        },
        "all_pixels_all_frames_uniform_oracle_rmse_C": float(np.sqrt(np.mean(error**2))),
        "spatial_max_minus_min_C": {
            "max": float(spatial_span.max()),
            "final": float(spatial_span[-1]),
        },
        "ir_frame_mean_C": {"first": float(mean[0]), "final": float(mean[-1])},
        "reported_temperature_channel_4_C": {
            "first": float(electrical[0, 3]),
            "final": float(electrical[-1, 3]),
            "role": "UNVERIFIED; DO NOT SUBSTITUTE FOR IR SPATIAL MEAN",
        },
        "qualification": "MEASURED_SPATIAL_ORACLE_NOT_PREDICTION",
        "qualification_limit": "IR pixel mask, smoothing, sample timing and calibration not yet matched to paper",
    }
    return result


def audit(root: Path) -> dict:
    out = []
    for rate in CHARGE_RATES:
        folder = root / "CC" / f"{rate}C" / "ch"
        out.append(quantify_case(folder))
        out[-1]["nominal_c_rate"] = rate
    return {"source": "Battery-Intelligence-Lab/pouch-cell-thermal",
            "metric": "measured instantaneous uniform-surface oracle error floor",
            "cases": out}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_exp_directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("spatial_uniform_oracle.json"))
    args = parser.parse_args()
    result = audit(args.data_exp_directory)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for item in result["cases"]:
        print(json.dumps(item))


if __name__ == "__main__":
    main()
