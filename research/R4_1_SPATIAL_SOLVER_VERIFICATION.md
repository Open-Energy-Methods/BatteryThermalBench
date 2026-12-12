# R4.1 — conservative spatial sheet thermal solver

## Executed R4.0 evidence
Run 48850821607 at a3a0f60bbf4cba1872dc19b00c5c717115d4cd05: 59 tests passed, all 360 CC configurations executed. Full-profile voltage RMSE 30.0–74.9 mV and mean IR temperature RMSE 0.377–5.306 C across scenarios. Numerical execution does not constitute physical qualification.

For interpolated endpoint hold, directional plus branch work, channel4 proxy, zero entropy:
|case|full voltage RMSE mV|observed pulse SOC union voltage RMSE mV|mean IR RMSE C|peak mean error C|
|---|---:|---:|---:|---:|
|2C/ch|32.17|15.02|0.686|-1.163|
|4C/ch|42.04|11.65|0.798|-1.248|
|6C/ch|52.63|17.94|0.868|-1.720|
|8C/ch|61.84|18.35|0.868|-1.963|
|10C/ch|72.83|13.41|0.764|-1.367|
|2C/dch|65.00|12.21|0.377|-1.227|
|4C/dch|57.04|7.43|0.462|-1.303|
|6C/dch|48.89|13.69|0.469|-1.378|
|8C/dch|45.79|13.81|0.456|-1.644|
|10C/dch|37.56|22.93|0.524|-1.993|

81.9–83.3% of samples outside actual pulse SOC union. All ten profiles underpredict peak mean temperature in this scenario. These results expose inadequate sustained-load and endpoint coverage. CC now exposed diagnostic data; do not tune against it and call it independent validation. No cooling qualification. Source uncertainties remain as previously documented.

## Numerical spatial baseline
Cell-centred finite volumes on a rectangular through-thickness-isothermal sheet. Orthotropic constant kx/ky, volumetric capacity, pairwise shared conductive faces, separately specified broad-face and narrow-edge Robin conductances. Edge patch overlaps are geometrically exact on each mesh. Backward Euler with a sparse factorization; signed heat rejection to each independent reservoir. Source input W per cell. Energy identity: delta stored sensible energy = input heat - sum(reservoir heat rejected). No internal conduction contribution to whole-sheet energy. No through-thickness/core temperature, current distribution, contact spreading, radiation, fluid flow or tab electrothermal model. Robin edge patches are generic thermal contact scenarios, not a reconstruction of actual copper bars.

Verification: symmetry and nullspace, adiabatic heating, uniform one-node backward Euler limit, patch area invariance, independent reservoir signs, maximum principle, singleton grid, invalid inputs, cosine eigenmode discrete operator convergence (~second order spatial eigenvalue error), temporal convergence against exact semidiscrete decay (~first order), cumulative conservation. Illustrative synthetic 195 x 145 x 4.12 mm geometry uses arbitrary kx=12, ky=5 W/mK, volumetric capacity 2.4 MJ/m3K, face h=8 W/m2K each side, two edge patches h=400 W/m2K, 6 W uniformly distributed, 295 K reservoirs. These are invented verification inputs, not measured properties or cooling design. No measured IR data read by this solver or verification script.

## Gate
Inspect actual tests and convergence logs. Future spatial identification must use verified physical image coordinates, heat-source map and tab boundary data. Independent wider-SOC measured electrical calibration and a fresh evaluation dataset are needed before claiming full-envelope predictive capability. Spatial numerical verification proceeds independently of those blockers.
