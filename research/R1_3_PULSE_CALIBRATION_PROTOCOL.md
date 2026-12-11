# R1.3 — pulse qualification and validation split (pre-registered)

Status: audit implementation; no measured pulse results claimed until workflow execution is inspected.

## Sources
- Kumtepeli et al. (2026), DOI 10.1016/j.jpowsour.2025.238764.
- Original dataset DOI 10.5287/ora-eonzaxjpm.
- Upstream Git tree 83054d013b288f01e1afa2da7935e0a6a67c6bc6 contains all nine pulse pairs and separate charge/discharge electrode, OCP and entropy spreadsheets.
- Upstream README labels electrical column 4 as mean temperature. R1.2 contradicts its use as IR surface mean; ambient reference remains a hypothesis, not a resolved measurement channel. The inspected tree does not contain original acquisition MATLAB code. The exact-ref README fetch returned 404 despite the tree being available; the workflow deliberately checks out the pinned revision and fails rather than falling back.
- Supplementary tables and dataset license not independently recovered in this tranche. No raw third-party data committed.

## Split freeze
- Calibration candidates: pulse/30SOC/8C50s, pulse/50SOC/8C50s, pulse/70SOC/8C50s.
- Diagnostic only: corresponding six 2C100s and 4C100s runs. If used to tune, they must be relabeled as development data.
- CC 2/4/6/8/10C charge and discharge: frozen as full-profile evaluation records, never read by this audit. R1.2 already examined their descriptive summaries; this is a held-out fitting split, not a blind dataset.
- All runs may involve the same physical cell; this is protocol holdout, not independent-cell generalization.

## Method
For each pulse pair: hash source files; require finite signals, monotonically increasing sample index, unambiguous IR time-axis shape and matching frame count. Classify current states using +/-50% of nominal 9Ah times C-rate; record every contiguous segment, including rest/transition and truncated boundary runs. The conditional nominal-duration/median interior active segment sample count is a timing consistency diagnostic, not acquisition-clock verification. No charge integration or SI-valued time constants until the clock is established. Shape alignment is not proof of synchronization.

For each pulse, compare raw and Gaussian sigma=3 pixel fields, with zero and three-pixel rectangular edge trims. Gaussian smoothing is spatial only, nearest boundary and truncate=2; not asserted to reproduce MATLAB exactly. These are sensitivity scenarios, not a verified physical mask. Fixed pixel hot/cold tracks use a retrospective maximum-span frame for diagnostic purposes only. Do not select holdout sensor coordinates by examining holdout temperatures. No assumption that IR extrema measure internal temperature.

## Gate before fit
Require actual execution, finite/auditable pulse traces, verified time base, independently supported channel semantics and IR ROI geometry, thermal boundary and parameter provenance. Source tables must be read with unit and SOC-direction checks; reversible heat sign must follow positive charging current. For one-RC ECM, irreversible heat is I^2 R0 + V1^2/R1, not I*(V-U) during transients because RC stored energy changes. Reversible heat under charging-positive convention is +I*T*dU/dT when dU/dT is equilibrium full-cell voltage derivative (verify against source convention).

Start with a verified lumped energy-balance baseline; spatial finite-volume extension only if supported by observables. Do not claim authors' COMSOL model reproduction, independent thermal validation, cooling performance or safety from structural QC.
