from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.io import savemat

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_pulse_calibration import audit, audit_case, segments, spatial_metrics


def test_contiguous_segments_and_boundary_flags():
    r = segments(np.array([0, 8, 8, -8, -8, 0]), 8)
    assert [s["state"] for s in r] == [0, 1, -1, 0]
    assert [s["samples"] for s in r] == [1, 2, 2, 1]
    assert [s["touches_record_boundary"] for s in r] == [True, False, False, True]


def test_nonfinite_current_rejected():
    with pytest.raises(ValueError):
        segments(np.array([0, np.nan]), 8)


def test_uniform_ir_has_zero_spatial_error():
    ir = np.broadcast_to(np.arange(5.), (9, 8, 5))
    r = spatial_metrics(ir, 3, 3)
    assert r["uniform_oracle_rmse_C"] == pytest.approx(0, abs=1e-12)
    assert r["mean_final_C"] == pytest.approx(4)


def test_roi_sensitivity_and_fixed_coordinates():
    ir = np.zeros((9, 8, 5))
    ir[0, 0, 3] = 8
    raw = spatial_metrics(ir, 0, 0)
    cropped = spatial_metrics(ir, 3, 0)
    assert raw["hot_pixel_zero_based"] == [0, 0]
    assert raw["anchor_frame"] == 3
    assert raw["max_spatial_span_C"] == 8
    assert cropped["max_spatial_span_C"] == 0


def test_no_temporal_smoothing():
    ir = np.zeros((9, 8, 5))
    ir[:, :, 2] = 10
    r = spatial_metrics(ir, 0, 3)
    assert r["mean_peak_C"] == pytest.approx(10)
    assert r["mean_final_C"] == pytest.approx(0)


def test_case_with_nonlast_time_axis(tmp_path):
    e = np.column_stack([np.arange(6), np.full(6, 3.3),
                         [0, 72, 72, -72, -72, 0], np.full(6, 20)])
    savemat(tmp_path / "Expivium.mat", {"e": e})
    savemat(tmp_path / "ExpIR.mat", {"ir": np.full((6, 9, 8), 22.)})
    r = audit_case(tmp_path, 30, 8, 50)
    assert r["ir_shape"] == [9, 8, 6]
    assert r["role"] == "CALIBRATION_CANDIDATE"
    assert r["candidate_seconds_per_sample_assuming_nominal_active_duration"] == 25
    assert r["ir_minus_channel4_mean_C"] == pytest.approx(2)
    assert r["timing_status"].startswith("UNVERIFIED")


def test_missing_cases_flagged_without_accessing_cc(tmp_path):
    r = audit(tmp_path)
    assert len(r["cases"]) == 9
    assert all(c["status"] == "QC_EXCEPTION" for c in r["cases"])
    assert "CC holdouts not accessed" in r["scope"]
