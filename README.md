# Abeokuta Aquaculture Site Suitability Screening

Multi-criteria geospatial screening workflow for earthen aquaculture pond siting in **Abeokuta, Nigeria**, built with Python (`geopandas`, `rasterio`, `shapely`, `folium`) and verified in **QGIS 3.44 LTR** (`EPSG:32631` / UTM Zone 31N).

## Screening Criteria
- **Riparian setback:** Exclude areas within **50 m** of mapped waterways (`11.38 km²` exclusion zone across `14` OSM waterway features).
- **Road access:** Candidate corridor within **1,000 m** of road infrastructure (`35,406` OSM road segments), excluding the 50 m river buffer.
- **Terrain slope:** Retain pixels with **<= 8% slope** derived from Copernicus GLO-30 (`COP30`) DEM reprojected to `EPSG:32631`.

## Summary Results
| Stage | Metric | Value |
| :--- | :--- | :--- |
| Vector screening | Candidate corridor (vector) | `417.40 km²` |
| Raster alignment | Grid & resolution | `925 x 904` (~`30.7 m`) |
| Raster screening | Candidate corridor (rasterized) | `417.42 km²` |
| Final terrain filter | Suitable (`<= 8%` slope) | `324.32 km²` (`32,432 ha`, `77.7%`) |
| Slope diagnostics | Min / Median / Max slope | `0.0%` / `5.15%` / `598.05%` (DEM cliff artifact) |
| Mask pixel counts | Suitable (`1`) / Non-suitable (`0`) | `344,342` / `491,858` |

## Project Structure
- `scripts/step1_fetch_vectors.py` — Fetch and prepare OSM roads and waterways.
- `scripts/step2_buffers_utm.py` — Reproject to `EPSG:32631`, build 50 m river exclusion and candidate corridors.
- `scripts/step3_audit_and_webmap.py` — Audit vector areas and export keyless Folium map (`outputs/abeokuta_aquaculture_screening.html`).
- `scripts/step4_slope_filter.py` — Clip/reproject DEM, compute slope (%), apply `<= 8%` suitability mask, and write `outputs/suitability_summary.json`.
- `outputs/abeokuta_aquaculture_screening.html` — Interactive screening map.
- `outputs/suitability_summary.json` — Machine-readable screening metrics.

## Limitations & Next Steps
Screening-level only—does **not** yet incorporate soil clay/percolation rates, seasonal floodplains, protected areas, land tenure, or proximity to hatcheries/markets.
