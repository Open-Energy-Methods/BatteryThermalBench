"""Frozen spatial scenario comparison on 8C pulse IR fields.

Geometry registration, conductivities, source distribution and tab boundary
are hypotheses, not identified parameters. No optimizer or CC read.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from spatial_uniform_oracle import single_numeric
from fit_pulse_ecm import curve,ocp_values
from pulse_transfer_study import soc_trace
from fit_pulse_thermal import source_trace
from sheet_thermal_fvm import Sheet,ImplicitSheet
from ir_observation import registrations,observe,preprocess,anchor_locations,compare

LX=.145
LY=.195
THICK=.00412
K_VALUES=(26.,200.)
EDGE_FRACTIONS=(0.,.25,.5)
STRIDE=25


def fields(q,ambient,t0,capacity,g,k,fraction,indices,source_fields=None):
    s=Sheet(LX,LY,THICK,24,32,capacity/(LX*LY*THICK),k,k)
    face=s.face_conductance((1-fraction)*g/(2*LX*LY),(1-fraction)*g/(2*LX*LY))
    patch=s.edge_patch("north",.12*LX,.36*LX,1.)+s.edge_patch("north",.64*LX,.88*LX,1.)
    patch*=fraction*g/patch.sum()
    if not np.isclose(face.sum()+patch.sum(),g):
        raise ArithmeticError("conductance partition failed")
    a=ImplicitSheet(s,1.,(face,patch))
    t=np.full(s.shape,t0)
    requested=set(map(int,indices))
    out=[t.copy()] if 0 in requested else []
    closure=0.
    net=0.
    if source_fields is not None:
        source_fields=np.asarray(source_fields,dtype=float)
        if source_fields.shape!=(len(q),*s.shape) or not np.isfinite(source_fields).all() or not np.allclose(source_fields.sum(axis=(1,2)),q,rtol=1e-10,atol=1e-10):
            raise ValueError('distributed source must conserve interval power')
    for j,p in enumerate(q):
        power=p/(s.nx*s.ny) if source_fields is None else source_fields[j]
        t,e=a.step(t,power,(ambient[j],ambient[j]))
        closure=max(closure,abs(e["closure_J"]))
        net+=e["closure_J"]
        if j+1 in requested:
            out.append(t.copy())
    if len(out)!=len(indices):
        raise ValueError("invalid frame indices")
    return np.array(out),{"max_step_closure_J":closure,"cumulative_closure_J":net,
                          "face_G_W_per_K":float(face.sum()),"edge_G_W_per_K":float(patch.sum())}


def load(data,soc):
    case=f"{soc}SOC/8C50s"
    folder=data/"exp"/"pulse"/case
    e=single_numeric(folder/"Expivium.mat",2)
    raw=single_numeric(folder/"ExpIR.mat",3)
    axes=[a for a,n in enumerate(raw.shape) if n==len(e)]
    if len(axes)!=1 or not np.isfinite(e).all() or not np.isfinite(raw).all() or not np.all(np.diff(e[:,0])==1):
        raise ValueError("unqualified input arrays")
    ir=np.moveaxis(raw,axes[0],0)
    if ir.shape[1:] not in ((95,71),(71,95)):
        raise ValueError("unexpected IR shape")
    return case,e,ir


def audit(data,efit,tfit):
    if efit["dt_s"]!=1. or tfit["dt_s"]!=1.:
        raise ValueError("unexpected inferred clock")
    fit=[x for x in tfit["scenarios"] if x["heat_scenario"]=="midpoint_resistors"
         and x["ambient_scenario"]=="channel4_proxy" and x["entropy_V_per_K"]==0.]
    if len(fit)!=1 or not fit[0]["converged"] or fit[0]["rank"]!=2 or any(fit[0]["active_bounds"]):
        raise ValueError("missing baseline")
    c,g=fit[0]["capacity_J_per_K"],fit[0]["conductance_W_per_K"]
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    result=[]
    for soc in (30,50,70):
        case,e,ir=load(data,soc)
        fs=[f for f in efit["calibration"] if f["calibration_case"]==case and f["ocp_mode"]=="midpoint"
            and f["soc_convention"]=="initial_nominal" and f["model"]=="1RC"]
        if len(fs)!=1 or not fs[0]["converged"] or fs[0]["rank"]!=5 or any(fs[0]["active_bounds"]):
            raise ValueError("missing electrical baseline")
        f=fs[0]
        n=f["train_n"]
        if n<250 or n>=len(ir):
            raise ValueError("invalid training window")
        i=e[:,2]
        z=soc_trace(i,soc/100,50,"initial_nominal")
        u=ocp_values(z,i,ch,dc,"midpoint")
        q=source_trace(i,u,u,f["params"],False)
        idx=np.unique(np.r_[np.arange(n,len(ir),STRIDE),len(ir)-1])
        # Training anchor selection is isolated from tail.
        anchor=ir[n-250:n]
        target=ir[idx]
        observed={}
        for trim in (0,3):
            for sigma in (0.,3.):
                obs=preprocess(target,trim,sigma)
                hot,cold=anchor_locations(preprocess(anchor,trim,sigma))
                observed[trim,sigma]=(obs,hot,cold)
        for k in K_VALUES:
            for fraction in EDGE_FRACTIONS:
                pred,energy=fields(q,e[:-1,3]+273.15,float(ir[0].mean()+273.15),c,g,k,fraction,idx)
                for reg in registrations(ir.shape[1:]):
                    raw_pred=observe(pred-273.15,ir.shape[1:],reg)
                    for (trim,sigma),(obs,hot,cold) in observed.items():
                        pp=preprocess(raw_pred,trim,sigma)
                        result.append({"case":case,"k_W_per_mK":k,"edge_fraction_G":fraction,
                             "registration":{"swap":reg[0],"flip_axis0":reg[1],"flip_axis1":reg[2]},
                             "raw_shape":list(ir.shape[1:]),"trim_pixels":trim,"sigma_pixels":sigma,
                             "hot_raw_pixel":[int(hot[0]+trim),int(hot[1]+trim)],
                             "cold_raw_pixel":[int(cold[0]+trim),int(cold[1]+trim)],
                             **energy,**compare(pp,obs,hot,cold)})
    if len(result)!=576:
        raise ValueError("incomplete scenario grid")
    return {"status":"CONDITIONAL_SPATIAL_DIAGNOSTIC_NO_PHYSICAL_REGISTRATION",
            "baseline_capacity_J_per_K":c,"baseline_G_W_per_K":g,"frame_stride":STRIDE,
            "scenarios":result}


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
    # Compact summaries rather than hundreds of redundant log lines.
    for case in sorted({x["case"] for x in r["scenarios"]}):
        for k in K_VALUES:
            for edge in EDGE_FRACTIONS:
                rows=[x for x in r["scenarios"] if x["case"]==case and x["k_W_per_mK"]==k and x["edge_fraction_G"]==edge and x["trim_pixels"]==0 and x["sigma_pixels"]==0.]
                def bounds(key):
                    v=[x[key] for x in rows]
                    return [min(v),max(v)]
                print(json.dumps({"kind":"spatial_summary","case":case,"k":k,"edge_fraction":edge,
                    "field_rmse_range_C":bounds("field_rmse_C"),"shape_rmse_range_C":bounds("centered_shape_rmse_C"),
                    "mean_rmse_range_C":bounds("mean_rmse_C"),"oracle_shape_rmse_C":rows[0]["uniform_oracle_shape_rmse_C"],
                    "predicted_span_range_C":bounds("predicted_max_span_C"),"observed_span_C":rows[0]["observed_max_span_C"],
                    "max_closure_J":max(x["max_step_closure_J"] for x in rows)},allow_nan=False))
