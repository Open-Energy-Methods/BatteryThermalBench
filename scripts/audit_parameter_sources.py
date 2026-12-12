"""Inspect original parameter workbooks and pulse reversal diagnostics.

No data conversion, extrapolation or model fitting. No CC reads.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import math

import numpy as np
from openpyxl import load_workbook
from spatial_uniform_oracle import single_numeric


def inspect_sheet(sheet):
    """Report headers, numeric ranges and order, retaining column identities."""
    rows = list(sheet.iter_rows(values_only=True))
    cols = []
    for j in range(sheet.max_column):
        cells = [(i+1, row[j]) for i, row in enumerate(rows)
                 if j < len(row) and row[j] is not None]
        if not cells:
            continue
        numbers = [(i, float(x)) for i, x in cells
                   if isinstance(x, (int, float)) and not isinstance(x, bool)]
        if any(not math.isfinite(x) for _, x in numbers):
            raise ValueError(f"{sheet.title}: nonfinite numeric value")
        arr = np.array([x for _, x in numbers], dtype=float)
        dif = np.diff(arr)
        cols.append({"column_1based": j+1, "nonempty": len(cells),
                     "text_examples": [[i,str(x)[:120]] for i,x in cells
                                       if not isinstance(x,(int,float))][:8],
                     "numeric_count": len(arr),
                     "numeric_min": float(arr.min()) if len(arr) else None,
                     "numeric_max": float(arr.max()) if len(arr) else None,
                     "numeric_first": numbers[0] if numbers else None,
                     "numeric_last": numbers[-1] if numbers else None,
                     "strictly_increasing": bool(len(arr)>1 and np.all(dif>0)),
                     "strictly_decreasing": bool(len(arr)>1 and np.all(dif<0)),
                     "adjacent_duplicate_count": int(np.count_nonzero(dif==0))})
    return {"sheet": sheet.title, "rows": sheet.max_row,
            "columns": sheet.max_column, "column_profiles": cols}


def audit_workbooks(param):
    out=[]
    for mode in ("ch","dch"):
        for stem in ("Electrode","U_OCP","dEeqdT_int1"):
            path=param/mode/f"{stem}_{mode}.xlsx"
            book=load_workbook(path,read_only=True,data_only=False)
            try:
                out.append({"path":str(path.relative_to(param)),
                            "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                            "sheets":[inspect_sheet(s) for s in book.worksheets],
                            "qualification":"STRUCTURE_ONLY_UNITS_AND_SOC_DIRECTION_REQUIRE_REVIEW"})
            finally:
                book.close()
    return out


def reversal_diagnostic(e, nominal):
    """Adjacent-sample apparent dV/dI; not instantaneous R0 or a fit."""
    e=np.asarray(e,dtype=float)
    if e.ndim!=2 or e.shape[1]!=4 or len(e)<2 or not np.isfinite(e).all():
        raise ValueError("invalid electrical record")
    if not np.isfinite(nominal) or nominal<=0:
        raise ValueError("invalid nominal current")
    v,i=e[:,1],e[:,2]
    di,dv=np.diff(i),np.diff(v)
    # Opposite-sign active samples only; retain both direction distributions.
    rev=(i[:-1]*i[1:]<0)&(np.abs(i[:-1])>=0.5*nominal)&(np.abs(i[1:])>=0.5*nominal)
    result={}
    for label,mask in [("to_charge",rev&(di>0)),("to_discharge",rev&(di<0))]:
        vals=1000*dv[mask]/di[mask]
        result[label]={"count":int(len(vals)),
                       "median_mohm":float(np.median(vals)) if len(vals) else None,
                       "p05_mohm":float(np.quantile(vals,.05)) if len(vals) else None,
                       "p95_mohm":float(np.quantile(vals,.95)) if len(vals) else None,
                       "negative_count":int(np.count_nonzero(vals<0))}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream_data",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    books=audit_workbooks(a.upstream_data/"param")
    pulses=[]
    for soc in (30,50,70):
        case=f"{soc}SOC/8C50s"
        e=single_numeric(a.upstream_data/"exp"/"pulse"/case/"Expivium.mat",2)
        pulses.append({"case":case,"apparent_reversal":reversal_diagnostic(e,72)})
    result={"workbooks":books,"calibration_pulse_diagnostics":pulses,
            "qualification":"NO_FITTING_NO_CC_ACCESS"}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for item in books+pulses:
        print(json.dumps(item,allow_nan=False))


if __name__=="__main__":
    main()
