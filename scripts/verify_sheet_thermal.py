"""Synthetic verification and convergence; does not read experiments."""
import argparse
import json
from pathlib import Path
import numpy as np
from sheet_thermal_fvm import Sheet,ImplicitSheet


def cosine_error(n,dt,end=100.):
    # Cell averages of the exact insulated cosine eigenmode in x and y.
    s=Sheet(.195,.145,.00412,n,n,2.4e6,12.,5.)
    x=(np.arange(n)+.5)*s.dx
    y=(np.arange(n)+.5)*s.dy
    mode=np.cos(np.pi*y[:,None]/s.ly)*np.cos(np.pi*x[None,:]/s.lx)*np.sinc(1/(2*n))**2
    rate=(s.kx*(np.pi/s.lx)**2+s.ky*(np.pi/s.ly)**2)/s.volumetric_capacity
    t=300.+10*mode
    a=ImplicitSheet(s,dt)
    closure=0.
    steps=round(end/dt)
    if not np.isclose(steps*dt,end):
        raise ValueError("time step must divide end")
    for _ in range(steps):
        t,e=a.step(t,0.)
        closure=max(closure,abs(e["closure_J"]))
    exact=300.+10*mode*np.exp(-rate*end)
    return {"n":n,"dt_s":dt,"rmse_K":float(np.sqrt(np.mean((t-exact)**2))),
            "max_closure_J":closure}


def run():
    # Separate spatial convergence via discrete eigenvalue at exact time,
    # and temporal convergence against the same discrete eigenmode.
    spatial=[]
    for n in (10,20,40,80):
        s=Sheet(.195,.145,.00412,n,n,2.4e6,12.,5.)
        mode=np.cos(np.pi*(np.arange(n)[:,None]+.5)/n)*np.cos(np.pi*(np.arange(n)[None,:]+.5)/n)
        lam=(4*s.kx*np.sin(np.pi/(2*n))**2/s.dx**2+4*s.ky*np.sin(np.pi/(2*n))**2/s.dy**2)/s.volumetric_capacity
        continuum=(s.kx*(np.pi/s.lx)**2+s.ky*(np.pi/s.ly)**2)/s.volumetric_capacity
        residual=s.conduction()@mode.ravel()/s.capacity-lam*mode.ravel()
        spatial.append({"n":n,"eigenvalue_error_per_s":float(abs(lam-continuum)),
                        "assembled_eigen_residual_max_per_s":float(np.max(np.abs(residual)))})
    temporal=[]
    n=20
    s=Sheet(.195,.145,.00412,n,n,2.4e6,12.,5.)
    mode=np.cos(np.pi*(np.arange(n)[:,None]+.5)/n)*np.cos(np.pi*(np.arange(n)[None,:]+.5)/n)
    lam=(4*s.kx*np.sin(np.pi/(2*n))**2/s.dx**2+4*s.ky*np.sin(np.pi/(2*n))**2/s.dy**2)/s.volumetric_capacity
    for dt in (10.,5.,2.5,1.25):
        a=ImplicitSheet(s,dt)
        t=300+10*mode
        for _ in range(round(100/dt)):
            t,_=a.step(t,0)
        exact=300+10*mode*np.exp(-100*lam)
        temporal.append({"dt_s":dt,"rmse_K":float(np.sqrt(np.mean((t-exact)**2)))})
    for series,key in ((spatial,"eigenvalue_error_per_s"),(temporal,"rmse_K")):
        for i in range(1,len(series)):
            series[i]["observed_order"]=float(np.log2(series[i-1][key]/series[i][key]))
    # Illustrative nonuniform boundary, synthetic values only.
    s=Sheet(.195,.145,.00412,30,24,2.4e6,12.,5.)
    face=s.face_conductance(8,8)
    tab=s.edge_patch("north",.02,.065,400)+s.edge_patch("north",.13,.175,400)
    a=ImplicitSheet(s,1.,(face,tab))
    t=np.full(s.shape,295.)
    q=np.full(s.shape,6/(s.nx*s.ny))
    closure=0.
    total_source=0.
    total_losses=np.zeros(2)
    for _ in range(600):
        t,e=a.step(t,q,(295.,295.))
        closure=max(closure,abs(e["closure_J"]))
        total_source+=e["source_J"]
        total_losses+=e["reservoir_rejected_J"]
    stored=s.capacity*float(np.sum(t-295.))
    return {"status":"SYNTHETIC_NUMERICAL_VERIFICATION_ONLY","spatial":spatial,"temporal":temporal,
            "illustrative_sheet":{"mean_rise_K":float(t.mean()-295),"max_rise_K":float(t.max()-295),
                 "min_rise_K":float(t.min()-295),"spatial_span_K":float(np.ptp(t)),
                 "source_J":total_source,"reservoir_losses_J":total_losses.tolist(),"stored_J":stored,
                 "max_step_closure_J":closure,"cumulative_closure_J":float(stored-total_source+total_losses.sum()),
                 "face_G_W_per_K":float(face.sum()),"tab_G_W_per_K":float(tab.sum())}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=run()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,allow_nan=False))
