# URBANOVA — Urban Heat Loop
Conceptual digital twin for GIVA, Universitas Gadjah Mada. Original design inspired by the interaction pattern of engineering digital twins (not a copy). Model mode, not real telemetry.

## Run locally
Serve the project using Python: `python -m http.server 8000 --directory dist` then open http://localhost:8000. All Three.js code is vendored (MIT). No internet dependency for 3D or calculations.
## Deploy on Netlify
Upload the `dist` directory to Netlify Drop or configure a Git deployment with publish directory `dist` and no build command. This prototype runs entirely in the browser.
## Engineering
- `research/model.py` and `research/extra.py`: source equations from the paper.
- `python tools/export_data.py`: rebuild dataset and test reference cases (numpy, pandas, scipy, matplotlib).
- `node tools/test_model.mjs`: compare browser calculator with actual Python output.
- `blender -b -t 8 --python blender/build_city.py`: recreate the conceptual district, editable Blender file and GLB export. Three.js uses GLTFLoader and OrbitControls to load and explore the real Blender geometry.
- Monte Carlo and sensitivity are fixed results of the final GIVA paper (S3, 40 kWp, 10,000 draws). Sliders calculate deterministic S0–S4 scenarios. The 26 kWp sweep maximises NPV subject to ≥80% LPG displacement; NPV remains negative. CSVs replace the older S5 workbook; this is not a field-validated model.
- Geometry is illustrative, not a survey; the model represents an idealized day. No measured sensor data, partnership, vendor quote or guaranteed result.

## S4 revision (Appendix H)
S4 is a conditional shared-infrastructure 24 kWp design, with a 5% CAPEX allowance. S0–S3 retain their original results. Run `python research/s4.py` for the deterministic scenarios, fixed-seed Monte Carlo and sensitivity. The local disposal-price benchmark concerns thermal treatment, not a verified AD contract; no double counting or net-zero claim. The website adds S4 presets and precomputed broad/qualified uncertainty sets. The 27 December 2026 paper integrates S4 into the abstract, Chapters 3–5 and Appendix H. S4 qualified is the opening configuration. All seven Table 18 cases are accessible, and the reference Table 19 results and cost-evidence Table 17 are displayed. Additional S4 percentile and sensitivity exports are computed using the same seeded samples; official paper values are unchanged.
