"""Conditional pulse-only ECM identification. No CC reads or thermal fit."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.signal import lfilter
from openpyxl import load_workbook
from spatial_uniform_oracle import single_numeric


def curve(path):
    book=load_workbook(path,read_only=True,data_only=True)
    try:
        pairs=[]
        for row in book.active.iter_rows(values_only=True):
            if all(x is None for x in row):
                continue
            if len(row)!=2 or not all(isinstance(x,(int,float)) for x in row):
                raise ValueError(f"unqualified row in {path}")
            pairs.append(row)
    finally:
        book.close()
    x,v=np.array(pairs,dtype=float).T
    if not np.isfinite([x,v]).all() or not np.all(np.diff(x)<0):
        raise ValueError("unexpected source curve")
    return 1-x,v


def ocp_values(z, i, charge, discharge, mode):
    vals=[]
    for x,v in (charge,discharge):
        if z.min()<x[0] or z.max()>x[-1]:
            raise ValueError("SOC outside shared OCP domain")
        vals.append(np.interp(z,x,v))
    ch,dc=vals
    if mode=="midpoint":
        return (ch+dc)/2
    if mode=="directional":
        return np.where(i>0,ch,np.where(i<0,dc,(ch+dc)/2))
    raise ValueError("unknown mode")


def response(i,u,p,rc):
    if not rc:
        return u+(p[0]*i+p[1])/1000
    r0,r1,a,p0,bias=p
    pol=np.r_[p0,lfilter([r1*(1-a)],[1,-a],i[:-1],zi=[a*p0])[0]]
    return u+(r0*i+pol+bias)/1000


def fit_case(i,v,u,rc):
    # Fit first 80%; final contiguous 20% is a within-run diagnostic,
    # with state propagated without reset. Not independent-cell validation.
    n=int(.8*len(i))
    if n<20:
        raise ValueError("too few samples")
    if rc:
        x0=[.5,.3,.85,0,0]
        lo=[0,1e-6,.001,-200,-100]
        hi=[5,5,.9999,200,100]
        names=["R0_mohm","R1_mohm","a_per_sample","p0_mV","bias_mV"]
    else:
        x0=[.8,0]
        lo=[0,-100]
        hi=[5,100]
        names=["R0_mohm","bias_mV"]
    def residual(p):
        return 1000*(response(i[:n],u[:n],p,rc)-v[:n])
    fits=[]
    for a0 in ([.2,.7,.95,.99] if rc else [None]):
        start=x0.copy()
        if rc:
            start[2]=a0
        fits.append(least_squares(residual,start,bounds=(lo,hi),x_scale="jac",max_nfev=500))
    f=min(fits,key=lambda r:r.cost)
    err=1000*(response(i,u,f.x,rc)-v)
    j=f.jac
    scale=np.linalg.norm(j,axis=0)
    sj=np.linalg.svd(j/np.where(scale>0,scale,1),compute_uv=False)
    rank=int(np.linalg.matrix_rank(j))
    # Approximate conditional cluster sandwich SE. Adjacent pulse pairs
    # are correlated; use fixed contiguous 100-sample blocks.
    blocks=[j[k:k+100].T@f.fun[k:k+100] for k in range(0,n,100)]
    se=None
    if rank==len(f.x) and not np.any(f.active_mask) and len(blocks)>len(f.x):
        bread=np.linalg.pinv(j.T@j)
        scores=np.array(blocks)
        cov=bread@(scores.T@scores)@bread
        cov*=len(blocks)/(len(blocks)-1)*(n-1)/(n-len(f.x))
        se=dict(zip(names,np.sqrt(np.maximum(np.diag(cov),0)).tolist()))
    return {"model":"1RC" if rc else "Rint","params":dict(zip(names,f.x.tolist())),
            "conditional_cluster_se":se,"scaled_jacobian_singular_values":sj.tolist(),
            "rank":rank,"active_bounds":f.active_mask.tolist(),"converged":bool(f.success),
            "train_n":n,"tail_n":len(i)-n,
            "train_rmse_mV":float(np.sqrt(np.mean(err[:n]**2))),
            "tail_rmse_mV":float(np.sqrt(np.mean(err[n:]**2))),
            "multistart_cost_range":[float(min(r.cost for r in fits)),float(max(r.cost for r in fits))]}


def audit(data):
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    results=[]
    for soc in (30,50,70):
        case=f"{soc}SOC/8C50s"
        e=single_numeric(data/"exp/pulse"/case/"Expivium.mat",2)
        if not np.isfinite(e).all() or not np.all(np.diff(e[:,0])==1):
            raise ValueError("unqualified signals")
        i,v=e[:,2],e[:,1]
        z=soc/100+np.r_[0,np.cumsum(i[:-1])*1/(9*3600)]
        for mode in ("midpoint","directional"):
            u=ocp_values(z,i,ch,dc,mode)
            for rc in (False,True):
                results.append({"case":case,"ocp_mode":mode,
                                "soc_range":[float(z.min()),float(z.max())],
                                **fit_case(i,v,u,rc)})
    return {"qualification":"CONDITIONAL_PULSE_FIT_NOT_VALIDATED",
            "assumptions":["z=1-source_coordinate","pulse dt=1 s inferred from full period / two half cycles",
            "nominal initial SOC and capacity","left-held current",
            "no temperature correction","common fitted voltage bias",
            "directional pseudo-OCP switches immediately; not physical hysteresis dynamics"],
            "results":results}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=audit(a.data)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for x in r["results"]:
        print(json.dumps(x,allow_nan=False))
