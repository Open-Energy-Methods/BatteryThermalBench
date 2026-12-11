from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pulse_transfer_study import soc_trace,metrics,transfer_prediction
from fit_pulse_ecm import response


def test_half_period_soc_excursion():
    i=np.tile(np.repeat([-72.,72.],25),3)
    z=soc_trace(i,.5,50,"initial_nominal")
    assert z[25]==pytest.approx(.5-72*25/(9*3600))
    assert z[50]==pytest.approx(.5)


def test_centered_soc():
    i=np.tile(np.repeat([-72.,72.],25),3)
    z=soc_trace(i,.5,50,"first_period_centered")
    assert (z[:51].min()+z[:51].max())/2==pytest.approx(.5)


def test_target_polarization_initialization_no_target_voltage():
    i=np.ones(10)*72
    u=np.ones(10)*3.3
    f={"params":{"R0_mohm":.5,"R1_mohm":.3,"a_per_sample":.9,"p0_mV":-50,"bias_mV":2}}
    v=transfer_prediction(i,u,f,True)
    assert np.allclose(v,response(i,u,[.5,.3,.9,0,2],True))


def test_fixed_burn_in_and_full_error():
    err=np.r_[np.ones(250)*10,np.zeros(250)]
    r=metrics(err,50)
    assert r["burn_in_samples"]==250
    assert r["after_five_periods_rmse_mV"]==0
    assert r["full_rmse_mV"]==pytest.approx(10/np.sqrt(2))
