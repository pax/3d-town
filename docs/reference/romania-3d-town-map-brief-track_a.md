# Project Brief: 3D Rotatable Rendered Maps for Romanian Towns

## 1. Objective & Scope
- **Target Geographic Scope**: 41 Romanian County Seats (Municipii Reședință de Județ)
- **Camera & Rotation Model**: Full 360° Continuous Orbit & Pitch
- **Primary Aesthetic Direction**: VECTOR PBR
- **Terrain Relief (Carpathian/Valley DEM)**: Enabled (FabDEM 30m bare-earth)
- **Live Civic Transit Layer**: Enabled (GTFS-RT where available, static GTFS fallback)

## 2. Recommended Architecture
- **Selected Track**: Track A — Hybrid Vector 3D Engine (MapLibre GL + Three.js + PMTiles)
- **Reference Precedents**: mnml.ro/stb + Streets of Prague
- **Core Stack**: Next.js · MapLibre GL JS · Three.js custom layer · PMTiles · DuckDB + Tippecanoe
- **Secondary Fallback**: Track B — Chunked Procedural Voxel / PBR Diorama (Three.js + Web Workers)
- **Estimated Delivery**: 8–10 weeks
- **Estimated Hosting Cost**: $0–$15 / mo (Static CDN / Edge)
- **Client GPU Profile**: Moderate

## 3. Romanian Open Geospatial Data Stack
1. **Building Footprints**: Overture Maps Foundation (Buildings theme GeoParquet) conflated with Geofabrik OpenStreetMap Romania.
2. **Height & Roof Synthesis**: Use OSM `height` / `building:levels` and Overture `num_floors` where present; apply INSSE SIRUTA building-epoch heuristics (pre-1945 pitched core vs. communist-era P+4/P+8/P+10 blocks) for missing tags.
3. **Terrain Relief**: Copernicus GLO-30 / FabDEM bare-earth DEM converted to Terrain-RGB or quantized meshes.
4. **Administrative Boundaries**: ANCPI Geoportal / INSPIRE UAT boundaries (OGL ROU 1.0) for exact Romanian town clipping.
5. **Transit Feeds (Optional)**: Bucharest TPBI/STB, Cluj-Napoca CTP, Brașov RATBV, Timișoara STPT GTFS / GTFS-RT.

## 4. Processing Pipeline
1. DuckDB (Overture GeoParquet)
2. Osmium / Geofabrik (.osm.pbf)
3. GDAL / rio-rgbify (FabDEM 30m COG)
4. Tippecanoe -> PMTiles

## 5. Phased Execution Plan
- **Phase 1 (Weeks 1–3)**: Automated Overture + OSM + FabDEM ingestion & Romanian height-imputation validator.
- **Phase 2 (Weeks 4–6)**: Rotatable Three.js / MapLibre WebGL viewport, procedural pitched/flat roof generation, and instanced foliage.
- **Phase 3 (Weeks 7–9)**: Custom 3D hero landmarks per town, solar azimuth lighting rig, and raycast building metadata inspector.
- **Phase 4 (Weeks 10–12)**: Multi-town static PMTiles/chunk publishing to edge CDN, deep-link camera URLs, and mobile performance hardening.
