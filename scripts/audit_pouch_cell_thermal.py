"""Read-only qualification of the Battery Intelligence Lab MAT measurements.

No model fitting, interpolation, data redistribution, or inferred SOC.
Usage:
 python scripts/audit_pouch_cell_thermal.py /path/to/pouch-cell-thermal/data/exp --output audit.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.io import loadmat

RATES = (2, 4, 6, 8, 10)
STATES = ("ch", "dch")


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def read_numeric_array(path: Path, ndim: int) -> tuple[str, np.ndarray]:
    """Fail closed on ambiguous matrices instead of guessing signal identities."""
    mat = loadmat(path)
    arrays = [(key, value) for key, value in mat.items()
              if not key.startswith("__") and isinstance(value, np.ndarray)
              and np.issubdtype(value.dtype, np.number) and value.ndim == ndim]
    if ndim == 2:
        arrays = [(k, v) for k, v in arrays if v.shape[1] == 4]
    if len(arrays) != 1:
        raise ValueError(f"{path}: expected exactly one matching {ndim}D array, found {[k for k, _ in arrays]}")
    return arrays[0]


def check_electrical(path: Path) -> tuple[dict, np.ndarray]:
    key, data = read_numeric_array(path, 2)
    if data.shape[0] < 2:
        raise ValueError(f"{path}: fewer than two observations")
    finite = np.isfinite(data)
    terminal_invalid_vi = (not finite.all()
        and finite[:-1].all() and finite[-1, 0] and finite[-1, 3]
        and not finite[-1, 1] and not finite[-1, 2])
    if not finite.all() and not terminal_invalid_vi:
        raise ValueError(f"{path}: unqualified nonfinite electrical or temperature samples")
    sample, voltage, current, mean_temp = (data[:, i].astype(float) for i in range(4))
    diffs = np.diff(sample)
    flags = ["TERMINAL_ROW_VOLTAGE_CURRENT_NONFINITE"] if terminal_invalid_vi else []
    if not (diffs > 0).all():
        flags.append("NONMONOTONIC_SAMPLE_INDEX")
    if not np.allclose(diffs, diffs[0], rtol=0, atol=1e-8):
        flags.append("NONUNIFORM_SAMPLE_INDEX")
    if (voltage[np.isfinite(voltage)] <= 0).any() or (voltage[np.isfinite(voltage)] > 6).any():
        flags.append("VOLTAGE_RANGE_REVIEW")
    if (mean_temp < -40).any() or (mean_temp > 120).any():
        flags.append("TEMPERATURE_RANGE_REVIEW")
    if np.sign(np.nanmin(current)) != np.sign(np.nanmax(current)):
        flags.append("CURRENT_SIGN_CHANGE")
    result = {
        "file": str(path), "sha256": sha256_file(path), "variable": key,
        "shape": list(data.shape), "sample_first": float(sample[0]),
        "sample_last": float(sample[-1]), "sample_step_median": float(np.median(diffs)),
        "voltage_min_V": float(np.nanmin(voltage)), "voltage_max_V": float(np.nanmax(voltage)),
        "current_min_A": float(np.nanmin(current)), "current_max_A": float(np.nanmax(current)),
        "qualified_electrical_rows": int(np.isfinite(voltage * current).sum()),
        "temperature_min_C": float(mean_temp.min()),
        "temperature_max_C": float(mean_temp.max()), "flags": flags,
        "sample_is_elapsed_seconds": "UNVERIFIED",
        "temperature_sensor_calibration": "UNVERIFIED",
        "soc_window": "UNVERIFIED",
    }
    return result, mean_temp


def check_infrared(path: Path, reference_count: int) -> dict:
    key, frames = read_numeric_array(path, 3)
    flags = []
    dims = list(frames.shape)
    possible_axes = [i for i, size in enumerate(dims) if size == reference_count]
    if len(possible_axes) == 1:
        time_axis = possible_axes[0]
    else:
        time_axis = None
        flags.append("IR_TIME_AXIS_NOT_UNIQUELY_IDENTIFIED")
    if not np.isfinite(frames).all():
        flags.append("IR_NONFINITE_VALUES")
    if float(np.nanmin(frames)) < -40 or float(np.nanmax(frames)) > 120:
        flags.append("IR_TEMPERATURE_RANGE_REVIEW")
    result = {
        "file": str(path), "sha256": sha256_file(path), "variable": key,
        "shape": dims, "dtype": str(frames.dtype),
        "time_axis": time_axis, "flags": flags,
        "pixel_size": "UNVERIFIED", "emissivity": "UNVERIFIED",
        "camera_calibration": "UNVERIFIED",
    }
    if time_axis is not None and np.isfinite(frames).all():
        cube = np.moveaxis(frames, time_axis, -1).astype(float)
        spatial = cube.reshape(-1, reference_count)
        gradients = np.max(spatial, axis=0) - np.min(spatial, axis=0)
        result["frame_spatial_range_C"] = {
            "min": float(gradients.min()), "median": float(np.median(gradients)),
            "max": float(gradients.max())
        }
        result["frame_mean_difference_from_electrical"] = "NOT_COMPUTED_UNTIL_TIME_SYNC_VERIFIED"
    return result


def audit(root: Path) -> dict:
    observations = []
    for rate in RATES:
        for state in STATES:
            folder = root / "CC" / f"{rate}C" / state
            vpath, irpath = folder / "Expivium.mat", folder / "ExpIR.mat"
            entry = {"c_rate_label": rate, "mode": state, "folder": str(folder)}
            if not vpath.is_file():
                entry["status"] = "MISSING_ELECTRICAL"
            else:
                try:
                    electrical, _ = check_electrical(vpath)
                    entry["electrical"] = electrical
                    if irpath.is_file():
                        entry["infrared"] = check_infrared(irpath, electrical["shape"][0])
                        entry["status"] = "STRUCTURAL_INSPECTION_ONLY"
                    else:
                        entry["status"] = "MISSING_INFRARED"
                except Exception as exc:
                    entry["status"] = "QC_EXCEPTION"
                    entry["error"] = str(exc)
            observations.append(entry)
    return {
        "source": "Battery-Intelligence-Lab/pouch-cell-thermal",
        "source_readme": "https://github.com/Battery-Intelligence-Lab/pouch-cell-thermal",
        "qualification": "STRUCTURAL_ONLY_NOT_MODEL_VALIDATION",
        "reported_1C_camera_calibration_problem": True,
        "cases": observations
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_exp_directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("pouch_cell_audit.json"))
    args = parser.parse_args()
    result = audit(args.data_exp_directory)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Inspected {len(result['cases'])} intended CC cases; report: {args.output}")
    for c in result["cases"]:
        print(f"{c['c_rate_label']}C/{c['mode']}: {c['status']}")


if __name__ == "__main__":
    main()
