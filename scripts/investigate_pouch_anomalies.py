"""Detailed, non-destructive QC of the published 2C/10C discharge anomalies.

Compares raw IVIUM mean-T column against unmasked IR pixel mean by
**array index only**; time calibration and IR active-cell mask remain unknown.
No modifications, interpolation, or silent NaN removal.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
from scipy.io import loadmat


def unique_array(path: Path, ndim: int, ncols: int | None = None) -> np.ndarray:
    mat = loadmat(path)
    found = [(k, v) for k, v in mat.items() if not k.startswith("__")
             and isinstance(v, np.ndarray) and v.ndim == ndim
             and np.issubdtype(v.dtype, np.number)
             and (ncols is None or v.shape[1] == ncols)]
    if len(found) != 1:
        raise ValueError(f"{path}: ambiguous numeric arrays {[k for k, _ in found]}")
    return found[0][1].astype(float)


def inspect_case(root: Path, rate: int, mode: str) -> dict:
    folder = root / "CC" / f"{rate}C" / mode
    x = unique_array(folder / "Expivium.mat", 2, 4)
    ir = unique_array(folder / "ExpIR.mat", 3)
    result = {"case": f"{rate}C/{mode}", "n": int(x.shape[0]),
              "electrical_nonfinite_by_column": {}, "electrical_nonfinite_first_rows": {},
              "ir_shape": list(ir.shape), "ir_nonfinite_count": int((~np.isfinite(ir)).sum())}
    for idx, field in enumerate(("sample", "voltage_V", "current_A", "mean_T_C")):
        bad_rows = np.flatnonzero(~np.isfinite(x[:, idx]))
        result["electrical_nonfinite_by_column"][field] = int(len(bad_rows))
        result["electrical_nonfinite_first_rows"][field] = bad_rows[:12].tolist()
    possible_axes = [idx for idx, size in enumerate(ir.shape) if size == x.shape[0]]
    if len(possible_axes) != 1:
        result["ir_time_alignment"] = "AMBIGUOUS_ARRAY_AXIS"
        return result
    spatial = np.moveaxis(ir, possible_axes[0], -1).reshape(-1, x.shape[0])
    pix_count = np.isfinite(spatial).sum(axis=0)
    ir_mean = np.nanmean(spatial, axis=0)
    result["ir_valid_pixel_count_min"] = int(pix_count.min())
    result["ir_valid_pixel_count_max"] = int(pix_count.max())
    good = np.isfinite(ir_mean) & np.isfinite(x[:, 3])
    result["index_matched_finite_frames"] = int(good.sum())
    if good.any():
        diff = ir_mean[good] - x[good, 3]
        result["unmasked_ir_minus_ivium_mean_C"] = {
            "mean": float(diff.mean()), "rmse": float(np.sqrt(np.mean(diff * diff))),
            "min": float(diff.min()), "max": float(diff.max()),
        }
    result["interpretation"] = "Index-matched only; pixel region, camera emissivity and physical timestamps not qualified"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_exp_directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("pouch_cell_anomaly_diagnostics.json"))
    args = parser.parse_args()
    result = {"status": "DATA_QC_NOT_MODEL_VALIDATION", "cases": [
        inspect_case(args.data_exp_directory, rate, mode)
        for rate, mode in ((2, "dch"), (10, "dch"), (2, "ch"), (10, "ch"))]}
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for item in result["cases"]:
        print(json.dumps(item))


if __name__ == "__main__":
    main()
