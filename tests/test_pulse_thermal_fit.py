from pathlib import Path
import sys
import numpy as np
import pytest
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from fit_pulse_thermal import temperature_trace,source_trace,fit_shared


def test_constant_source_analytic():
    q=np.full(100,5.)
    t=temperature_trace(q,np.zeros(100),np.full(100,290.),295.,100.,1.,0.)
    assert np.allclose(t,295.)
    t=temperature_trace(q,np.zeros(100),np.full(100,290.),290.,100.,1.,0.)
    assert np.allclose(t,295.-5*np.exp(-np.arange(101)/100))


def test_adiabatic_and_zero_effective_conductance():
    q=np.full(4,5.)
    t=temperature_trace(q,np.zeros(4),np.full(4,290.),290.,100.,0.,0.)
    assert np.allclose(t,290.+.05*np.arange(5))
    t=temperature_trace(q,np.full(4,10.),np.full(4,290.),290.,100.,.01,.001)
    assert np.allclose(t,290.+.079*np.arange(5))


def test_entropy_coupling_independent_ivp():
    q=np.array([5.,6.,4.])
    i=np.array([72.,-72.,72.])
    ta=np.array([291.,292.,293.])
    c,g,s=100.,.5,.0003
    t=temperature_trace(q,i,ta,295.,c,g,s)
    expected=[295.]
    for k in range(len(q)):
        sol=solve_ivp(lambda _,y:(q[k]+i[k]*s*y-g*(y-ta[k]))/c,
                      (0,1),[expected[-1]],rtol=1e-11,atol=1e-12)
        expected.append(sol.y[0,-1])
    assert np.allclose(t,expected,rtol=1e-10)


def test_heat_capacity_conductance_scale_ambiguity():
    q=np.linspace(2,5,100)
    i=np.zeros(100)
    ta=np.full(100,290.)
    a=temperature_trace(q,i,ta,293.,200.,.8,0.)
    b=temperature_trace(2*q,i,ta,293.,400.,1.6,0.)
    assert np.allclose(a,b,rtol=1e-12,atol=1e-10)


def test_shared_synthetic_parameter_recovery():
    rec=[]
    for ix,q0 in enumerate([4.,7.,10.]):
        q=np.full(700,q0)
        i=np.zeros(701)
        ta=np.full(700,290.)
        y=temperature_trace(q,i[:-1],ta,290.+ix,240.,.8,0.)
        rec.append({"case":str(ix),"heat":q,"current":i,
                    "ambient":ta,"temperature":y})
    r=fit_shared(rec,0.)
    assert r["converged"] and r["rank"]==2
    assert r["capacity_J_per_K"]==pytest.approx(240.,rel=1e-5)
    assert r["conductance_W_per_K"]==pytest.approx(.8,rel=1e-5)
    assert r["pooled_tail_rmse_C"]<1e-7


def test_branch_source_is_separate_scenario():
    i=np.full(10,10.)
    mid=np.full(10,3.3)
    branch=mid+.02
    p={"R0_mohm":.5,"R1_mohm":.3,"a_per_sample":.9,"p0_mV":3.}
    base=source_trace(i,mid,branch,p,False)
    alt=source_trace(i,mid,branch,p,True)
    assert np.allclose(base,.08)
    assert np.allclose(alt-base,.2)


def test_invalid_thermal_input():
    with pytest.raises(ValueError):
        temperature_trace([1],[0],[0],290.,100.,1.,0.)
