"""Frozen distributed-source sensitivity on exposed 8C pulse fields.

No fitting; total heat fixed to previous midpoint ECM. Redistribute only
a specified share of ohmic heat, never add collector losses on top.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from pulse_spatial_comparison import fields,load,LX,LY,STRIDE
from fit_pulse_ecm import curve,ocp_values
from pulse_transfer_study import soc_trace
from fit_pulse_thermal import source_trace
from ir_observation import registrations,observe,preprocess,anchor_locations,compare
from collector_heat import pair_weights,allocate

FRACTIONS=(0.,.25,.5)
K=(26.,200.)
EDGES=(0.,.25)


def audit(data,efit,tfit):
    if efit["dt_s"]!=1. or tfit["dt_s"]!=1.:
        raise ValueError("unexpected conditional clock")
    f=[x for x in tfit["scenarios"] if x["heat_scenario"]=="midpoint_resistors"
       and x["ambient_scenario"]=="channel4_proxy" and x["entropy_V_per_K"]==0.]
    if len(f)!=1 or not f[0]["converged"] or f[0]["rank"]!=2 or any(f[0]["active_bounds"]):
        raise ValueError("unqualified thermal baseline")
    c,g=f[0]["capacity_J_per_K"],f[0]["conductance_W_per_K"]
    ch=curve(data/"param/ch/U_OCP_ch.xlsx")
    dc=curve(data/"param/dch/U_OCP_dch.xlsx")
    cw,tw,network=pair_weights(24,32,LX,LY)
    results=[]
    for soc in (30,50,70):
        case,e,ir=load(data,soc)
        fs=[x for x in efit["calibration"] if x["calibration_case"]==case
            and x["ocp_mode"]=="midpoint" and x["soc_convention"]=="initial_nominal" and x["model"]=="1RC"]
        if len(fs)!=1 or not fs[0]["converged"] or fs[0]["rank"]!=5 or any(fs[0]["active_bounds"]):
            raise ValueError("unqualified electrical baseline")
        f=fs[0]
        n=f["train_n"]
        i=e[:,2]
        z=soc_trace(i,soc/100,50,"initial_nominal")
        u=ocp_values(z,i,ch,dc,"midpoint")
        q=source_trace(i,u,u,f["params"],False)
        ohmic=i[:-1]**2*f["params"]["R0_mohm"]*1e-3
        idx=np.unique(np.r_[np.arange(n,len(ir),STRIDE),len(ir)-1])
        obs=preprocess(ir[idx],0,0.)
        hot,cold=anchor_locations(preprocess(ir[n-250:n],0,0.))
        for fraction in FRACTIONS:
            components=[allocate(a,b,fraction,cw,tw) for a,b in zip(q,ohmic)]
            maps=np.array([sum(x) for x in components])
            component_energy=np.array([[float(y.sum()) for y in x] for x in components]).sum(axis=0)
            for k in K:
                for edge in EDGES:
                    pred,en=fields(q,e[:-1,3]+273.15,float(ir[0].mean()+273.15),c,g,k,edge,idx,maps)
                    for reg in registrations(ir.shape[1:]):
                        pp=observe(pred-273.15,ir.shape[1:],reg)
                        results.append({"case":case,"redistributed_ohmic_fraction":fraction,
                             "k_W_per_mK":k,"edge_fraction_G":edge,
                             "registration":{"swap":reg[0],"flip_axis0":reg[1],"flip_axis1":reg[2]},
                             "bulk_energy_J":float(component_energy[0]),
                             "collector_energy_J":float(component_energy[1]),
                             "contact_energy_J":float(component_energy[2]),
                             "total_input_energy_J":float(q.sum()),
                             "power_map_max_error_W":float(np.max(np.abs(maps.sum(axis=(1,2))-q))),
                             **en,**compare(pp,obs,hot,cold)})
    if len(results)!=288:
        raise ValueError("unexpected scenario count")
    return {"status":"DISTRIBUTED_SOURCE_SENSITIVITY_NOT_CALIBRATED",
            "network":network,"scenarios":results}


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
    print(json.dumps({"kind":"collector_network",**r["network"]}))
    for case in sorted({x["case"] for x in r["scenarios"]}):
        for k in K:
            for edge in EDGES:
                for frac in FRACTIONS:
                    rows=[x for x in r["scenarios"] if x["case"]==case and x["k_W_per_mK"]==k and x["edge_fraction_G"]==edge and x["redistributed_ohmic_fraction"]==frac]
                    def bounds(key):
                        v=[x[key] for x in rows]
                        return [min(v),max(v)]
                    print(json.dumps({"kind":"distributed_summary","case":case,"k":k,"edge":edge,"fraction":frac,
                        "shape_rmse_range_C":bounds("centered_shape_rmse_C"),
                        "mean_rmse_range_C":bounds("mean_rmse_C"),
                        "field_rmse_range_C":bounds("field_rmse_C"),
                        "span_range_C":bounds("predicted_max_span_C"),
                        "oracle_shape_rmse_C":rows[0]["uniform_oracle_shape_rmse_C"],
                        "power_map_max_error_W":max(x["power_map_max_error_W"] for x in rows)},allow_nan=False))
