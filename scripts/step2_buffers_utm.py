from pathlib import Path
import geopandas as gpd

data_dir = Path("data/processed")
target_crs = "EPSG:32631"

# 1. Load vector layers
rivers = gpd.read_file(data_dir / "abeokuta_waterways.gpkg")
roads = gpd.read_file(data_dir / "abeokuta_roads.gpkg")

# Ensure source CRS is set if missing, then reproject to meters
if rivers.crs is None:
    rivers = rivers.set_crs("EPSG:4326")
if roads.crs is None:
    roads = roads.set_crs("EPSG:4326")

rivers_utm = rivers.to_crs(target_crs)
roads_utm = roads.to_crs(target_crs)

# 2. Exclusion mask: 50 m riparian setback around waterways (prevents bank erosion/flooding)
river_exclusion = gpd.GeoDataFrame(
    geometry=[rivers_utm.geometry.buffer(50).union_all()],
    crs=target_crs,
)

# 3. Access zone: within 1,000 m (1 km) of roads for feed/harvest hauling
road_access = gpd.GeoDataFrame(
    geometry=[roads_utm.geometry.buffer(1000).union_all()],
    crs=target_crs,
)

# 4. Candidate corridor: inside 1 km road access, outside 50 m river exclusion
candidate_zones = gpd.overlay(road_access, river_exclusion, how="difference")

# Save processed UTM layers
rivers_utm.to_file(data_dir / "abeokuta_waterways_32631.gpkg", driver="GPKG")
roads_utm.to_file(data_dir / "abeokuta_roads_32631.gpkg", driver="GPKG")
river_exclusion.to_file(data_dir / "river_exclusion_50m.gpkg", driver="GPKG")
candidate_zones.to_file(data_dir / "candidate_zones_utm.gpkg", driver="GPKG")

area_km2 = candidate_zones.geometry.area.sum() / 1e6
print(f"Reprojected to {target_crs}")
print(f"Candidate corridor area (before slope/soil/protected-land masks): {area_km2:.2f} km^2")
