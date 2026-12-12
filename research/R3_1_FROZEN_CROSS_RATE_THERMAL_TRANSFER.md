# R3.1 — frozen cross-rate thermal transfer

## Executed R3.0 results
CI run 48839390164, commit 90cbcf5e46d5c30233162684c8542d3da85881de: 48 tests passed; all 18 conditional thermal scenarios converged, rank 2, no active bounds. Pooled 8C temporal-tail RMSE 0.1264–0.4896 C; effective capacity 276.47–474.81 J/K; conductance 0.69109–1.07129 W/K; time constant 370.80–492.51 s. Ranges are scenario envelopes, not statistical intervals. For zero entropy and channel4 proxy:

| Source | C J/K | G W/K | pooled tail RMSE C |
|---|---:|---:|---:|
| midpoint resistors |410.461|1.06733|0.12758|
| directional resistors |287.408|0.73493|0.40731|
| directional + branch work |411.416|1.06667|0.12644|

Using fixed 21.7 C gives corresponding pooled RMSE 0.23929/0.46648/0.23776 C. Conditional block SE for midpoint/proxy/zero entropy is 5.90 J/K and 0.00402 W/K; scenario spread is much larger. Raw vs 3-pixel trimmed 8C mean differs by up to 0.0774 C. Fit quality does not prove ambient semantics or heat partition.

## Pre-registered transfer
All 18 scenarios retained, all six 2C/4C target pulses at 30/50/70SOC. Freeze matching nominal-initial-SOC one-RC electrical parameters and shared thermal C/G, source/ambient/entropy choices from 8C. Target current and nominal SOC give Coulomb count; target electrical voltage not used in prediction. Initial polarization zero, initial temperature measured raw IR mean, no state reset, no refitting. Use 1s protocol-inferred clock. Ambient proxy scenario uses target channel4 as an external input, not confirmed independent ambient measurement; fixed scenario uses 21.7 C. Report full errors excluding initial and after fixed five periods (500 samples), peak rise/error, final error, per-rate pooled RMSE and ROI sensitivity. 108 predictions; no selection on target outcomes. This extends cross-protocol diagnostic evidence, not blind independent-cell validation (2C/4C previously used for electrical diagnostic assessment). No CC traces read. No safety claims. Synthetic tests include target-temperature leakage check and initial polarization reset.

## Gate
Review actual workflow logs before claiming transfer performance. Temperature accuracy does not uniquely identify heat generation or thermal properties. If transfer fails, examine rate dependence, ambient and thermal boundary discrepancies and entropy/hysteresis assumptions; do not silently recalibrate on these diagnostic targets. Full-profile CC evaluation remains untouched.
