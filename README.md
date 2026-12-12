# Automated LiDAR Earthwork & Site Grading Takeoff Pipeline

End-to-end Python geospatial pipeline that ingests raw USGS 3DEP LiDAR point clouds (`.laz`), interpolates bare-earth Digital Elevation Models (DEMs), designs proposed 3D building pads with `2:1` side-slope tie-ins, optimizes pad elevation for zero-haul earthwork balance, and computes volumetric cut/fill takeoffs in cubic yards.

**[Launch Interactive 3D Site Grading Model](https://gricewiltone.github.io/lidar-earthwork-takeoff/outputs/site_3d_preview.html)**

![Earthwork Takeoff Preview](outputs/earthwork_takeoff_preview.png)

## Pipeline Architecture
1. **LiDAR Ingestion (`src/ingest_lidar.py`):** Filters ASPRS Class 2 ground returns via `laspy` and interpolates a bare-earth GeoTIFF DEM.
2. **3D Site Grading & Balance Optimization (`src/grade_design.py`):** Models a flat pad footprint with Euclidean distance-transform `2:1` tie-in slopes and solves for the optimal pad elevation minimizing net dirt import/export (`scipy.optimize`).
3. **Volumetric Cut/Fill Takeoff (`src/cut_fill.py`):** Computes pixel-level elevation deltas, disturbed acreage, and Cut/Fill cubic yardage (`takeoff_summary.json`).
4. **3D Visualization (`src/visualize_3d.py`):** Exports static engineering plots and an interactive 3D Plotly surface model (`site_3d_preview.html`).

## Quickstart
```bash
pip install -r requirements.txt
python run_pipeline.py
