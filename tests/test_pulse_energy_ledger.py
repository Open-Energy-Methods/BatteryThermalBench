from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pulse_energy_ledger import ledger
from fit_pulse_ecm import response

P={"R0_mohm":.5,"R1_mohm":.3,"a_per_sample":.9,"p0_mV":0,"bias_mV":0}


def test_constant_current_steady_ledger():
    i=np.full(101,10.)
    u=np.full(101,3.3)
    p={**P,"p0_mV":3.}
    v=u+.008
    r=ledger(i,v,u,u,p,1.,0)
    assert r["mean_power_W"]["ohmic"]==pytest.approx(.05)
    assert r["mean_power_W"]["polarization_dissipation"]==pytest.approx(.03)
    assert r["energy_J"]["polarization_storage_change"]==pytest.approx(0,abs=1e-10)
    assert r["closure_error_J"]==pytest.approx(0,abs=1e-10)


def test_directional_reference_work_kept_separate():
    i=np.tile([-10.,10.],51)
    m=np.full(len(i),3.3)
    u=m+.02*np.sign(i)
    v=response(i,u,[.5,.3,.9,0,0],True)
    r=ledger(i,v,m,u,P,1.,20)
    assert r["mean_power_W"]["branch_reference_work"]==pytest.approx(.2)
    assert r["mean_power_W"]["resistor_plus_branch_work"]-r["mean_power_W"]["resistor_dissipation"]==pytest.approx(.2)
    assert r["closure_error_J"]==pytest.approx(0,abs=1e-10)


def test_nonzero_residual_and_bias_accounting():
    i=np.full(20,10.)
    m=np.full(20,3.3)
    v=response(i,m,[.5,.3,.9,0,2],True)+.001
    r=ledger(i,v,m,m,{**P,"bias_mV":2},1.,5)
    assert r["mean_power_W"]["voltage_bias_work"]==pytest.approx(.02)
    assert r["mean_power_W"]["voltage_residual_work"]==pytest.approx(.01)
    assert r["closure_error_J"]==pytest.approx(0,abs=1e-10)


def test_zero_current_relaxation_releases_rc_storage():
    i=np.zeros(50)
    u=np.full(50,3.3)
    p={**P,"p0_mV":20}
    v=response(i,u,[.5,.3,.9,20,0],True)
    r=ledger(i,v,u,u,p,1.,0)
    e=r["energy_J"]
    assert e["polarization_dissipation"]>0
    assert e["polarization_dissipation"]==pytest.approx(-e["polarization_storage_change"])
    assert e["observed_midpoint_excess"]==0


def test_invalid_window():
    with pytest.raises(ValueError):
        ledger([1,1],[3,3],[3,3],[3,3],P,1.,1)
