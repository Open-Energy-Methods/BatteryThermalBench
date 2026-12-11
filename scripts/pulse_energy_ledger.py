"""Conditional measured pulse electrical energy ledger.

Uses previously fitted parameters, no optimization, CC reads or thermal fit.
Directional pseudo-OCP work is explicitly NOT identified as heat.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from fit_pulse_ecm import curve,ocp_values
from pulse_transfer_study import soc_trace,load_pulse
from thermal_energy_kernel import rc_step


def ledger(i,v,mid,u,params,dt,start):
    i,v,mid,u=map(lambda x:np.asarray(x,dtype=float),(i,v,mid,u))
    if i.ndim!=1 or not (i.shape==v.shape==mid.shape==u.shape):
        raise ValueError("aligned one-dimensional signals required")
    if not np.isfinite(np.stack([i,v,mid,u])).all() or not 0<=start<len(i)-1:
        raise ValueError("invalid signals or window")
    r0=params["R0_mohm"]*1e-3
    r1=params["R1_mohm"]*1e-3
    a=params["a_per_sample"]
    p=params["p0_mV"]*1e-3
    bias=params["bias_mV"]*1e-3
    if not np.isfinite([r0,r1,a,p,bias,dt]).all() or not 0<a<1 or dt<=0 or r0<0 or r1<=0:
        raise ValueError("invalid fit")
    c1=(-dt/np.log(a))/r1
    keys=("observed_midpoint_excess","ohmic","polarization_dissipation",
          "polarization_storage_change","branch_reference_work",
          "voltage_bias_work","voltage_residual_work","sampling_correction")
    e={k:0. for k in keys}
    z0=None
    for k in range(len(i)-1):
        q=rc_step(i[k],p,r0,r1,c1,dt)
        if k>=start:
            if z0 is None:
                z0=p
            ohmic=i[k]**2*r0*dt
            left_pred=u[k]+r0*i[k]+p+bias
            e["observed_midpoint_excess"]+=i[k]*(v[k]-mid[k])*dt
            e["ohmic"]+=ohmic
            e["polarization_dissipation"]+=q["irreversible_J"]-ohmic
            e["polarization_storage_change"]+=q["polarization_storage_change_J"]
            e["branch_reference_work"]+=i[k]*(u[k]-mid[k])*dt
            e["voltage_bias_work"]+=i[k]*bias*dt
            e["voltage_residual_work"]+=i[k]*(v[k]-left_pred)*dt
            # Left-sampled measured work vs exact continuous RC work.
            e["sampling_correction"]+=i[k]*p*dt-(q["excess_electrical_work_J"]-ohmic)
        p=q["p_end_V"]
    elapsed=(len(i)-1-start)*dt
    closure=e["observed_midpoint_excess"]-sum(e[k] for k in keys[1:])
    if abs(closure)>1e-8*max(1.,sum(abs(x) for x in e.values())):
        raise ArithmeticError("electrical ledger fails closure")
    if not np.isclose(e["polarization_storage_change"],.5*c1*(p*p-z0*z0),rtol=1e-8,atol=1e-9):
        raise ArithmeticError("RC stored energy fails endpoint check")
    e["resistor_dissipation"]=e["ohmic"]+e["polarization_dissipation"]
    e["resistor_plus_branch_work"]=e["resistor_dissipation"]+e["branch_reference_work"]
    return {"start_index":start,"end_index_exclusive":len(i)-1,
            "elapsed_s_conditional":elapsed,"energy_J":e,
            "mean_power_W":{k:x/elapsed for k,x in e.items()},
            "closure_error_J":closure,
            "scope":"resistor dissipation model-dependent; branch work not qualified heat"}


def audit(data,fit_results):
    if fit_results["dt_s"]!=1.0:
        raise ValueError("expected corrected protocol clock")
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    result=[]
    for f in fit_results["calibration"]:
        if f["model"]!="1RC":
            continue
        if not f["converged"] or f["rank"]!=5 or any(f["active_bounds"]):
            raise ValueError("fit does not meet conditional numerical gate")
        soc=int(f["calibration_case"].split("SOC")[0])
        case,i,v=load_pulse(data,soc,8,50)
        z=soc_trace(i,soc/100,50,f["soc_convention"])
        mid=ocp_values(z,i,ch,dc,"midpoint")
        u=ocp_values(z,i,ch,dc,f["ocp_mode"])
        result.append({"case":case,"soc_convention":f["soc_convention"],
                       "ocp_mode":f["ocp_mode"],"voltage_tail_rmse_mV":f["tail_rmse_mV"],
                       **ledger(i,v,mid,u,f["params"],1.,f["train_n"])})
    if len(result)!=12:
        raise ValueError("expected all 12 one-RC scenarios")
    return {"status":"CONDITIONAL_ELECTRICAL_WORK_NOT_CALORIMETRY","cases":result}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("fit_json",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=audit(a.data,json.loads(a.fit_json.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for x in r["cases"]:
        print(json.dumps({"kind":"energy_ledger",**x},allow_nan=False))
