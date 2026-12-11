"""Corrected-clock pulse calibration/transfer study. No CC reads.

Fit only 8C; use 2C/4C as frozen diagnostic transfer inputs, without fitting
or using their measured voltage for initialization. No model selection here.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from fit_pulse_ecm import curve,ocp_values,fit_case,response
from spatial_uniform_oracle import single_numeric

DT=1.0
Q_AH=9.0
PARAM_NAMES={False:("R0_mohm","bias_mV"),
             True:("R0_mohm","R1_mohm","a_per_sample","p0_mV","bias_mV")}


def soc_trace(i, nominal, period, convention):
    i=np.asarray(i,dtype=float)
    if i.ndim!=1 or not np.isfinite(i).all() or len(i)<period+1 or period<2:
        raise ValueError("invalid current or incomplete first period")
    delta=np.r_[0,np.cumsum(i[:-1])*DT/(Q_AH*3600)]
    if convention=="initial_nominal":
        offset=0.
    elif convention=="first_period_centered":
        offset=.5*(delta[:period+1].min()+delta[:period+1].max())
    else:
        raise ValueError("unknown initial SOC convention")
    return nominal+delta-offset


def metrics(err, period):
    err=np.asarray(err,dtype=float)
    start=5*period
    if len(err)<=start:
        raise ValueError("record too short for fixed burn-in")
    return {"full_rmse_mV":float(np.sqrt(np.mean(err**2))),
            "after_five_periods_rmse_mV":float(np.sqrt(np.mean(err[start:]**2))),
            "after_five_periods_bias_mV":float(np.mean(err[start:])),
            "n":len(err),"burn_in_samples":start}


def load_pulse(data,soc,rate,period):
    case=f"{soc}SOC/{rate}C{period}s"
    e=single_numeric(data/"exp/pulse"/case/"Expivium.mat",2)
    if not np.isfinite(e).all() or not np.all(np.diff(e[:,0])==1):
        raise ValueError("unqualified pulse")
    return case,e[:,2],e[:,1]


def transfer_prediction(i,u,fit,rc):
    p=[fit["params"][name] for name in PARAM_NAMES[rc]]
    if rc:
        p[3]=0. # no measured target voltage used to initialize
    return response(i,u,p,rc)


def audit(data):
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    cal,diagnostics=[],[]
    for soc in (30,50,70):
        case,i,v=load_pulse(data,soc,8,50)
        targets=[(rate,period,*load_pulse(data,soc,rate,period))
                 for rate,period in ((2,100),(4,100))]
        for convention in ("initial_nominal","first_period_centered"):
            z=soc_trace(i,soc/100,50,convention)
            for ocp in ("midpoint","directional"):
                u=ocp_values(z,i,ch,dc,ocp)
                for rc in (False,True):
                    f=fit_case(i,v,u,rc)
                    common={"calibration_case":case,"soc_convention":convention,
                            "ocp_mode":ocp,"model":f["model"]}
                    cal.append({**common,"soc_range":[float(z.min()),float(z.max())],**f})
                    for rate,period,target,ti,tv in targets:
                        tz=soc_trace(ti,soc/100,period,convention)
                        tu=ocp_values(tz,ti,ch,dc,ocp)
                        pred=transfer_prediction(ti,tu,f,rc)
                        diagnostics.append({**common,"target_case":target,
                            "target_c_rate":rate,"soc_range":[float(tz.min()),float(tz.max())],
                            **metrics(1000*(pred-tv),period)})
    return {"status":"CONDITIONAL_DIAGNOSTIC_NOT_CC_VALIDATION",
            "dt_s":DT,"dt_status":"protocol inferred; paper full periods",
            "calibration":cal,"transfer":diagnostics,
            "note":"No target voltage in estimation/initialization. Diagnostic results must not be used for tuning without relabeling these records."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=audit(a.data)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for x in r["calibration"]:
        print(json.dumps({"kind":"calibration",**x},allow_nan=False))
    for x in r["transfer"]:
        print(json.dumps({"kind":"transfer",**x},allow_nan=False))
