from pathlib import Path
import geopandas as gpd
import folium

data_dir = Path("data/processed")
out_dir = Path("outputs")
out_dir.mkdir(parents=True, exist_ok=True)

# 1. Load UTM layers and print quick audit metrics
rivers = gpd.read_file(data_dir / "abeokuta_waterways_32631.gpkg")
roads = gpd.read_file(data_dir / "abeokuta_roads_32631.gpkg")
exclusion = gpd.read_file(data_dir / "river_exclusion_50m.gpkg")
candidates = gpd.read_file(data_dir / "candidate_zones_utm.gpkg")

excl_km2 = exclusion.geometry.area.sum() / 1e6
cand_km2 = candidates.geometry.area.sum() / 1e6

print(f"Waterway features: {len(rivers)}")
print(f"Road segments:     {len(roads)}")
print(f"50m River Exclusion area: {excl_km2:.2f} km^2")
print(f"Candidate Corridor area:  {cand_km2:.2f} km^2 ({cand_km2 * 100:.0f} hectares)")

# 2. Reproject back to EPSG:4326 strictly for Folium web display
excl_wgs = exclusion.to_crs("EPSG:4326")
cand_wgs = candidates.to_crs("EPSG:4326")
rivers_wgs = rivers.to_crs("EPSG:4326")

# 3. Keyless blank canvas + optional satellite basemap
bounds = cand_wgs.total_bounds  # [minx, miny, maxx, maxy]
center_lat = (bounds[1] + bounds[3]) / 2
center_lon = (bounds[0] + bounds[2]) / 2

m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=12,
    tiles=None,
)

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="Esri Satellite (Keyless)",
    overlay=False,
    control=True,
).add_to(m)

# Add Candidate Zones (Green)
folium.GeoJson(
    cand_wgs,
    name="Candidate Corridor (<=1km road, >50m river)",
    style_function=lambda _: {
        "fillColor": "#2ecc71",
        "color": "#1e8449",
        "weight": 1,
        "fillOpacity": 0.45,
    },
).add_to(m)

# Add River Exclusion Buffer (Red/Amber)
folium.GeoJson(
    excl_wgs,
    name="50m River Exclusion Setback",
    style_function=lambda _: {
        "fillColor": "#e74c3c",
        "color": "#c0392b",
        "weight": 1,
        "fillOpacity": 0.6,
    },
).add_to(m)

# Add Waterways (thin blue line for context)
folium.GeoJson(
    rivers_wgs,
    name="Waterways (OSM)",
    style_function=lambda _: {
        "color": "#1f78b4",
        "weight": 1.5,
        "opacity": 0.85,
    },
).add_to(m)

m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])
folium.LayerControl(collapsed=False).add_to(m)

out_file = out_dir / "abeokuta_aquaculture_screening.html"
m.save(str(out_file))
print(f"Interactive map saved to: {out_file}")
