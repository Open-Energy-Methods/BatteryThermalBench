from pathlib import Path
import sys
import numpy as np
import pytest
from scipy.integrate import quad
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from fit_pulse_ecm import response,fit_case,ocp_values
from thermal_energy_kernel import rc_step,thermal_step,coupled_step


def test_response_sample_convention():
    i=np.full(5,10.)
    u=np.full(5,3.3)
    v=response(i,u,[1,2,.5,0,0],True)
    assert np.allclose(v,3.31+.02*(1-.5**np.arange(5)))


def test_conditional_synthetic_parameter_recovery():
    i=np.tile(np.repeat([-72.,72.],25),16)
    u=np.full(len(i),3.3)
    p=[.3,.5,.88,15,2]
    v=response(i,u,p,True)
    fit=fit_case(i,v,u,True)
    assert fit["converged"]
    assert np.allclose(list(fit["params"].values()),p,rtol=1e-5,atol=1e-5)
    assert fit["tail_rmse_mV"]<1e-6


def test_no_ocp_extrapolation():
    c=(np.array([.1,.9]),np.array([3.,3.5]))
    with pytest.raises(ValueError):
        ocp_values(np.array([0.]),np.array([1.]),c,c,"midpoint")


@pytest.mark.parametrize("i,p",[(72.,.01),(-72.,.02),(0.,.04)])
def test_rc_heat_against_independent_quadrature(i,p):
    r0,r1,c,dt=.0005,.001,10000.,2.
    r=rc_step(i,p,r0,r1,c,dt)
    q=quad(lambda t:i*i*r0+(i*r1+(p-i*r1)*np.exp(-t/(r1*c)))**2/r1,0,dt)[0]
    assert r["irreversible_J"]==pytest.approx(q,abs=1e-10)
    assert r["excess_electrical_work_J"]==pytest.approx(q+r["polarization_storage_change_J"])


def test_thermal_adiabatic_and_steady():
    a=thermal_step(300,290,100,0,20,5)
    assert a["T_end_K"]==301
    assert a["rejected_heat_J"]==0
    s=thermal_step(310,300,100,2,20,50)
    assert s["T_end_K"]==310
    assert s["rejected_heat_J"]==1000


def test_independent_convective_heat_integral():
    t,ta,c,g,q,dt=310,290,100,2,15,30
    r=thermal_step(t,ta,c,g,q,dt)
    loss=quad(lambda s:g*(q/g+(t-ta-q/g)*np.exp(-g*s/c)),0,dt)[0]
    assert r["rejected_heat_J"]==pytest.approx(loss)


def test_reversible_sign_and_energy_balance():
    for i in (-72.,72.):
        r=coupled_step(i,0,300,295,.0005,.001,10000,300,2,.0002,2)
        assert np.sign(r["reversible_heat_J"])==np.sign(i)
        assert r["stored_heat_J"]+r["rejected_heat_J"]==pytest.approx(r["irreversible_J"]+r["reversible_heat_J"])
