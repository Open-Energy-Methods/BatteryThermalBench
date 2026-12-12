from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from sheet_thermal_fvm import Sheet,ImplicitSheet
from verify_sheet_thermal import run


def sheet(nx=8,ny=6):
    return Sheet(.195,.145,.00412,nx,ny,2.4e6,12.,5.)


def test_internal_flux_conservative_symmetric():
    s=sheet()
    l=s.conduction().toarray()
    assert np.allclose(l,l.T)
    assert np.allclose(l.sum(axis=0),0)
    assert np.linalg.eigvalsh(l).min()>-1e-12


def test_adiabatic_uniform_heating():
    s=sheet()
    t,e=ImplicitSheet(s,2.).step(300.,1.)
    assert np.allclose(t,300+2/s.capacity)
    assert e["stored_J"]==pytest.approx(2*s.nx*s.ny)
    assert abs(e["closure_J"])<1e-8


def test_uniform_face_loss_matches_backward_euler_lumped():
    s=sheet()
    g=s.face_conductance(5.,8.)
    t,e=ImplicitSheet(s,2.,(g,)).step(310.,0.,(290.,))
    expected=(s.capacity/2*310+g[0,0]*290)/(s.capacity/2+g[0,0])
    assert np.allclose(t,expected)
    assert e["reservoir_rejected_J"][0]>0


def test_patch_overlap_independent_of_mesh():
    for n in (7,13,31):
        s=sheet(n,n)
        g=s.edge_patch("north",.021,.067,400.)
        assert g.sum()==pytest.approx(.046*s.thickness*400)
        assert np.count_nonzero(g[:-1])==0


def test_multiple_reservoirs_and_nonuniform_source_balance():
    s=sheet()
    face=s.face_conductance(8,8)
    edge=s.edge_patch("west",0,.1,200)
    q=np.zeros(s.shape); q[2,3]=6.
    t,e=ImplicitSheet(s,5.,(face,edge)).step(300,q,(295,310))
    assert np.ptp(t)>0
    assert e["reservoir_rejected_J"][0]>0
    assert e["reservoir_rejected_J"][1]<0
    assert abs(e["closure_J"])<1e-8


def test_discrete_maximum_principle():
    s=sheet()
    t=np.linspace(290,310,s.nx*s.ny).reshape(s.shape)
    p,_=ImplicitSheet(s,1e4).step(t,0.)
    assert t.min()<=p.min()<=p.max()<=t.max()


def test_single_cell_grid():
    s=sheet(1,1)
    t,_=ImplicitSheet(s,1).step(300,0)
    assert t[0,0]==pytest.approx(300.)


def test_reject_invalid_boundary():
    s=sheet()
    with pytest.raises(ValueError):
        ImplicitSheet(s,1,(-1,))
    with pytest.raises(ValueError):
        s.edge_patch("north",.1,.2,10)


def test_convergence_and_cumulative_balance():
    r=run()
    assert all(x["observed_order"]>1.98 for x in r["spatial"][1:])
    assert max(x["assembled_eigen_residual_max_per_s"] for x in r["spatial"])<1e-10
    assert all(.85<x["observed_order"]<1.1 for x in r["temporal"][1:])
    assert abs(r["illustrative_sheet"]["cumulative_closure_J"])<1e-6
