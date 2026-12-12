"""Conditional common lumped thermal fit to measured 8C IR mean histories.

No CC or lower-rate traces read. No claim of qualified entropy or ambient.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
from scipy.linalg import solve_banded
from scipy.optimize import least_squares
from fit_pulse_ecm import curve, ocp_values
from pulse_transfer_study import soc_trace
from spatial_uniform_oracle import single_numeric
from thermal_energy_kernel import rc_step

HEAT_MODES = ("midpoint_resistors", "directional_resistors", "directional_plus_branch")
AMBIENT_MODES = ("channel4_proxy", "fixed_21p7_C")
ENTROPY_SCENARIOS = (-0.0003, 0.0, 0.0003)
BOUNDS = ([20., 0.02], [2000., 10.])


def temperature_trace(q, current, ambient, t0, capacity, conductance, entropy, dt=1.):
    """Exact left-held interval solution of C*T'=q+G*Ta-(G-I*s)*T.

    q is the mean resistor/branch source over each interval; electrical
    heat subinterval shape is not resolved. All temperatures Kelvin.
    """
    q, i, ta = (np.asarray(x, dtype=float) for x in (q,current,ambient))
    if q.ndim != 1 or len(q)==0 or not (q.shape==i.shape==ta.shape):
        raise ValueError("aligned interval arrays required")
    if not np.isfinite(np.stack([q,i,ta])).all() or np.any(ta<=0):
        raise ValueError("invalid forcing")
    if not np.isfinite([t0,capacity,conductance,entropy,dt]).all() or min(t0,capacity,dt)<=0 or conductance<0:
        raise ValueError("invalid thermal parameters")
    x=(conductance-i*entropy)*dt/capacity
    if np.max(np.abs(x))>100:
        raise ValueError("ill-conditioned thermal step")
    a=np.exp(-x)
    phi=np.ones_like(x)
    np.divide(-np.expm1(-x),x,out=phi,where=x!=0)
    b=(q+conductance*ta)*dt/capacity*phi
    # Lower bidiagonal recurrence T[k+1]-a[k]*T[k]=b[k].
    band=np.zeros((2,len(q)+1))
    band[0]=1.
    band[1,:-1]=-a
    t=solve_banded((1,0),band,np.r_[t0,b],check_finite=True)
    if not np.isfinite(t).all() or np.any(t<=0):
        raise ValueError("invalid predicted absolute temperature")
    return t


def source_trace(i, mid, branch, params, include_branch, dt=1.):
    """Conditional source, excludes bias and residual work."""
    i,mid,branch=(np.asarray(x,dtype=float) for x in (i,mid,branch))
    if i.ndim!=1 or len(i)<2 or not (i.shape==mid.shape==branch.shape):
        raise ValueError("aligned sample arrays required")
    if not np.isfinite(np.stack([i,mid,branch])).all():
        raise ValueError("invalid source input")
    r0=params["R0_mohm"]*1e-3
    r1=params["R1_mohm"]*1e-3
    a=params["a_per_sample"]
    p=params["p0_mV"]*1e-3
    if not 0<a<1 or r1<=0 or dt<=0:
        raise ValueError("invalid electrical fit")
    c1=(-dt/np.log(a))/r1
    heat=np.empty(len(i)-1)
    for k in range(len(heat)):
        step=rc_step(i[k],p,r0,r1,c1,dt)
        heat[k]=step["irreversible_J"]/dt
        p=step["p_end_V"]
    if include_branch:
        heat+=i[:-1]*(branch[:-1]-mid[:-1])
    return heat


def load_measurement(data,soc):
    case=f"{soc}SOC/8C50s"
    folder=data/"exp"/"pulse"/case
    e=single_numeric(folder/"Expivium.mat",2)
    raw=single_numeric(folder/"ExpIR.mat",3)
    axes=[k for k,s in enumerate(raw.shape) if s==len(e)]
    if len(axes)!=1 or not np.isfinite(raw).all() or not np.isfinite(e).all():
        raise ValueError("unqualified pulse measurement")
    if not np.all(np.diff(e[:,0])==1):
        raise ValueError("unexpected sample spacing")
    ir=np.moveaxis(raw,axes[0],-1)
    y=ir.mean(axis=(0,1))+273.15
    trim=ir[3:-3,3:-3,:].mean(axis=(0,1))+273.15
    return {"case":case,"current":e[:,2],"channel4":e[:,3]+273.15,"temperature":y,
            "trim_delta_max_C":float(np.max(np.abs(trim-y)))}


def fit_shared(records,entropy):
    """Shared C and G, fit first 80%, score remaining contiguous tail.

    Initial IR mean is the only measured temperature used as a model
    initial state. No resetting at the train/tail boundary.
    """
    if not records:
        raise ValueError("no records")
    def predict(r,p,n=None):
        n=len(r["temperature"]) if n is None else n
        return temperature_trace(r["heat"][:n-1],r["current"][:n-1],r["ambient"][:n-1],
                                 r["temperature"][0],*np.exp(p),entropy)
    ns=[int(.8*len(r["temperature"])) for r in records]
    if min(ns)<5 or any(n>=len(r["temperature"]) for n,r in zip(ns,records)):
        raise ValueError("insufficient train/tail samples")
    def residual(p):
        return np.concatenate([predict(r,p,n)[1:]-r["temperature"][1:n]
                               for r,n in zip(records,ns)])
    low,high=map(np.log,BOUNDS)
    fits=[least_squares(residual,np.log(x),bounds=(low,high),
                       x_scale="jac",max_nfev=300)
          for x in ([150.,.5],[350.,1.5],[700.,3.])]
    f=min(fits,key=lambda r:r.cost)
    c,g=np.exp(f.x)
    all_err=[]
    details=[]
    for r,n in zip(records,ns):
        err=predict(r,f.x)-r["temperature"]
        all_err.append(err[n:])
        details.append({"case":r["case"],"train_n_excluding_initial":n-1,
                        "tail_n":len(err)-n,
                        "train_rmse_C":float(np.sqrt(np.mean(err[1:n]**2))),
                        "tail_rmse_C":float(np.sqrt(np.mean(err[n:]**2))),
                        "tail_bias_C":float(np.mean(err[n:])),
                        "tail_max_abs_C":float(np.max(np.abs(err[n:]))),
                        "input_heat_mean_W":float(np.mean(r["heat"])),
                        "roi_trim_max_mean_change_C":r.get("trim_delta_max_C")})
    j=f.jac
    sj=np.linalg.svd(j,compute_uv=False)
    rank=int(np.linalg.matrix_rank(j))
    # Conditional cluster sandwich; blocks do not cross independent runs.
    scores=[]
    start=0
    for n in ns:
        for k in range(start,start+n-1,100):
            stop=min(k+100,start+n-1)
            scores.append(j[k:stop].T@f.fun[k:stop])
        start+=n-1
    se=None
    if rank==2 and not np.any(f.active_mask) and len(scores)>2:
        bread=np.linalg.pinv(j.T@j)
        score=np.array(scores)
        cov=bread@(score.T@score)@bread
        cov*=len(scores)/(len(scores)-1)*(len(f.fun)-1)/(len(f.fun)-2)
        se=(np.sqrt(np.maximum(np.diag(cov),0))*[c,g]).tolist()
    return {"capacity_J_per_K":float(c),"conductance_W_per_K":float(g),
            "thermal_tau_s":float(c/g),
            "conditional_cluster_se_Cth_G":se,"rank":rank,
            "log_parameter_jacobian_singular_values":sj.tolist(),
            "active_bounds":f.active_mask.tolist(),"converged":bool(f.success),
            "multistart_cost_range":[float(min(r.cost for r in fits)),float(max(r.cost for r in fits))],
            "pooled_train_rmse_C":float(np.sqrt(np.mean(f.fun**2))),
            "pooled_tail_rmse_C":float(np.sqrt(np.mean(np.concatenate(all_err)**2))),
            "cases":details}


def audit(data,fit_results):
    if fit_results["dt_s"]!=1.:
        raise ValueError("expected corrected pulse clock")
    fits={}
    for f in fit_results["calibration"]:
        if f["model"]=="1RC" and f["soc_convention"]=="initial_nominal":
            if not f["converged"] or f["rank"]!=5 or any(f["active_bounds"]):
                raise ValueError("unqualified conditional ECM fit")
            fits[f["calibration_case"],f["ocp_mode"]]=f["params"]
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    records=[]
    for soc in (30,50,70):
        r=load_measurement(data,soc)
        i=r["current"]
        z=soc_trace(i,soc/100,50,"initial_nominal")
        mid=ocp_values(z,i,ch,dc,"midpoint")
        branch=ocp_values(z,i,ch,dc,"directional")
        p=fits[r["case"],"directional"]
        r["sources"]={
            "midpoint_resistors":source_trace(i,mid,mid,fits[r["case"],"midpoint"],False),
            "directional_resistors":source_trace(i,mid,branch,p,False),
            "directional_plus_branch":source_trace(i,mid,branch,p,True)}
        records.append(r)
    results=[]
    for heat in HEAT_MODES:
        for ambient in AMBIENT_MODES:
            rec=[{**r,"heat":r["sources"][heat],
                  "ambient":r["channel4"][:-1] if ambient=="channel4_proxy"
                  else np.full(len(r["current"])-1,294.85)} for r in records]
            for entropy in ENTROPY_SCENARIOS:
                results.append({"heat_scenario":heat,"ambient_scenario":ambient,
                                "entropy_V_per_K":entropy,**fit_shared(rec,entropy)})
    return {"status":"CONDITIONAL_THERMAL_FIT_NOT_PHYSICAL_QUALIFICATION",
            "dt_s":1.,"scenarios":results,
            "note":"No CC access; raw unmasked IR mean; common effective C and G; scenarios not probability bounds."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("fit_json",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=audit(a.data,json.loads(a.fit_json.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for x in r["scenarios"]:
        print(json.dumps({"kind":"conditional_thermal_fit",**x},allow_nan=False))
