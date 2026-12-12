from src.ingest_lidar import laz_to_dem
from src.grade_design import generate_proposed_dem, find_balanced_elevation
from src.cut_fill import compute_cut_fill
from src.visualize_3d import export_visuals

if __name__ == "__main__":
    # 1. Centered 300m x 300m (~22-acre) sub-site inside your 750m x 750m UTM tile
    SITE_BOUNDS = (743625, 3983625, 743925, 3983925)
    UNITS = "meters"

    dem_path = laz_to_dem(
        laz_path="data/raw/site_lidar.laz",
        out_dem_path="data/processed/existing_dem.tif",
        resolution=1.0,  # 1-meter pixel resolution (300x300 grid = fast & crisp!)
        crop_bounds=SITE_BOUNDS,
    )

    # 2. Define a 120m x 120m (~3.5-acre) commercial building pad in the center
    xmin, ymin, xmax, ymax = SITE_BOUNDS
    pad_bounds = (xmin + 90, ymin + 90, xmax - 90, ymax - 90)

    balanced_elev = find_balanced_elevation(dem_path, pad_bounds, slope_ratio=2.0)
    print(f"[OK] Solved optimal zero-haul pad elevation: {balanced_elev:.2f} {UNITS}")

    proposed_path = generate_proposed_dem(
        existing_dem_path=dem_path,
        pad_bounds=pad_bounds,
        target_elevation=balanced_elev,
        slope_ratio=2.0,
    )

    # 3. Compute cut/fill takeoff (in cubic yards) & export visuals
    summary = compute_cut_fill(dem_path, proposed_path, units=UNITS)
    export_visuals(
            dem_path,
            proposed_path,
            "outputs/cut_fill_delta.tif",
            summary,
            pad_bounds=pad_bounds,
            target_elev=balanced_elev,
        )