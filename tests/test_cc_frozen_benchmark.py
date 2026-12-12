from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from cc_frozen_benchmark import reconstruct_soc,parameter_trace,ocp_trace,electrical_prediction,metrics


def rows():
    return [{"R0_mohm":x,"R1_mohm":.5,"a_per_sample":.9,"bias_mV":0.} for x in (.4,.6,.8)]


def test_soc_nominal_capacity_and_direction():
    assert reconstruct_soc(np.full(3601,9.),"ch")[-1]==pytest.approx(1.)
    assert reconstruct_soc(np.full(3601,-9.),"dch")[-1]==pytest.approx(0.)


def test_endpoint_hold_and_interpolation():
    z=np.array([-.1,.3,.4,.7,1.1])
    p=parameter_trace(z,rows(),"interpolated_endpoint_hold")
    assert np.allclose(p[:,0],[.4,.4,.5,.8,.8])
    assert np.allclose(parameter_trace(z,rows(),"fixed_50SOC")[:,0],.6)


def test_ocp_endpoint_extension_flag():
    z=np.array([-.1,.5,1.1])
    i=np.ones(3)
    c=(np.array([0.,1.]),np.array([3.,3.5]))
    d=(np.array([0.,.99]),np.array([2.9,3.4]))
    m,u,ext=ocp_trace(z,i,c,d,"directional")
    assert np.allclose(u,[3.,3.25,3.5])
    assert np.array_equal(ext,[True,False,True])


def test_frozen_electrical_heat_and_no_parameter_jumps():
    i=np.full(20,10.)
    z=np.full(20,.5)
    c=(np.array([0.,1.]),np.array([3.3,3.3]))
    v,q,ext,e=electrical_prediction(i,z,rows(),"fixed_50SOC",c,c,"midpoint",False)
    assert v[0]==pytest.approx(3.306)
    assert np.all(q>=.06-1e-12)
    assert e["absolute_RC_parameter_storage_jump_J"]==0


def test_storage_jump_not_counted_as_heat():
    i=np.full(20,10.)
    z=np.linspace(.3,.7,20)
    p=rows()
    p[2]["R1_mohm"]=1.
    c=(np.array([0.,1.]),np.array([3.3,3.3]))
    _,q,_,e=electrical_prediction(i,z,p,"interpolated_endpoint_hold",c,c,"midpoint",False)
    assert np.all(q>0)
    assert e["absolute_RC_parameter_storage_jump_J"]>0


def test_nonfinite_terminal_voltage_masked_and_empty_score():
    p=np.array([1.,2.,3.])
    o=np.array([1.,1.,np.nan])
    assert metrics(p,o,np.array([True,True,False]))["rmse"]==pytest.approx(1/np.sqrt(2))
    assert metrics(p,o,np.zeros(3,dtype=bool))["rmse"] is None
