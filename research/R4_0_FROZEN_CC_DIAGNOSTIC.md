# R4.0 — frozen full-profile constant-current diagnostic

## Executed R3.1
Run 48845936134 (commit bc583013c839327bf2f9b844be2865fe1fbc5688): 53 tests passed, 108 cross-rate thermal transfers executed. Zero entropy, channel4 proxy, pooled post-burn-in 2C/4C RMSE:
- midpoint resistor 0.33434/0.24006 C
- directional resistor 0.31027/0.16223 C
- directional plus branch 0.09449/0.22494 C
Directional plus branch fixed 21.7 C: 1.16112/0.62834 C. Neither scenario nor ambient interpretation qualified by these results.

## Evaluation freeze
Before scoring CC, retain all 18 existing thermal scenarios, nominal-start-SOC 8C one-RC fits, no refitting. Ten CC records (2/4/6/8/10C charge and discharge). Two electrical parameter policies: fixed 50SOC pulse parameters and linear interpolation of R0, R1, tau and voltage bias between nominal 30/50/70 anchors with constant endpoint holds. These are explicit extrapolation policies, not calibrated high/low SOC behavior. Actual pulse SOC ranges are disjoint and differ from nominal anchors. Report scores on full record, nominal anchor interval, union of observed pulse SOC ranges, and physical nominal SOC domain separately. No fitting or tuning using CC. Previous model-free IR QC already observed CC summaries, so this is not blind.

CC dt=1s is conditional, supported by approximate nominal duration/sample count (e.g. 348 samples at 10C vs 360s nominal), not acquisition timestamps or proof of same sampling as pulse records. Initial nominal SOC=0 charging/1 discharging, nominal capacity=9Ah, current positive charging, left-held; report reconstructed SOC outside [0,1], never silently clamp it. OCP tables use nearest endpoint extension outside common source domain, explicitly count samples; no assertion of physical endpoint behavior. Initial RC state zero, initial mean IR measured, no subsequent observed temperatures used in state update. For proxy scenarios target channel4 is supplied as a boundary input, unverified semantics. Fixed 21.7 C boundary is hypothetical. At 2C/dch and 10C/dch known last voltage/current invalid: mask electrical score at last row, retain final IR frame predicted from preceding valid current interval. Reject unexpected invalidity.

Time-varying C1 under interpolation changes stored RC energy at parameter changes even with continuous polarization voltage. Report net and absolute storage jumps as separate terms, not heat. Constant parameter interval RC heat exactly integrated; branch work conditional heat only in designated scenario; signed reversible heat via constant entropy scenario. Not claiming globally thermodynamic consistency for varying parameters. Report mean temperature, not peak pixel/core.

360 cases (10 records x 18 thermal scenarios x 2 policies). No model selection or pass thresholds; evaluate all outcomes and publish failures. Once inspected, CC becomes exposed diagnostic data; further tuning requires relabeling and fresh evaluation records. No cooling, safety or independent-cell generalization claims.

## Gate
Implementation and tests committed; numerical execution must be verified before predictive results are reported. Source DOI 10.1016/j.jpowsour.2025.238764 and pinned upstream revision unchanged.
