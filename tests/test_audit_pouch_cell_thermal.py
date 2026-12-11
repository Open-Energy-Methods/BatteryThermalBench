from pathlib import Path
import numpy as np
from scipy.io import savemat

from scripts.audit_pouch_cell_thermal import audit, check_electrical, check_infrared


def test_electrical_matrix_and_hash(tmp_path: Path):
    path = tmp_path / "Expivium.mat"
    a = np.column_stack((
        np.arange(5, dtype=float),
        np.linspace(3.1, 3.9, 5),
        np.full(5, 6.0),
        np.linspace(25, 30, 5),
    ))
    savemat(path, {"Expivium": a})
    result, temperatures = check_electrical(path)
    assert result["shape"] == [5, 4]
    assert result["flags"] == []
    assert len(result["sha256"]) == 64
    assert np.allclose(temperatures, a[:, 3])


def test_nonuniform_sample_index_is_flagged(tmp_path: Path):
    path = tmp_path / "Expivium.mat"
    savemat(path, {"data": np.array([
        [0, 3.1, 1, 25], [1, 3.2, 1, 26], [3, 3.3, 1, 27]
    ], dtype=float)})
    result, _ = check_electrical(path)
    assert "NONUNIFORM_SAMPLE_INDEX" in result["flags"]


def test_ambiguous_electrical_variables_fail_closed(tmp_path: Path):
    path = tmp_path / "Expivium.mat"
    values = np.ones((5, 4))
    savemat(path, {"A": values, "B": values})
    import pytest
    with pytest.raises(ValueError, match="exactly one"):
        check_electrical(path)


def test_infrared_spatial_range(tmp_path: Path):
    path = tmp_path / "ExpIR.mat"
    frames = np.ones((3, 4, 5), dtype=np.float32) * 25
    frames[0, 0, :] = 30
    savemat(path, {"ExpIR": frames})
    result = check_infrared(path, 5)
    assert result["time_axis"] == 2
    assert result["frame_spatial_range_C"]["max"] == 5.0


def test_missing_cases_not_silently_ignored(tmp_path: Path):
    report = audit(tmp_path)
    assert len(report["cases"]) == 10
    assert all(c["status"] == "MISSING_ELECTRICAL" for c in report["cases"])


def test_terminal_nonfinite_voltage_and_current_are_flagged(tmp_path: Path):
    path = tmp_path / "Expivium.mat"
    a = np.column_stack((
        np.arange(6, dtype=float),
        np.linspace(3.1, 3.9, 6),
        np.full(6, -8.0),
        np.linspace(25, 28, 6)
    ))
    a[-1, 1:3] = np.nan
    savemat(path, {"Expivium": a})
    result, _ = check_electrical(path)
    assert result["qualified_electrical_rows"] == 5
    assert "TERMINAL_ROW_VOLTAGE_CURRENT_NONFINITE" in result["flags"]
    assert np.isfinite(result["voltage_max_V"])


def test_internal_nonfinite_fails_closed(tmp_path: Path):
    path = tmp_path / "Expivium.mat"
    a = np.column_stack((
        np.arange(6, dtype=float),
        np.linspace(3.1, 3.9, 6),
        np.full(6, -8.0),
        np.linspace(25, 28, 6)
    ))
    a[2, 1] = np.nan
    savemat(path, {"Expivium": a})
    import pytest
    with pytest.raises(ValueError, match="unqualified nonfinite"):
        check_electrical(path)
