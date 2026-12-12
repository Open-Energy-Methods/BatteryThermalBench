from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from collector_heat import collector,patch_contacts,pair_weights,allocate
from pulse_spatial_comparison import fields


def test_one_cell_exact_contact():
    r=collector(1,1,.1,.2,1.,[[2.]],3.)
    assert r["potential_V"][0,0]==pytest.approx(1.5)
    assert r["contact_W"][0,0]==pytest.approx(4.5)
    assert r["collector_W"][0,0]==0.


def test_current_reversal_and_quadratic_power():
    g=patch_contacts(8,10,.145,.195,"north",.02,.08,50.)
    a=collector(8,10,.145,.195,1.,g,1.)
    b=collector(8,10,.145,.195,1.,g,-3.)
    assert np.allclose(b["potential_V"],-3*a["potential_V"])
    assert np.allclose(b["collector_W"],9*a["collector_W"])
    assert np.allclose(b["contact_W"],9*a["contact_W"])
    assert b["terminal_current_A"]==pytest.approx(-3.)
    assert b["max_kcl_residual_A"]<1e-10


def test_full_edge_one_dimensional_analytic_limit():
    # uniform injection into sheet, full-width contact: R=L/(3*S*W)+1/G
    lx,ly,s,h=.1,.2,2.,100.
    exact=ly/(3*s*lx)+1/(h*lx)
    errors=[]
    for ny in (10,20,40):
        g=patch_contacts(4,ny,lx,ly,"north",0,lx,h)
        r=collector(4,ny,lx,ly,s,g,1.)
        errors.append(abs(r["dissipated_power_W"]-exact))
        assert np.allclose(r["potential_V"],r["potential_V"][:,0,None])
    assert errors[2]<errors[1]<errors[0]
    assert errors[-1]<.02


def test_contact_area_mesh_invariance_and_pair_normalization():
    for nx in (7,13,31):
        g=patch_contacts(nx,10,.145,.195,"north",.02,.08,50.)
        assert g.sum()==pytest.approx(3.)
    c,t,r=pair_weights(24,32,.145,.195)
    assert c.sum()+t.sum()==pytest.approx(1)
    assert c.min()>=0 and t.min()>=0
    assert np.allclose(c,c[:,::-1])
    assert np.allclose(t,t[:,::-1])
    assert r["max_kcl_residual_A"]<1e-10


def test_power_redistribution_not_addition():
    c,t,_=pair_weights(24,32,.145,.195)
    bulk,coll,tab=allocate(6.,4.,.5,c,t)
    assert bulk.sum()==pytest.approx(4.)
    assert coll.sum()+tab.sum()==pytest.approx(2.)
    assert (bulk+coll+tab).sum()==pytest.approx(6.)
    with pytest.raises(ValueError):
        allocate(3.,4.,.5,c,t)


def test_distributed_temperature_preserves_total_source_and_uniform_limit():
    c,t,_=pair_weights(24,32,.145,.195)
    q=np.ones(10)*6
    ta=np.ones(10)*295
    idx=np.array([0,5,10])
    a,_=fields(q,ta,295.,400.,1.,200.,0.,idx)
    uniform=np.array([sum(allocate(x,4.,0.,c,t)) for x in q])
    b,_=fields(q,ta,295.,400.,1.,200.,0.,idx,uniform)
    assert np.allclose(a,b)
    maps=np.array([sum(allocate(x,4.,.5,c,t)) for x in q])
    d,e=fields(q,ta,295.,400.,1.,200.,0.,idx,maps)
    assert np.ptp(d[-1])>0
    assert d[-1].mean()==pytest.approx(a[-1].mean(),abs=1e-9)
    assert e["max_step_closure_J"]<1e-8
    with pytest.raises(ValueError):
        fields(q,ta,295.,400.,1.,200.,0.,idx,maps*2)


def test_invalid_ungrounded_network():
    with pytest.raises(ValueError):
        collector(3,3,.1,.2,1.,np.zeros((3,3)),1.)
