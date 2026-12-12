from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pulse_thermal_transfer import predict_frozen,score


def fixture():
    i=np.tile(np.repeat([-18.,18.],50),8)
    t={"soc":50,"current":i,"temperature":np.full(len(i),295.),
       "channel4":np.full(len(i),294.)}
    p={"R0_mohm":.5,"R1_mohm":.3,"a_per_sample":.9,"p0_mV":50.}
    params={"midpoint":p,"directional":p.copy()}
    ch=(np.array([0.,1.]),np.array([3.3,3.3]))
    dc=(np.array([0.,1.]),np.array([3.2,3.2]))
    return t,params,ch,dc


def test_target_temperature_tail_cannot_change_prediction():
    t,p,ch,dc=fixture()
    args=("midpoint_resistors","channel4_proxy",0.,250.,1.,p,ch,dc)
    a,_,_=predict_frozen(t,*args)
    t["temperature"][1:]+=100
    b,_,_=predict_frozen(t,*args)
    assert np.array_equal(a,b)


def test_target_polarization_reset_and_no_mutation():
    t,p,ch,dc=fixture()
    a,_,_=predict_frozen(t,"midpoint_resistors","fixed_21p7_C",0.,250.,1.,p,ch,dc)
    assert p["midpoint"]["p0_mV"]==50.
    p["midpoint"]["p0_mV"]=-99.
    b,_,_=predict_frozen(t,"midpoint_resistors","fixed_21p7_C",0.,250.,1.,p,ch,dc)
    assert np.array_equal(a,b)


def test_branch_scenario_preserves_separate_heat():
    t,p,ch,dc=fixture()
    _,_,q=predict_frozen(t,"directional_resistors","fixed_21p7_C",0.,250.,1.,p,ch,dc)
    _,_,b=predict_frozen(t,"directional_plus_branch","fixed_21p7_C",0.,250.,1.,p,ch,dc)
    assert np.allclose(b-q,.9)


def test_metrics_fixed_burn_in():
    y=np.ones(1000)*295
    p=y.copy()
    p[1:500]+=1
    p[500:]+=.2
    r=score(p,y)
    assert r["after_burn_in"]["rmse_C"]==pytest.approx(.2)
    assert r["full_excluding_initial"]["rmse_C"]> .2
    assert r["peak_error_C"]==pytest.approx(1.)


def test_unknown_ambient_rejected():
    t,p,ch,dc=fixture()
    with pytest.raises(ValueError):
        predict_frozen(t,"midpoint_resistors","unknown",0.,250.,1.,p,ch,dc)
