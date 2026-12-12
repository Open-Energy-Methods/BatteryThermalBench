# R1.3 executed pulse QC and R2 identification prerequisites

## Executed evidence
Run 48814944739 (https://github.com/Open-Energy-Methods/BatteryThermalBench/actions/runs/48814944739), head 3509b9a32671f19b23b3d71f8e174e78591c4a3c. All 17 tests passed. Pinned upstream checkout and all nine pulse audits succeeded. 33,000 electrical/IR sample pairs in total, 95 x 71 IR pixels per frame. No CC traces used by the pulse audit.

| SOC | rate | samples | inferred interval (s) | peak raw mean IR (C) | raw max spatial span (C) | trim=3/sigma=3 max span (C) |
|---|---:|---:|---:|---:|---:|---:|
|30|2|6000|2|24.108|1.488|0.540|
|30|4|2500|2|24.854|1.545|0.641|
|30|8|2500|2|28.038|3.016|1.441|
|50|2|6000|2|23.759|1.339|0.571|
|50|4|2500|2|24.867|1.513|0.688|
|50|8|2500|2|27.848|2.997|1.418|
|70|2|6000|2|23.755|1.341|0.580|
|70|4|2500|2|24.757|1.534|0.641|
|70|8|2500|2|27.690|2.928|1.441|

Each 100 s active segment contains 50 samples and each 50 s segment 25. All indices increment by one. The 2 s pulse clock is protocol-inferred, not directly timestamp-verified. Do not transfer it to CC; CC 10C has 348 samples and the paper describes approximately six minutes of high-rate operation, making different sampling plausible. Index alignment does not prove acquisition synchronization. Channel 4 remains unresolved: at 8C the mean IR-minus-channel-4 differences are 4.802, 4.482 and 4.446 C. Raw spatial extrema are strongly processing-sensitive; no physical ROI established.

## Parameter source inspection
The upstream README explicitly labels column 4 as mean temperature, conflicting with our IR results. The source calculate_param.py (blob 9136a62c4ef3c54a812fb8c8db33b9cdc8e315c7) gives Q_cell=9 Ah, H_cell=0.195 m, W_cell=0.145 m, N=52, Cp=1100 J/kg/K, Rho=2300 kg/m3, k=26 W/m/K, ha=7.5 W/m2/K, entropy=-2.8e-4 V/K. These are source-code inputs, NOT independent measurements nor necessarily final fitted paper values. Its C_rate unit label [h] is inconsistent with conventional reciprocal-hour rate notation. Layer thickness sum can be calculated from the source but must be reconciled with paper geometry. Six XLSX workbooks have separate electrode, OCP and entropy files for ch/dch. Workbook audit reports headers and numeric axes; no inferred units, axis transformations or interpolants accepted automatically. Paper supplement and separate dataset license not yet recovered.

## R2 pre-fit formulation
Use the three 8C pulse records only. For constant local parameters and a verified left-held current convention:
p[k+1] = a*p[k]+(1-a)*R1*I[k], V[k]=U[k]+R0*I[k]+p[k].
Fit R0>=0, R1>0, 0<a<1 and initial polarization p0 conditional on independently qualified U. Compare with Rint and report scaled Jacobian singular values/profile likelihood. If clock uncertain report a, not SI tau or capacitance; tau=-dt/log(a), C1=tau/R1 once justified.
Do not fit arbitrary charge/discharge OCP offsets jointly with R0 on one absolute pulse magnitude: I and sign(I) are collinear. Preserve independent OCP table provenance, consider local SOC variation, and assess OCP/hysteresis ambiguity rather than absorbing it into resistance. Adjacent-sample reversal dV/dI is a finite-sampling apparent resistance diagnostic, NOT R0. Compare sign directions, retain negative values, and never tune to CC holdouts. Six lower-rate pulse records remain diagnostic; any use for tuning changes their status.

Thermal baseline: Cth*dT/dt=I^2 R0 + p^2/R1 + I*T*dU/dT - G*(T-Tamb). Use Kelvin for entropy heat. Only if source entropy direction, reference channel and thermal boundary are resolved, fit effective Cth and G; do not identify separate h, tab heat loss and conductivity from a single mean-temperature trace. Fit heat/voltage and thermal stages separately; evaluate residuals, uncertainty, parameter sensitivity, and model discrepancy. Core temperature unobserved. No safety claims.

## Current gate
Pulse structural QC passed. Protocol-inferred clock supported, exact source time base and synchronization unresolved. No measured model fit, no CC validation, no cooling comparison. New workbook and reversal audit execution pending. The sample-domain ECM is a synthetic verification kernel only, not a calibrated model.
