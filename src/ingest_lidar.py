import laspy
import numpy as np
from scipy.interpolate import griddata
import rasterio
from rasterio.transform import from_origin


def laz_to_dem(laz_path: str, out_dem_path: str, resolution: float = 2.0, crop_bounds: tuple = None) -> str:
    """Filters ASPRS Class 2 ground points from a .laz file and interpolates a bare-earth DEM GeoTIFF."""
    las = laspy.read(laz_path)

    ground_mask = las.classification == 2
    x = np.array(las.x[ground_mask])
    y = np.array(las.y[ground_mask])
    z = np.array(las.z[ground_mask])

    if crop_bounds:
        xmin, ymin, xmax, ymax = crop_bounds
        box_mask = (x >= xmin) & (x <= xmax) & (y >= ymin) & (y <= ymax)
        x, y, z = x[box_mask], y[box_mask], z[box_mask]
    else:
        xmin, ymin, xmax, ymax = x.min(), y.min(), x.max(), y.max()

    if len(x) == 0:
        raise ValueError("No ground points found in crop_bounds. Check your coordinates against f.header.mins/maxs.")

    grid_x = np.arange(xmin, xmax, resolution)
    grid_y = np.arange(ymax, ymin, -resolution)
    GX, GY = np.meshgrid(grid_x, grid_y)

    dem = griddata((x, y), z, (GX, GY), method="linear")
    nan_mask = np.isnan(dem)
    if np.any(nan_mask):
        dem[nan_mask] = griddata((x, y), z, (GX, GY), method="nearest")[nan_mask]

    transform = from_origin(xmin, ymax, resolution, resolution)
    crs = las.header.parse_crs()

    with rasterio.open(
        out_dem_path, "w",
        driver="GTiff",
        height=dem.shape[0],
        width=dem.shape[1],
        count=1,
        dtype="float32",
        crs=crs,
        transform=transform,
        nodata=-9999.0,
    ) as dst:
        dst.write(dem.astype("float32"), 1)

    print(f"[OK] Saved bare-earth DEM ({dem.shape[1]}x{dem.shape[0]}) -> {out_dem_path}")
    return out_dem_path