from pathlib import Path
import geopandas as gpd
import osmnx as ox

# 1. Define a compact study bounding box (north, south, east, west) around Abeokuta
north, south, east, west = 7.25, 7.05, 3.45, 3.25

out_dir = Path("data/processed")
out_dir.mkdir(parents=True, exist_ok=True)

# 2. Fetch waterways (rivers, streams, canals) from OpenStreetMap
rivers = ox.features_from_bbox(
    bbox=(west, south, east, north),
    tags={"waterway": ["river", "stream", "canal"]},
)
# Keep only line/polygon geometries and clean columns
rivers = rivers[rivers.geometry.geom_type.isin(["LineString", "MultiLineString", "Polygon", "MultiPolygon"])].copy()
rivers = rivers[["geometry", "waterway"]].reset_index(drop=True)

# 3. Fetch drivable roads from OpenStreetMap
graph = ox.graph_from_bbox(bbox=(west, south, east, north), network_type="drive")
_, roads = ox.graph_to_gdfs(graph)
roads = roads[["geometry", "highway"]].reset_index(drop=True)

# 4. Save both layers to GeoPackage (.gpkg) for fast reuse and QGIS inspection
rivers.to_file(out_dir / "abeokuta_waterways.gpkg", driver="GPKG")
roads.to_file(out_dir / "abeokuta_roads.gpkg", driver="GPKG")

print(f"Saved {len(rivers)} waterway features and {len(roads)} road segments.")
