from pathlib import Path
import numpy as np
from scipy.io import savemat

from scripts.spatial_uniform_oracle import quantify_case


def write_case(folder: Path, ir: np.ndarray):
    folder.mkdir(parents=True, exist_ok=True)
    n = ir.shape[-1]
    electrical = np.column_stack((np.arange(n), np.ones(n)*3.2,
                                   np.ones(n)*12, np.ones(n)*22))
    savemat(folder / "Expivium.mat", {"Expivium": electrical})
    savemat(folder / "ExpIR.mat", {"ExpIR": ir})


def test_uniform_field_gives_zero_oracle_error(tmp_path: Path):
    ir = np.full((2, 3, 5), 28.0)
    write_case(tmp_path, ir)
    result = quantify_case(tmp_path)
    assert result["all_pixels_all_frames_uniform_oracle_rmse_C"] == 0.0
    assert result["spatial_max_minus_min_C"]["max"] == 0.0


def test_two_temperature_zones_have_known_rmse(tmp_path: Path):
    ir = np.zeros((2, 2, 5), dtype=float)
    ir[0, :, :] = 20
    ir[1, :, :] = 24
    write_case(tmp_path, ir)
    result = quantify_case(tmp_path)
    assert np.isclose(result["all_pixels_all_frames_uniform_oracle_rmse_C"], 2.0)
    assert np.isclose(result["spatial_max_minus_min_C"]["final"], 4.0)


def test_nonfinite_ir_fails_without_pixel_dropping(tmp_path: Path):
    import pytest
    ir = np.full((2, 3, 5), 28.0)
    ir[0, 0, 2] = np.nan
    write_case(tmp_path, ir)
    with pytest.raises(ValueError, match="nonfinite IR"):
        quantify_case(tmp_path)
