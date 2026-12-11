"""R1.3: read-only calibration-pulse QC; no fitting and no CC reads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

from spatial_uniform_oracle import single_numeric

SOCS = (30, 50, 70)
PROTOCOLS = ((2, 100), (4, 100), (8, 50))
CAPACITY_AH = 9.0


def segments(current: np.ndarray, nominal_a: float) -> list[dict]:
    """Describe contiguous current states in sample units, not seconds."""
    if current.ndim != 1 or len(current) == 0 or not np.isfinite(current).all():
        raise ValueError("invalid current")
    if not np.isfinite(nominal_a) or nominal_a <= 0:
        raise ValueError("invalid nominal current")
    state = np.where(current >= 0.5 * nominal_a, 1,
                     np.where(current <= -0.5 * nominal_a, -1, 0))
    boundaries = np.r_[0, np.flatnonzero(np.diff(state)) + 1, len(state)]
    return [{"start": int(a), "stop_exclusive": int(b),
             "samples": int(b-a), "state": int(state[a]),
             "median_current_A": float(np.median(current[a:b])),
             "touches_record_boundary": bool(a == 0 or b == len(state))}
            for a, b in zip(boundaries[:-1], boundaries[1:])]


def spatial_metrics(ir: np.ndarray, trim: int, sigma: float) -> dict:
    """Candidate rectangular ROI sensitivity, not the paper's verified mask.

    Smooth spatial dimensions only, before trimming. Fix hot/cold positions
    at the frame of greatest spatial span, within this run, for diagnostics.
    This is retrospective and must not select validation observables.
    """
    if ir.ndim != 3 or min(ir.shape) < 1 or not np.isfinite(ir).all():
        raise ValueError("invalid IR array")
    if trim < 0 or 2 * trim >= min(ir.shape[:2]) or sigma < 0:
        raise ValueError("invalid ROI/smoothing")
    data = gaussian_filter(ir, sigma=(sigma, sigma, 0), mode="nearest",
                           truncate=2.0) if sigma else ir
    roi = data[trim:-trim, trim:-trim, :] if trim else data
    flat = roi.reshape(-1, roi.shape[-1])
    mean = flat.mean(axis=0)
    span = flat.max(axis=0) - flat.min(axis=0)
    frame = int(np.argmax(span))
    hot = int(np.argmax(flat[:, frame]))
    cold = int(np.argmin(flat[:, frame]))
    def position(index: int) -> list[int]:
        return [int(x) + trim for x in np.unravel_index(index, roi.shape[:2])]
    return {"trim_pixels": trim, "sigma_pixels": sigma,
            "pixel_count": int(flat.shape[0]), "anchor_frame": frame,
            "hot_pixel_zero_based": position(hot),
            "cold_pixel_zero_based": position(cold),
            "max_spatial_span_C": float(span.max()),
            "mean_first_C": float(mean[0]), "mean_final_C": float(mean[-1]),
            "mean_peak_C": float(mean.max()),
            "uniform_oracle_rmse_C": float(np.sqrt(np.mean(np.var(flat, axis=0)))),
            "fixed_hot_cold_max_difference_C": float(np.max(flat[hot]-flat[cold]))}


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def audit_case(folder: Path, soc: int, rate: int, duration: int) -> dict:
    epath, ipath = folder / "Expivium.mat", folder / "ExpIR.mat"
    e = single_numeric(epath, 2)
    raw = single_numeric(ipath, 3)
    if len(e) < 2 or not np.isfinite(e).all():
        raise ValueError("nonfinite or insufficient electrical samples")
    axes = [i for i, size in enumerate(raw.shape) if size == len(e)]
    if len(axes) != 1:
        raise ValueError("ambiguous IR time axis")
    ir = np.moveaxis(raw, axes[0], -1)
    if not np.isfinite(ir).all():
        raise ValueError("nonfinite IR pixels")
    step = np.diff(e[:, 0])
    if not np.all(step > 0):
        raise ValueError("nonmonotonic sample indices")
    runs = segments(e[:, 2], rate * CAPACITY_AH)
    interior = [x["samples"] for x in runs
                if x["state"] and not x["touches_record_boundary"]]
    mean = ir.mean(axis=(0, 1))
    # A conditional timing consistency diagnostic, not a confirmed clock.
    candidate = duration / float(np.median(interior)) if interior else None
    return {"case": f"{soc}SOC/{rate}C{duration}s",
            "role": "CALIBRATION_CANDIDATE" if rate == 8 else "PULSE_DIAGNOSTIC_ONLY",
            "source_sha256": {"electrical": sha256(epath), "ir": sha256(ipath)},
            "n_samples": len(e), "ir_shape": list(ir.shape),
            "sample_step_min": float(step.min()), "sample_step_max": float(step.max()),
            "nominal_current_A": rate * CAPACITY_AH, "nominal_pulse_seconds": duration,
            "segments": runs, "interior_active_segment_samples": interior,
            "candidate_seconds_per_sample_assuming_nominal_active_duration": candidate,
            "timing_status": "UNVERIFIED; DO NOT USE FOR SI PARAMETER FITTING",
            "voltage_range_V": [float(e[:,1].min()), float(e[:,1].max())],
            "current_range_A": [float(e[:,2].min()), float(e[:,2].max())],
            "channel4_range_C": [float(e[:,3].min()), float(e[:,3].max())],
            "ir_minus_channel4_mean_C": float(np.mean(mean-e[:,3])),
            "channel4_role": "UNRESOLVED; not accepted as surface or ambient",
            "spatial_sensitivity": [spatial_metrics(ir, t, s)
                                    for t in (0, 3) for s in (0.0, 3.0)],
            "status": "STRUCTURAL_QC_ONLY"}


def audit(root: Path) -> dict:
    records = []
    for soc in SOCS:
        for rate, duration in PROTOCOLS:
            case = f"{soc}SOC/{rate}C{duration}s"
            try:
                records.append(audit_case(root / "pulse" / case, soc, rate, duration))
            except (OSError, ValueError, NotImplementedError) as exc:
                records.append({"case": case, "status": "QC_EXCEPTION", "error": str(exc)})
    return {"source": "Battery-Intelligence-Lab/pouch-cell-thermal",
            "scope": "pulse only; CC holdouts not accessed",
            "cases": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_exp_directory", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.data_exp_directory)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for record in result["cases"]:
        print(json.dumps({k: v for k, v in record.items() if k != "segments"}, allow_nan=False))
    if any(r["status"] == "QC_EXCEPTION" for r in result["cases"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
