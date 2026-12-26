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
- Monte Carlo and sensitivity are fixed results of the final GIVA paper (S3, 40 kWp, 10,000 draws). Sliders calculate deterministic S0–S3 scenarios. The 26 kWp sweep maximises NPV subject to ≥80% LPG displacement; NPV remains negative. CSVs replace the older S5 workbook; this is not a field-validated model.
- Geometry is illustrative, not a survey; the model represents an idealized day. No measured sensor data, partnership, vendor quote or guaranteed result.
