import numpy as np
import rasterio
from rasterio.features import rasterize
from shapely.geometry import box
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize_scalar


def generate_proposed_dem(
    existing_dem_path: str,
    pad_bounds: tuple,
    target_elevation: float,
    slope_ratio: float = 2.0,
    out_proposed_path: str = "data/processed/proposed_dem.tif",
) -> str:
    """Generates a proposed site-grading DEM with a flat pad and sloped tie-ins (slope_ratio:1)."""
    with rasterio.open(existing_dem_path) as src:
        existing = src.read(1)
        profile = src.profile
        transform = src.transform
        res = abs(transform.a)

    pad_poly = box(*pad_bounds)
    pad_mask = rasterize(
        [(pad_poly, 1)],
        out_shape=existing.shape,
        transform=transform,
        fill=0,
        dtype="uint8",
    ).astype(bool)

    dist_from_pad = distance_transform_edt(~pad_mask) * res
    max_delta = dist_from_pad / slope_ratio

    proposed = existing.copy()
    proposed[pad_mask] = target_elevation

    cut_zone = (~pad_mask) & (existing > target_elevation)
    proposed[cut_zone] = np.minimum(existing[cut_zone], target_elevation + max_delta[cut_zone])

    fill_zone = (~pad_mask) & (existing < target_elevation)
    proposed[fill_zone] = np.maximum(existing[fill_zone], target_elevation - max_delta[fill_zone])

    with rasterio.open(out_proposed_path, "w", **profile) as dst:
        dst.write(proposed.astype("float32"), 1)

    return out_proposed_path


def find_balanced_elevation(existing_dem_path: str, pad_bounds: tuple, slope_ratio: float = 2.0) -> float:
    """Solves for the exact pad elevation where Cut Volume == Fill Volume (zero net haul)."""
    with rasterio.open(existing_dem_path) as src:
        existing = src.read(1)
        transform = src.transform
        res = abs(transform.a)

    pad_mask = rasterize(
        [(box(*pad_bounds), 1)],
        out_shape=existing.shape,
        transform=transform,
        fill=0,
        dtype="uint8",
    ).astype(bool)
    max_delta = (distance_transform_edt(~pad_mask) * res) / slope_ratio

    def net_imbalance(elev: float) -> float:
        prop = existing.copy()
        prop[pad_mask] = elev
        cz = (~pad_mask) & (existing > elev)
        fz = (~pad_mask) & (existing < elev)
        prop[cz] = np.minimum(existing[cz], elev + max_delta[cz])
        prop[fz] = np.maximum(existing[fz], elev - max_delta[fz])
        return abs(float(np.sum(prop - existing)))

    res_opt = minimize_scalar(net_imbalance, bounds=(float(existing.min()), float(existing.max())), method="bounded")
    return float(res_opt.x)

