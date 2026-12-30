import json
from pathlib import Path
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.features import rasterize
from shapely.geometry import box, mapping

raw_dem = Path("data/raw/dem_abeokuta.tif")
proc_dir = Path("data/processed")
out_dir = Path("outputs")
out_dir.mkdir(parents=True, exist_ok=True)

target_crs = "EPSG:32631"
dem_utm_path = proc_dir / "dem_abeokuta_32631.tif"
slope_pct_path = proc_dir / "slope_percent_32631.tif"
suitable_mask_path = proc_dir / "suitable_slope_mask_32631.tif"
summary_path = out_dir / "suitability_summary.json"

candidates = gpd.read_file(proc_dir / "candidate_zones_utm.gpkg")

# 1. Reproject DEM to EPSG:32631 (meters) and clip to candidate bounds (+2 km pad)
minx, miny, maxx, maxy = candidates.total_bounds
pad = 2000
bbox_geom = gpd.GeoSeries(
    [box(minx - pad, miny - pad, maxx + pad, maxy + pad)],
    crs=target_crs,
)

with rasterio.open(raw_dem) as src:
    bbox_src = bbox_geom.to_crs(src.crs)
    clipped, clip_transform = mask(src, [mapping(bbox_src.iloc[0])], crop=True)
    src_nodata = src.nodata

    transform, width, height = calculate_default_transform(
        src.crs,
        target_crs,
        clipped.shape[2],
        clipped.shape[1],
        *rasterio.transform.array_bounds(clipped.shape[1], clipped.shape[2], clip_transform),
    )

    dem_utm = np.full((height, width), np.nan, dtype="float32")
    reproject(
        source=clipped[0].astype("float32"),
        destination=dem_utm,
        src_transform=clip_transform,
        src_crs=src.crs,
        src_nodata=src_nodata,
        dst_transform=transform,
        dst_crs=target_crs,
        dst_nodata=np.nan,
        resampling=Resampling.bilinear,
    )

    profile = src.meta.copy()
    profile.update(
        driver="GTiff",
        dtype="float32",
        count=1,
        crs=target_crs,
        transform=transform,
        width=width,
        height=height,
        nodata=-9999.0,
        compress="lzw",
    )
    with rasterio.open(dem_utm_path, "w", **profile) as dst:
        dst.write(np.where(np.isnan(dem_utm), -9999.0, dem_utm), 1)

# 2. Compute slope (%) using finite differences in meters
dx = abs(transform.a)
dy = abs(transform.e)
valid = ~np.isnan(dem_utm)
gy, gx = np.gradient(np.where(valid, dem_utm, np.nan), dy, dx)
slope_pct = np.sqrt(gx**2 + gy**2) * 100.0

profile.update(nodata=-9999.0)
with rasterio.open(slope_pct_path, "w", **profile) as dst:
    dst.write(np.where(np.isnan(slope_pct), -9999.0, slope_pct.astype("float32")), 1)

# 3. Rasterize candidate corridor and apply <= 8% slope rule
cand_mask = rasterize(
    [(geom, 1) for geom in candidates.geometry],
    out_shape=(height, width),
    transform=transform,
    fill=0,
    dtype="uint8",
)

suitable = (cand_mask == 1) & valid & (slope_pct <= 8.0)

mask_profile = profile.copy()
mask_profile.update(dtype="uint8", nodata=255)
with rasterio.open(suitable_mask_path, "w", **mask_profile) as dst:
    dst.write(suitable.astype("uint8"), 1)

pixel_area_km2 = (dx * dy) / 1e6
cand_raster_km2 = (cand_mask == 1).sum() * pixel_area_km2
suitable_km2 = suitable.sum() * pixel_area_km2
valid_slopes = slope_pct[valid]

summary = {
    "crs": target_crs,
    "grid_shape": [int(height), int(width)],
    "pixel_size_m": [round(float(dx), 2), round(float(dy), 2)],
    "candidate_rasterized_km2": round(float(cand_raster_km2), 2),
    "suitable_km2": round(float(suitable_km2), 2),
    "suitable_ha": round(float(suitable_km2 * 100), 1),
    "slope_pct_min": round(float(np.min(valid_slopes)), 2),
    "slope_pct_median": round(float(np.median(valid_slopes)), 2),
    "slope_pct_max": round(float(np.max(valid_slopes)), 2),
    "mask_pixels_0": int((suitable == 0).sum()),
    "mask_pixels_1": int((suitable == 1).sum()),
}
summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

print(f"Grid size: {width} x {height} ({dx:.1f}m x {dy:.1f}m)")
print(f"Candidate corridor (rasterized): {cand_raster_km2:.2f} km^2")
print(f"Suitable after <=8% slope filter: {suitable_km2:.2f} km^2 ({suitable_km2 * 100:.0f} ha)")
print(f"Summary saved to: {summary_path}")
