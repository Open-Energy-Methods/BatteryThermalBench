# R3.0 — conditional shared thermal identification

## Executed R2.2 evidence
Run 48837361391, commit d53da6318f8140f47e918ddba5dc54341631cfc3: 41 tests passed; all 12 one-RC energy ledgers closed, maximum absolute closure error 3.64e-12 J. Closure is algebraic/numerical, not calorimetry. Nominal initial SOC scenarios over 499 conditional seconds:

| SOC | midpoint resistor W | directional resistor W | directional branch work W | directional resistor+branch W |
|---|---:|---:|---:|---:|
|30|6.03617|3.79729|2.23738|6.03467|
|50|5.84781|4.23489|1.61179|5.84668|
|70|5.78963|4.11923|1.66897|5.78820|

Including branch work nearly reconciles modeled mean power (<0.03% in nominal scenarios); physical heat partition remains unidentified. Voltage residual and sampling corrections are not automatically heat.

## Pre-registered thermal estimation
Reuse only nominal-initial-SOC one-RC electrical fits from corrected pulse study. Three 8C pulse IR mean histories at 30/50/70SOC. Fit shared effective capacity Cth and loss conductance G across all three (first 80%, excluding the measured initial IR mean); evaluate final contiguous 20% without reinitializing. No lower-rate or CC records read. No per-run temperature bias, no free heat-source multiplier. Electrical heat is integrated exactly per interval, then held as an average in the thermal step. IR unmasked raw mean is the target; three-pixel edge trim difference reported, not used to tune. No inference of internal/core temperature.

18 explicitly conditional scenarios:
- Heat: midpoint resistor dissipation; directional resistor dissipation; directional resistor plus branch work (hypothetical conversion to heat, not asserted).
- Ambient: measured channel 4 as an unverified proxy; fixed 21.7 C (paper initial-room-temperature scale, hypothetical boundary, not measured ambient).
- Entropy: constant full-cell derivative -0.3/0/+0.3 mV/K for sensitivity (chosen near source script scalar magnitude; not derived from unresolved electrode tables, not uncertainty bounds).

Solve Cth*dT/dt=q+I*s*T-G*(T-Ta), with constant inputs within each interval and exact temperature-dependent reversible term. T in Kelvin, positive current charging. Use positive log parameters, bounds Cth 20–2000 J/K and G 0.02–10 W/K (broad numerical guardrails, not material priors); three initializations. Report bounds, convergence, log-Jacobian singular values, approximate 100-sample within-run block cluster SE, pooled and per-record tail errors. Conditional SE excludes source/ambient/entropy/model-form uncertainty. Report scenario spread separately, not confidence interval. Cth/G are effective model parameters, not measured properties. Thermal capacity and G scale with assumed heat scale if entropy=0: (q,C,G)->(kq,kC,kG) leaves temperature unchanged. Synthetic test confirms this structural ambiguity.

## Scope
Ambient semantics, true equilibrium entropy, clock synchronization and physical IR region remain open. No thermal fit is considered physically qualified merely because it reproduces temperature. No model selection based on tail results without relabeling these intervals as development data. No independent-cell, CC, cooling or battery-safety claims. New execution must be inspected before any measured thermal results are reported.
