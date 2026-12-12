"""Frozen 8C electro-thermal parameter transfer to 2C/4C pulse records.

Only measured target inputs and initial IR temperature initialize the
prediction. No optimization, no target voltage, no CC access.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
from fit_pulse_ecm import curve, ocp_values
from pulse_transfer_study import soc_trace
from spatial_uniform_oracle import single_numeric
from fit_pulse_thermal import source_trace, temperature_trace, HEAT_MODES, AMBIENT_MODES, ENTROPY_SCENARIOS


def load_target(data,soc,rate):
    case=f"{soc}SOC/{rate}C100s"
    folder=data/"exp"/"pulse"/case
    e=single_numeric(folder/"Expivium.mat",2)
    raw=single_numeric(folder/"ExpIR.mat",3)
    axes=[k for k,s in enumerate(raw.shape) if s==len(e)]
    if len(axes)!=1 or not np.isfinite(raw).all() or not np.isfinite(e).all():
        raise ValueError(f"{case}: unqualified target arrays")
    if len(e)<501 or not np.all(np.diff(e[:,0])==1):
        raise ValueError(f"{case}: unexpected sampling")
    ir=np.moveaxis(raw,axes[0],-1)
    y=ir.mean(axis=(0,1))+273.15
    trim=ir[3:-3,3:-3,:].mean(axis=(0,1))+273.15
    return {"case":case,"soc":soc,"rate":rate,"current":e[:,2],
            "channel4":e[:,3]+273.15,"temperature":y,
            "roi_trim_max_mean_change_C":float(np.max(np.abs(trim-y)))}


def predict_frozen(target,heat_scenario,ambient_scenario,entropy,capacity,conductance,params,ch,dc):
    i=target["current"]
    z=soc_trace(i,target["soc"]/100,100,"initial_nominal")
    mid=ocp_values(z,i,ch,dc,"midpoint")
    if heat_scenario=="midpoint_resistors":
        branch=mid
        mode="midpoint"
    elif heat_scenario in ("directional_resistors","directional_plus_branch"):
        branch=ocp_values(z,i,ch,dc,"directional")
        mode="directional"
    else:
        raise ValueError("unrecognized heat scenario")
    # Same state initialization rule as prior cross-rate electrical study.
    p={**params[mode],"p0_mV":0.}
    q=source_trace(i,mid,branch,p,heat_scenario=="directional_plus_branch")
    if ambient_scenario=="channel4_proxy":
        ambient=target["channel4"][:-1]
    elif ambient_scenario=="fixed_21p7_C":
        ambient=np.full(len(q),294.85)
    else:
        raise ValueError("unrecognized ambient scenario")
    y=temperature_trace(q,i[:-1],ambient,target["temperature"][0],
                        capacity,conductance,entropy)
    return y,ambient,q


def score(pred,observed,burn_in=500):
    p,o=(np.asarray(x,dtype=float) for x in (pred,observed))
    if p.ndim!=1 or p.shape!=o.shape or len(p)<=burn_in or burn_in<1:
        raise ValueError("invalid score arrays")
    if not np.isfinite(np.stack([p,o])).all():
        raise ValueError("nonfinite score")
    def metrics(x):
        return {"rmse_C":float(np.sqrt(np.mean(x*x))),
                "bias_C":float(np.mean(x)),"mae_C":float(np.mean(np.abs(x))),
                "max_abs_C":float(np.max(np.abs(x)))}
    return {"n":len(p),"burn_in_samples":burn_in,
            "full_excluding_initial":metrics(p[1:]-o[1:]),
            "after_burn_in":metrics(p[burn_in:]-o[burn_in:]),
            "observed_peak_rise_C":float(np.max(o)-o[0]),
            "predicted_peak_rise_C":float(np.max(p)-p[0]),
            "peak_error_C":float(np.max(p)-np.max(o)),
            "final_error_C":float(p[-1]-o[-1])}


def audit(data,efit,tfit):
    if efit["dt_s"]!=1. or tfit["dt_s"]!=1.:
        raise ValueError("expected corrected clock")
    fits={}
    for f in efit["calibration"]:
        if f["model"]=="1RC" and f["soc_convention"]=="initial_nominal":
            if not f["converged"] or f["rank"]!=5 or any(f["active_bounds"]):
                raise ValueError("electrical numerical gate failed")
            fits[f["calibration_case"],f["ocp_mode"]]=f["params"]
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    targets=[load_target(data,soc,rate) for soc in (30,50,70) for rate in (2,4)]
    results=[]
    summaries=[]
    expected={(h,a,s) for h in HEAT_MODES for a in AMBIENT_MODES for s in ENTROPY_SCENARIOS}
    actual={(f["heat_scenario"],f["ambient_scenario"],f["entropy_V_per_K"]) for f in tfit["scenarios"]}
    if actual!=expected or len(tfit["scenarios"])!=len(expected):
        raise ValueError("incomplete or duplicate thermal scenarios")
    for f in tfit["scenarios"]:
        if not f["converged"] or f["rank"]!=2 or any(f["active_bounds"]):
            raise ValueError("thermal numerical gate failed")
        h,a,s=f["heat_scenario"],f["ambient_scenario"],f["entropy_V_per_K"]
        c,g=f["capacity_J_per_K"],f["conductance_W_per_K"]
        group={"heat_scenario":h,"ambient_scenario":a,"entropy_V_per_K":s,
               "capacity_J_per_K":c,"conductance_W_per_K":g}
        errors={2:[],4:[]}
        case_scores=[]
        for t in targets:
            key=f'{t["soc"]}SOC/8C50s'
            params={m:fits[key,m] for m in ("midpoint","directional")}
            pred,ambient,q=predict_frozen(t,h,a,s,c,g,params,ch,dc)
            obs=t["temperature"]
            scored=score(pred,obs)
            errors[t["rate"]].append(pred[500:]-obs[500:])
            rec={**group,"case":t["case"],"target_rate":t["rate"],**scored,
                 "mean_input_resistor_branch_W":float(q.mean()),
                 "roi_trim_max_mean_change_C":t["roi_trim_max_mean_change_C"],
                 "ambient_mean_C":float(ambient.mean()-273.15)}
            results.append(rec)
            case_scores.append(scored["after_burn_in"]["rmse_C"])
        summaries.append({**group,"calibration_8C_tail_rmse_C":f["pooled_tail_rmse_C"],
                          "pooled_2C_after_burn_in_rmse_C":float(np.sqrt(np.mean(np.concatenate(errors[2])**2))),
                          "pooled_4C_after_burn_in_rmse_C":float(np.sqrt(np.mean(np.concatenate(errors[4])**2))),
                          "case_rmse_range_C":[min(case_scores),max(case_scores)]})
    if len(results)!=108:
        raise ValueError("expected 108 frozen transfers")
    return {"status":"CONDITIONAL_CROSS_PROTOCOL_THERMAL_PREDICTION",
            "dt_s":1.,"scenarios":summaries,"cases":results,
            "scope":"No target fitting; measured initial raw IR mean; unverified channel4 proxy where specified; constant current records unread."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("electrical_json",type=Path)
    p.add_argument("thermal_json",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=audit(a.data,json.loads(a.electrical_json.read_text()),json.loads(a.thermal_json.read_text()))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for x in r["scenarios"]:
        print(json.dumps({"kind":"thermal_transfer_summary",**x},allow_nan=False))
    for x in r["cases"]:
        print(json.dumps({"kind":"thermal_transfer_case",**x},allow_nan=False))
