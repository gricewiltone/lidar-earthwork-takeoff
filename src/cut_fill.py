import json
import numpy as np
import rasterio


def compute_cut_fill(
    existing_dem_path: str,
    proposed_dem_path: str,
    out_diff_tif: str = "outputs/cut_fill_delta.tif",
    out_json: str = "outputs/takeoff_summary.json",
    units: str = "feet",
) -> dict:
    with rasterio.open(existing_dem_path) as src_ex, rasterio.open(proposed_dem_path) as src_pr:
        existing = src_ex.read(1)
        proposed = src_pr.read(1)
        profile = src_ex.profile
        cell_area = abs(src_ex.transform.a * src_ex.transform.e)

    delta = proposed - existing
    to_cy = (1.0 / 27.0) if units == "feet" else 1.30795

    cut_cy = float(np.sum(np.abs(delta[delta < -0.01])) * cell_area * to_cy)
    fill_cy = float(np.sum(delta[delta > 0.01]) * cell_area * to_cy)
    net_cy = fill_cy - cut_cy

    disturbed_cells = np.sum(np.abs(delta) > 0.01)
    disturbed_acres = float((disturbed_cells * cell_area) / (43560.0 if units == "feet" else 4046.86))

    with rasterio.open(out_diff_tif, "w", **profile) as dst:
        dst.write(delta.astype("float32"), 1)

    summary = {
        "units": units,
        "disturbed_area_acres": round(disturbed_acres, 2),
        "cut_volume_cy": round(cut_cy, 1),
        "fill_volume_cy": round(fill_cy, 1),
        "net_earthwork_cy": round(net_cy, 1),
        "earthwork_status": "Balanced Site (Zero Net Haul)" if abs(net_cy) < 10 else (
            "Net Export (Excess Dirt)" if net_cy < 0 else "Net Import (Need Fill)"
        ),
    }

    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)

    print("\n=== EARTHWORK TAKEOFF SUMMARY ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    return summary