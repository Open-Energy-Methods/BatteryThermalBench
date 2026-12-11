"""Frozen pulse-derived full-profile CC diagnostic. No calibration.

Explicit endpoint holds and extrapolation masks; conditional 1 s CC clock.
Voltage and thermal scores retain separate validity masks.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
from fit_pulse_ecm import curve
from fit_pulse_thermal import temperature_trace
from thermal_energy_kernel import rc_step
from spatial_uniform_oracle import single_numeric

RATES=(2,4,6,8,10)
ANCHORS=np.array([.3,.5,.7])
DT=1.
PARAMETERS=("R0_mohm","R1_mohm","a_per_sample","bias_mV")


def load_cc(data,rate,mode):
    case=f"{rate}C/{mode}"
    folder=data/"exp"/"CC"/f"{rate}C"/mode
    e=single_numeric(folder/"Expivium.mat",2)
    raw=single_numeric(folder/"ExpIR.mat",3)
    axes=[k for k,s in enumerate(raw.shape) if s==len(e)]
    if len(axes)!=1 or not np.isfinite(raw).all() or len(e)<2:
        raise ValueError(f"{case}: invalid IR")
    if not np.isfinite(e[:,[0,3]]).all() or not np.all(np.diff(e[:,0])==1):
        raise ValueError(f"{case}: unexpected index or channel4")
    valid=np.isfinite(e[:,1:3]).all(axis=1)
    bad=np.flatnonzero(~valid)
    if len(bad) and (case not in ("2C/dch","10C/dch") or not np.array_equal(bad,[len(e)-1])):
        raise ValueError(f"{case}: unexpected electrical invalidity")
    i=e[:,2].copy()
    # Last I is not needed for propagation to the last frame. Retain
    # a finite placeholder for vector operations; never score its voltage.
    if len(bad):
        i[-1]=i[-2]
    sign=1 if mode=="ch" else -1
    if np.median(i[:-1])*sign<=0:
        raise ValueError(f"{case}: current convention mismatch")
    ir=np.moveaxis(raw,axes[0],-1)
    return {"case":case,"mode":mode,"rate":rate,"current":i,
            "voltage":e[:,1],"electrical_valid":valid,
            "ambient_proxy":e[:,3]+273.15,
            "temperature":ir.mean(axis=(0,1))+273.15,
            "terminal_electrical_invalid":bool(len(bad))}


def reconstruct_soc(i,mode,dt=DT):
    if mode not in ("ch","dch") or dt<=0 or not np.isfinite(i).all():
        raise ValueError("invalid SOC inputs")
    return (0. if mode=="ch" else 1.)+np.r_[0.,np.cumsum(i[:-1])*dt/(9.*3600.)]


def parameter_trace(z,rows,policy):
    if policy not in ("fixed_50SOC","interpolated_endpoint_hold"):
        raise ValueError("unknown electrical policy")
    table=np.array([[r[k] for k in PARAMETERS] for r in rows],dtype=float)
    if table.shape!=(3,4) or not np.isfinite(table).all():
        raise ValueError("invalid parameter table")
    # Interpolate resistances and physical tau rather than sample decay.
    table[:,2]=-DT/np.log(table[:,2])
    if policy=="fixed_50SOC":
        return np.tile(table[1],(len(z),1))
    return np.column_stack([np.interp(z,ANCHORS,table[:,j]) for j in range(4)])


def ocp_trace(z,i,ch,dc,mode):
    if mode not in ("midpoint","directional"):
        raise ValueError("unknown OCP")
    # Explicit nearest endpoint extension. Count these samples separately.
    u_ch=np.interp(z,*ch)
    u_dc=np.interp(z,*dc)
    mid=(u_ch+u_dc)/2
    branch=np.where(i>0,u_ch,np.where(i<0,u_dc,mid))
    extension=(z<max(ch[0][0],dc[0][0]))|(z>min(ch[0][-1],dc[0][-1]))
    return mid,mid if mode=="midpoint" else branch,extension


def electrical_prediction(i,z,rows,policy,ch,dc,mode,include_branch):
    mid,u,ext=ocp_trace(z,i,ch,dc,mode)
    values=parameter_trace(z,rows,policy)
    r0,r1,tau,bias=values.T
    r0,r1,bias=r0*1e-3,r1*1e-3,bias*1e-3
    c=tau/r1
    if np.any(r0<0) or np.any(r1<=0) or np.any(c<=0):
        raise ValueError("invalid interpolated electrical params")
    p=0.
    v=np.empty(len(i))
    q=np.empty(len(i)-1)
    jump=0.
    absolute_jump=0.
    for k in range(len(i)):
        v[k]=u[k]+r0[k]*i[k]+p+bias[k]
        if k==len(i)-1:
            break
        step=rc_step(i[k],p,r0[k],r1[k],c[k],DT)
        q[k]=step["irreversible_J"]/DT
        if include_branch:
            q[k]+=i[k]*(u[k]-mid[k])
        p=step["p_end_V"]
        # Voltage continuity is a modeling choice. Changing capacitance
        # changes stored energy; report, never silently count as heat.
        change=.5*(c[k+1]-c[k])*p*p
        jump+=change
        absolute_jump+=abs(change)
    return v,q,ext,{"net_RC_parameter_storage_jump_J":float(jump),
                    "absolute_RC_parameter_storage_jump_J":float(absolute_jump)}


def metrics(pred,obs,mask):
    if not (pred.shape==obs.shape==mask.shape):
        raise ValueError("metric shape mismatch")
    if not np.any(mask):
        return {"n":0,"rmse":None,"bias":None,"max_abs":None}
    err=pred[mask]-obs[mask]
    if not np.isfinite(err).all():
        raise ValueError("nonfinite scored residual")
    return {"n":int(len(err)),"rmse":float(np.sqrt(np.mean(err*err))),
            "bias":float(err.mean()),"max_abs":float(np.abs(err).max())}


def audit(data,efit,tfit):
    if efit["dt_s"]!=1. or tfit["dt_s"]!=1.:
        raise ValueError("unexpected source fit clock")
    fits={}
    for f in efit["calibration"]:
        if f["model"]=="1RC" and f["soc_convention"]=="initial_nominal":
            if not f["converged"] or f["rank"]!=5 or any(f["active_bounds"]):
                raise ValueError("electrical gate")
            fits[f["calibration_case"],f["ocp_mode"]]=f
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    results=[]
    for rate in RATES:
        for direction in ("ch","dch"):
            t=load_cc(data,rate,direction)
            i=t["current"]
            z=reconstruct_soc(i,direction)
            all_t=np.arange(len(i))>0
            anchor=(z>=ANCHORS[0])&(z<=ANCHORS[-1])
            soc_physical=(z>=0)&(z<=1)
            for policy in ("fixed_50SOC","interpolated_endpoint_hold"):
                for h in tfit["scenarios"]:
                    if not h["converged"] or h["rank"]!=2 or any(h["active_bounds"]):
                        raise ValueError("thermal gate")
                    source=h["heat_scenario"]
                    if source not in ("midpoint_resistors","directional_resistors","directional_plus_branch"):
                        raise ValueError("unknown heat source")
                    mode="midpoint" if source=="midpoint_resistors" else "directional"
                    selected=[fits[f"{soc}SOC/8C50s",mode] for soc in (30,50,70)]
                    # Actual observed pulse SOC coverage is a disjoint union.
                    support=np.zeros(len(z),dtype=bool)
                    for f in selected:
                        lo,hi=f["soc_range"]
                        support|=(z>=lo)&(z<=hi)
                    v,q,ext,energy=electrical_prediction(i,z,[f["params"] for f in selected],
                          policy,ch,dc,mode,source=="directional_plus_branch")
                    ambient=h["ambient_scenario"]
                    if ambient=="channel4_proxy":
                        ta=t["ambient_proxy"][:-1]
                    elif ambient=="fixed_21p7_C":
                        ta=np.full(len(q),294.85)
                    else:
                        raise ValueError("unknown ambient")
                    pred=temperature_trace(q,i[:-1],ta,t["temperature"][0],
                          h["capacity_J_per_K"],h["conductance_W_per_K"],h["entropy_V_per_K"],DT)
                    valid=t["electrical_valid"]
                    obs=t["temperature"]
                    results.append({"case":t["case"],"policy":policy,"heat_scenario":source,
                        "ambient_scenario":ambient,"entropy_V_per_K":h["entropy_V_per_K"],
                        "n_frames":len(i),"duration_s_assumed":float((len(i)-1)*DT),
                        "soc_range":[float(z.min()),float(z.max())],
                        "fraction_outside_nominal_anchors":float(np.mean(~anchor)),
                        "fraction_outside_observed_pulse_soc_union":float(np.mean(~support)),
                        "fraction_outside_physical_soc":float(np.mean(~soc_physical)),
                        "fraction_ocp_endpoint_extension":float(np.mean(ext)),
                        "terminal_electrical_invalid":t["terminal_electrical_invalid"],
                        "voltage_full_mV":metrics(1000*v,1000*t["voltage"],valid),
                        "voltage_anchor_range_mV":metrics(1000*v,1000*t["voltage"],valid&anchor),
                        "voltage_observed_pulse_soc_union_mV":metrics(1000*v,1000*t["voltage"],valid&support),
                        "voltage_physical_soc_mV":metrics(1000*v,1000*t["voltage"],valid&soc_physical),
                        "thermal_full_C":metrics(pred,obs,all_t),
                        "thermal_anchor_range_C":metrics(pred,obs,all_t&anchor),
                        "thermal_observed_pulse_soc_union_C":metrics(pred,obs,all_t&support),
                        "thermal_physical_soc_C":metrics(pred,obs,all_t&soc_physical),
                        "peak_mean_temperature_error_C":float(pred.max()-obs.max()),
                        "final_mean_temperature_error_C":float(pred[-1]-obs[-1]),
                        "measured_mean_rise_C":float(obs[-1]-obs[0]),
                        "predicted_mean_rise_C":float(pred[-1]-pred[0]),
                        **energy})
    if len(results)!=360:
        raise ValueError("expected 360 CC scenario predictions")
    return {"status":"FROZEN_CC_DIAGNOSTIC_NOT_QUALIFIED_FULL_ENVELOPE",
            "dt_s_assumed":DT,"cases":results,
            "note":"No fits; CC timing, initial SOC and ambient proxy conditional; endpoint holds explicitly flagged."}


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
    for x in r["cases"]:
        print(json.dumps({"kind":"cc_prediction",**x},allow_nan=False))
