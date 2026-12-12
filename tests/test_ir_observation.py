from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from ir_observation import overlap_weights,project,observe,registrations,preprocess,anchor_locations,compare
from pulse_spatial_comparison import fields


def test_overlap_constant_and_global_mean():
    w=overlap_weights(7,11)
    assert np.allclose(w.sum(axis=1),1)
    assert np.allclose(w.sum(axis=0),11/7)
    a=np.arange(35.).reshape(5,7)
    p=project(a,(11,13))
    assert p.mean()==pytest.approx(a.mean())
    assert np.allclose(project(np.ones((5,7)),(11,13)),1)


def test_orientation_hypotheses_and_shape():
    a=np.arange(6.).reshape(2,3)
    assert np.array_equal(observe(a,(2,3),(False,True,False)),a[::-1])
    assert np.array_equal(observe(a,(3,2),(True,False,False)),a.T)
    assert len(set(registrations((95,71))))==8


def test_no_temporal_smoothing_and_trim():
    a=np.stack([np.zeros((11,13)),np.ones((11,13))*10])
    p=preprocess(a,3,3.)
    assert p.shape==(2,5,7)
    assert np.allclose(p[0],0) and np.allclose(p[1],10)


def test_field_decomposition_and_uniform_oracle():
    m=np.array([[[1.,2.],[3.,4.]],[[2.,3.],[4.,5.]]])
    p=m+2
    hot,cold=anchor_locations(m)
    r=compare(p,m,hot,cold)
    assert r["field_rmse_C"]==pytest.approx(2)
    assert r["centered_shape_rmse_C"]==pytest.approx(0)
    assert r["uniform_oracle_shape_rmse_C"]==pytest.approx(np.sqrt(1.25))
    assert r["fixed_hot_rmse_C"]==pytest.approx(2)


def test_anchors_do_not_use_evaluation_frames():
    training=np.array([[[1.,2.],[3.,4.]]])
    hot,cold=anchor_locations(training)
    assert hot==(1,1) and cold==(0,0)
    target=training[:,::-1,::-1]
    r=compare(training,target,hot,cold)
    assert r["fixed_hot_rmse_C"]==3


def test_matched_conductance_and_conservation():
    q=np.ones(10)*6
    ta=np.ones(10)*295
    idx=np.array([0,5,10])
    a,ea=fields(q,ta,295.,400.,1.,26.,0.,idx)
    b,eb=fields(q,ta,295.,400.,1.,26.,.5,idx)
    assert a.shape==(3,32,24)
    assert np.ptp(a[-1])<1e-10
    assert np.ptp(b[-1])>0
    assert ea["face_G_W_per_K"]+ea["edge_G_W_per_K"]==pytest.approx(1)
    assert eb["face_G_W_per_K"]+eb["edge_G_W_per_K"]==pytest.approx(1)
    assert eb["max_step_closure_J"]<1e-8
