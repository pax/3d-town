export type TownId = 'brasov' | 'sibiu' | 'cluj' | 'bucharest';
export type RenderMode = 'vector' | 'voxel' | 'isometric';

export interface ReferenceBenchmark {
  id: string;
  name: string;
  url: string;
  secondaryUrl?: string;
  paradigm: 'vector_realtime' | 'voxel_procedural' | 'tile_ai';
  paradigmLabel: string;
  rotationSupport: string;
  primaryEngine: string;
  dataSources: string;
  pipelineSummary: string;
  strengthsForRomania: string;
  keyLimitation: string;
}

export interface RomanianDataSource {
  id: string;
  name: string;
  provider: string;
  category: 'buildings' | 'terrain' | 'cadastre' | 'transit';
  categoryLabel: string;
  format: string;
  license: string;
  coverageMajorCities: string;
  coverageSmallTowns: string;
  heightAttributes: string;
  recommendedRole: string;
}

export interface ArchitectureTrack {
  id: 'track_a' | 'track_b' | 'track_c' | 'track_d';
  code: string;
  name: string;
  referenceBasis: string;
  coreStack: string;
  rotationCapability: string;
  romanianDataFit: string;
  clientFootprint: string;
  hostingModel: string;
  idealFor: string;
  tradeoff: string;
}

export interface RoadmapPhase {
  phaseNumber: string;
  title: string;
  duration: string;
  deliverables: string[];
  validationGate: string;
}

export interface TownPreset {
  id: TownId;
  name: string;
  county: string;
  uatCode: string;
  population: string;
  elevationRangeM: string;
  morphology: string;
  osmCompleteness: string;
  terrainAmplitude: number;
  skyColor: string;
  groundTint: string;
  roofAccent: string;
  landmarkName: string;
  landmarkType: 'tower_church' | 'citadel_spire' | 'gothic_spire' | 'civic_dome';
  landmarkHeightM: number;
  transitAgency: string;
  cameraDistance: number;
}

export const REFERENCE_BENCHMARKS: ReferenceBenchmark[] = [
  {
    id: 'smallsf',
    name: 'Small SF',
    url: 'https://smallsf.com/about',
    secondaryUrl: 'https://news.ycombinator.com/item?id=50603589',
    paradigm: 'tile_ai',
    paradigmLabel: 'Orthographic Tile Atlas + Live Overlays',
    rotationSupport: 'Fixed 45° isometric (not freely rotatable)',
    primaryEngine: 'Headless Chromium capture + DeepZoom slippy tile pyramid + Canvas/SVG live layers',
    dataSources: 'Google Photorealistic 3D Tiles + Muni GTFS + AIS vessels + ADS-B aircraft + NOAA weather',
    pipelineSummary:
      'Captures Google 3D Tiles in an orthographic 45° camera grid inside a headless browser to assemble a 9.8-gigapixel raster atlas, then projects live transit and sun lighting over the tiles.',
    strengthsForRomania:
      'Proves how real-time civic telemetry (transit, sun angle, weather) turns a static urban map into a living civic instrument.',
    keyLimitation:
      'Google Photorealistic 3D Tiles cover only a handful of large Romanian cities (Bucharest, Cluj, Timișoara, Brașov) and do not support continuous 360° client-side rotation once baked into 2D tiles.',
  },
  {
    id: 'warsaw-voxel',
    name: 'Warsaw Vibe Voxel',
    url: 'https://p.migdal.pl/warsaw-vibe-voxel/',
    secondaryUrl: 'https://github.com/stared/warsaw-vibe-voxel',
    paradigm: 'voxel_procedural',
    paradigmLabel: 'Procedural Voxel Diorama',
    rotationSupport: 'Full 360° orbit + pan + first-person street mode',
    primaryEngine: 'Three.js + Web Workers (128×128×H chunk meshing at 1m resolution)',
    dataSources: 'OpenStreetMap (footprints, sidewalks, tramways) + GUGiK / Geoportal LiDAR heights & tree canopy',
    pipelineSummary:
      'Quantizes vector footprints and airborne LiDAR height rasters into 1-meter voxel chunks in background Web Workers, meshing exposed faces for fast WebGL rendering plus pedestrian agents.',
    strengthsForRomania:
      'Direct blueprint for a tactile, open-source 3D miniature of any Romanian city. Works natively offline/static once preprocessed and supports full rotation.',
    keyLimitation:
      'Poland has open nationwide GUGiK LiDAR (12 pts/m²); Romania lacks a uniform public nationwide LiDAR point cloud, so heights require Overture + OSM + census heuristics.',
  },
  {
    id: 'miniworld',
    name: 'Mini World (Pixel LoRA)',
    url: 'https://miniworld.marceloeduardo.com/',
    secondaryUrl: 'https://marceloeduardo.com/pixel-lora-training.html',
    paradigm: 'tile_ai',
    paradigmLabel: '3D-to-Pixel LoRA Tile Pipeline',
    rotationSupport: 'Fixed isometric angle (requires 4× re-render for cardinal steps)',
    primaryEngine: '3D geometry renderer -> Qwen-Image + custom LoRA on RunPod H100/H200 -> stitched tile atlas',
    dataSources: 'OSM / 3D massing renders paired with curated isometric pixel-art training tiles',
    pipelineSummary:
      'Replaces expensive frontier image API calls (~$0.065/frame) with a fine-tuned open image-to-image LoRA that translates raw 3D urban renders into coherent isometric pixel-art tiles.',
    strengthsForRomania:
      'Produces unforgettable editorial/museum-grade city posters for cultural tourism or municipal storytelling.',
    keyLimitation:
      'Not continuously rotatable in the browser; multi-angle rotation requires baking 4 or 8 separate multi-gigabyte tile pyramids and introduces cross-tile consistency challenges.',
  },
  {
    id: 'london-southbank',
    name: 'London Southbank 3D',
    url: 'https://brajeshwar.com/misc/london-southbank/',
    paradigm: 'vector_realtime',
    paradigmLabel: 'Experimental Corridor 3D View',
    rotationSupport: 'Multi-axis camera rotation & corridor exploration',
    primaryEngine: 'Lightweight WebGL / custom camera choreography',
    dataSources: 'OpenStreetMap corridor vectors + landmark geometry',
    pipelineSummary:
      'Focuses on a bounded civic waterfront corridor rather than an entire metropolis, prioritizing crisp silhouette readability, smooth camera orbiting, and minimal payload.',
    strengthsForRomania:
      'Shows that scoping to a historic civic core (e.g., Brașov Piața Sfatului or Bucharest Calea Victoriei) yields higher craft and instant load times on mobile.',
    keyLimitation:
      'Corridor-scoped builds do not automatically generalize to nationwide 320-town coverage without an automated tiling backend.',
  },
  {
    id: 'manipur-oinam',
    name: 'Manipur / Imphal Isometric',
    url: 'https://manipur.oinam.com/',
    secondaryUrl: 'https://manipur.oinam.com/about',
    paradigm: 'voxel_procedural',
    paradigmLabel: 'Code-Drawn Open-Data Isometric Map',
    rotationSupport: 'Isometric pan/zoom with procedural code-generated sprites/blocks',
    primaryEngine: 'Procedural HTML5 Canvas / lightweight web renderer deployed on Cloudflare static edge',
    dataSources: 'OpenStreetMap + Google Open Buildings (ML-derived footprints)',
    pipelineSummary:
      'Proves you can render richly detailed miniature town maps in regions lacking official 3D photogrammetry by combining OSM roads with ML building footprints and procedural styling.',
    strengthsForRomania:
      'Directly solves the "small Romanian town" gap: blending OSM with ML footprints (Overture / Google Open Buildings) works for every commune and small municipality in Romania.',
    keyLimitation:
      '2D isometric sprite projection lacks arbitrary 3D yaw/pitch rotation unless upgraded to a Three.js or MapLibre WebGL scene graph.',
  },
  {
    id: 'streets-of-prague',
    name: 'Streets of Prague',
    url: 'https://beta.streetsofprague.com/',
    paradigm: 'vector_realtime',
    paradigmLabel: 'Open-World Real-Time 3D Engine',
    rotationSupport: 'Full 360° free camera + chase/orbit navigation',
    primaryEngine: 'Three.js / WebGL spatial scene + collision & vehicle physics',
    dataSources: 'OpenStreetMap + IPR Praha (Prague Institute of Planning and Development) open 3D buildings & DTM',
    pipelineSummary:
      'Streams municipal 3D building massing and terrain elevation into an interactive browser 3D world where users navigate streets at eye level or aerial orbit.',
    strengthsForRomania:
      'Demonstrates the power of combining OSM street topology with pitched-roof architectural typologies for Central/Eastern European historic centers.',
    keyLimitation:
      'IPR Praha publishes true LoD2 roof-shape models publicly; in Romania, only a few municipalities hold partial LoD2 GIS datasets, requiring procedural roof synthesis.',
  },
  {
    id: 'mnml-stb',
    name: 'Bucharest STB Live 3D',
    url: 'https://mnml.ro/stb',
    paradigm: 'vector_realtime',
    paradigmLabel: 'Live Vector Map + GTFS-RT 3D',
    rotationSupport: 'Full 360° MapLibre pitch & bearing rotation',
    primaryEngine: 'MapLibre GL JS + custom WebGL / deck.gl 3D vehicle & building layers',
    dataSources: 'Bucharest STB GTFS Static + GTFS-RT real-time vehicle telemetry + OpenStreetMap',
    pipelineSummary:
      'Already proven in Romania: couples MapLibre GL 3D camera rotation with live Bucharest tram, trolleybus, bus, and metro feeds over OSM urban context.',
    strengthsForRomania:
      'Validates live Romanian civic telemetry access (TPBI/STB GTFS-RT) and smooth 60fps 3D bearing/pitch rotation across an entire Romanian capital.',
    keyLimitation:
      'Default MapLibre flat-top extrusions look utilitarian unless augmented with custom Three.js landmark models, pitched roofs, terrain shading, and directional sun lighting.',
  },
];

export const ROMANIAN_DATA_SOURCES: RomanianDataSource[] = [
  {
    id: 'overture',
    name: 'Overture Maps Foundation (Buildings & Base)',
    provider: 'Linux Foundation / Overture',
    category: 'buildings',
    categoryLabel: 'Buildings & Footprints',
    format: 'GeoParquet (S3 / DuckDB)',
    license: 'CDLA-Permissive-2.0 / ODbL',
    coverageMajorCities: '98%–100% footprints; ~65% height/floor tags',
    coverageSmallTowns: '92%–97% footprints (blends OSM + Microsoft + Google ML)',
    heightAttributes: 'height, num_floors, roof_shape, facade_color (partial)',
    recommendedRole: 'Primary unified footprint backbone for all 320 Romanian towns',
  },
  {
    id: 'osm-ro',
    name: 'OpenStreetMap Romania (Geofabrik)',
    provider: 'OSM Community / Geofabrik',
    category: 'buildings',
    categoryLabel: 'Buildings & Transit Geometry',
    format: '.osm.pbf / GeoPackage',
    license: 'ODbL',
    coverageMajorCities: 'Very high road/tram/POI detail; dense building:levels in civic cores',
    coverageSmallTowns: 'Strong primary roads; variable building completeness (40%–85%)',
    heightAttributes: 'building:levels, height, roof:shape, roof:colour, heritage tags',
    recommendedRole: 'Street network, plazas, tram tracks, rivers, roofs, and heritage POIs',
  },
  {
    id: 'ancpi',
    name: 'ANCPI Geoportal & INSPIRE Services',
    provider: 'ANCPI (Romania)',
    category: 'cadastre',
    categoryLabel: 'Official Cadastre & Boundaries',
    format: 'WMS / WMTS / WFS / GML',
    license: 'OGL ROU 1.0 / INSPIRE',
    coverageMajorCities: '100% UAT boundaries, TopRO5/TopRO50, 0.5m orthophotos',
    coverageSmallTowns: '100% UAT limits & orthophoto; systematic cadastre expanding (~60%+)',
    heightAttributes: '2D cadastral footprints; spot elevations & DTM in regional products',
    recommendedRole: 'Authoritative UAT municipal boundaries, street names & validation',
  },
  {
    id: 'fabdem',
    name: 'FabDEM / Copernicus GLO-30 & EU-DEM',
    provider: 'ESA Copernicus / Univ. of Bristol',
    category: 'terrain',
    categoryLabel: 'Digital Terrain Model (Bare-Earth)',
    format: 'Cloud-Optimized GeoTIFF (COG)',
    license: 'CC-BY-4.0 / Copernicus Open',
    coverageMajorCities: '100% nationwide at 30m (FabDEM) / 25m (EU-DEM)',
    coverageSmallTowns: '100% nationwide—essential for Carpathian & Subcarpathian towns',
    heightAttributes: 'Bare-earth elevation (trees & buildings removed in FabDEM)',
    recommendedRole: 'Base 3D terrain mesh for all Romanian basins, hills, and river valleys',
  },
  {
    id: 'gtfs-ro',
    name: 'Romanian Municipal GTFS / GTFS-RT Feeds',
    provider: 'TPBI (Bucharest), CTP Cluj, STPT, RATBV',
    category: 'transit',
    categoryLabel: 'Live Transit & Civic Telemetry',
    format: 'GTFS Static ZIP + GTFS-RT Protobuf',
    license: 'Open Data (data.gov.ro / municipal portals)',
    coverageMajorCities: 'Live GPS feeds in Bucharest (STB), Cluj, Brașov, Timișoara, Iași',
    coverageSmallTowns: 'Static schedules or regional county routes only',
    heightAttributes: 'Vehicle lat/lon, bearing, route_type (tram/trolleybus/bus)',
    recommendedRole: 'Optional animated real-time transit layer over the 3D town scene',
  },
  {
    id: 'insse',
    name: 'INSSE TEMPO Online & Census Housing Stock',
    provider: 'Institutul Național de Statistică',
    category: 'cadastre',
    categoryLabel: 'Statistical & Typology Priors',
    format: 'CSV / JSON API',
    license: 'Open Government Data',
    coverageMajorCities: 'Full UAT/SIRUTA breakdown of building epochs & floor tiers',
    coverageSmallTowns: 'Full UAT/SIRUTA coverage across all 3,181 Romanian UATs',
    heightAttributes: 'Building age brackets (pre-1945, 1945–1989, post-1990) & dwelling counts',
    recommendedRole: 'Statistical calibration for missing building heights & roof-style priors',
  },
];

export const ARCHITECTURE_TRACKS: ArchitectureTrack[] = [
  {
    id: 'track_a',
    code: 'Track A',
    name: 'Hybrid Vector 3D Engine (MapLibre GL + Three.js + PMTiles)',
    referenceBasis: 'mnml.ro/stb + Streets of Prague',
    coreStack: 'Next.js · MapLibre GL JS · Three.js custom layer · PMTiles · DuckDB + Tippecanoe',
    rotationCapability: 'Full 360° continuous bearing, 0°–75° pitch, smooth zoom across entire city',
    romanianDataFit: 'High—streams Overture + OSM PMTiles + FabDEM terrain-RGB for all 320 towns',
    clientFootprint: '1.8–4.5 MB initial bundle + 1–3 MB streamed vector tiles per viewport',
    hostingModel: 'Static edge object storage (Cloudflare R2 / S3), zero tile-server compute',
    idealFor: 'Multi-town Romanian atlas, civic dashboards, real-time transit, and urban analytics',
    tradeoff: 'Requires custom shader/procedural roof pass so extruded buildings look crafted rather than generic boxes.',
  },
  {
    id: 'track_b',
    code: 'Track B',
    name: 'Chunked Procedural Voxel / PBR Diorama (Three.js + Web Workers)',
    referenceBasis: 'warsaw-vibe-voxel + manipur.oinam.com',
    coreStack: 'Next.js · Three.js · Offscreen Web Workers · Quantized Binary Chunks · InstancedMesh',
    rotationCapability: 'Full 360° orbit + orthographic/perspective toggle + street-level camera',
    romanianDataFit: 'Medium-High—uses Overture + OSM + FabDEM quantized into 1m–2m voxel/block grids',
    clientFootprint: '4–12 MB compressed binary chunks per 2×2 km district',
    hostingModel: 'Static CDN files per town chunk; optional client-side worker meshing',
    idealFor: 'Playful tactile town miniatures, museum exhibits, and interactive heritage storytelling',
    tradeoff: 'Memory scales with area; best suited to 2×2 km to 6×6 km town cores rather than full metropolitan regions.',
  },
  {
    id: 'track_c',
    code: 'Track C',
    name: 'Pre-Rendered Isometric Tile Atlas + Style LoRA',
    referenceBasis: 'smallsf.com + miniworld.marceloeduardo.com',
    coreStack: 'Blender / Three.js headless renderer · Qwen/Flux LoRA (GPU) · OpenSeadragon / Leaflet',
    rotationCapability: 'Not freely rotatable (fixed 45° isometric; 4× cost per 90° step)',
    romanianDataFit: 'High for single towns—any OSM/Overture massing can be stylized via LoRA',
    clientFootprint: 'Zero 3D GPU load on client; streams 256px WebP/AVIF raster tiles',
    hostingModel: 'Multi-gigabyte static raster tile pyramid on CDN + offline GPU batch rendering',
    idealFor: 'Editorial print-grade city posters, pixel-art maps, and ultra-accessible low-end mobile viewing',
    tradeoff: 'Cannot smoothly rotate around buildings; adding new towns or updating buildings requires GPU re-baking.',
  },
  {
    id: 'track_d',
    code: 'Track D',
    name: 'Photorealistic 3D Tiles Globe (CesiumJS / Google 3D Tiles)',
    referenceBasis: 'smallsf.com (source layer)',
    coreStack: 'CesiumJS or Three.js 3DTilesRenderer · Google Maps Platform 3D Tiles API',
    rotationCapability: 'Full 360° 3D camera',
    romanianDataFit: 'Low-Medium—only major cities have photogrammetry; small towns fall back to flat terrain',
    clientFootprint: 'Heavy mesh streaming (15–40 MB per pan session)',
    hostingModel: 'Metered Google Cloud / Cesium Ion API billing per root tile session',
    idealFor: 'Rapid photorealistic flythroughs exclusively in Bucharest, Cluj-Napoca, Timișoara, or Brașov',
    tradeoff: 'Inconsistent coverage across Romania’s 320 towns, stylized visual control is limited, and API costs scale with traffic.',
  },
];

export const ROADMAP_PHASES: RoadmapPhase[] = [
  {
    phaseNumber: 'Phase 01',
    title: 'Data Ingestion & Romanian Height Imputation',
    duration: 'Weeks 1–3',
    deliverables: [
      'DuckDB + GDAL pipeline extracting Overture Maps Buildings + Geofabrik OSM for target Romanian UATs',
      'FabDEM bare-earth terrain tiling into Terrain-RGB / COG elevation tiles',
      'Height-imputation module combining OSM building:levels, Overture height, and INSSE building-epoch priors',
    ],
    validationGate: 'Automated coverage audit across 5 sample towns confirming >95% footprint recall and zero NaN elevations.',
  },
  {
    phaseNumber: 'Phase 02',
    title: 'Core Rotatable 3D Renderer & Chunking Engine',
    duration: 'Weeks 4–6',
    deliverables: [
      'Three.js / MapLibre hybrid viewport with damped 360° orbit, pitch limits, and perspective/isometric camera toggle',
      'Procedural Romanian architectural typology generator (terracotta pitched roofs, Saxon courtyards, modernist slabs)',
      'Web Worker geometry builder + InstancedMesh foliage & software-WebGL fallback budget',
    ],
    validationGate: '60fps desktop / 30fps mobile frame budget on a 4×4 km urban slice with <50 draw calls.',
  },
  {
    phaseNumber: 'Phase 03',
    title: 'Hero Landmarks, Sun Lighting & Civic Layers',
    duration: 'Weeks 7–9',
    deliverables: [
      'Custom LoD2/glTF landmark pipeline for iconic monuments (Black Church, Council Towers, Athenaeum, Unirii Palaces)',
      'Time-of-day solar azimuth rig with warm/cool hemisphere fill and horizon fog continuity',
      'Optional GTFS-RT live transit adapter (Bucharest TPBI/STB, Cluj CTP, Brașov RATBV) and building click inspector',
    ],
    validationGate: 'Zero Z-fighting across road/river/terrain layers and sub-50ms raycast building inspection.',
  },
  {
    phaseNumber: 'Phase 04',
    title: 'Multi-Town PMTiles Packaging & Institutional Launch',
    duration: 'Weeks 10–12',
    deliverables: [
      'Automated CLI/CI workflow compiling any Romanian SIRUTA/UAT into static PMTiles + metadata JSON on Cloudflare R2',
      'Deep-link camera state URLs (?town=brasov&bearing=42&mode=vector) for embeddable municipal stories',
      'Accessibility pass, WCAG contrast audit, and static fallback snapshots for low-WebGL devices',
    ],
    validationGate: 'End-to-end build of 10+ diverse Romanian towns served statically under 150ms TTFB.',
  },
];

export const TOWN_PRESETS: Record<TownId, TownPreset> = {
  brasov: {
    id: 'brasov',
    name: 'Brașov',
    county: 'Brașov (BV)',
    uatCode: 'SIRUTA 40205',
    population: '237,589',
    elevationRangeM: '538m – 955m (Tâmpa)',
    morphology: 'Carpathian Valley Medieval Core + Terracotta Pitched Roofs',
    osmCompleteness: '94% footprints · 68% height/levels',
    terrainAmplitude: 2.2,
    skyColor: '#e9eef4',
    groundTint: '#ddd6c7',
    roofAccent: '#a14328',
    landmarkName: 'Biserica Neagră & Piața Sfatului',
    landmarkType: 'tower_church',
    landmarkHeightM: 65,
    transitAgency: 'RATBV (GTFS Live)',
    cameraDistance: 27,
  },
  sibiu: {
    id: 'sibiu',
    name: 'Sibiu',
    county: 'Sibiu (SB)',
    uatCode: 'SIRUTA 143469',
    population: '134,308',
    elevationRangeM: '415m – 448m (Cibin Terrace)',
    morphology: 'Upper/Lower Citadel & Saxon Dormer Gables',
    osmCompleteness: '96% footprints · 74% height/levels',
    terrainAmplitude: 1.15,
    skyColor: '#edf0f2',
    groundTint: '#e2d9ca',
    roofAccent: '#9a3412',
    landmarkName: 'Turnul Sfatului & Catedrala Evanghelică',
    landmarkType: 'citadel_spire',
    landmarkHeightM: 73,
    transitAgency: 'Tursib (GTFS Static)',
    cameraDistance: 25,
  },
  cluj: {
    id: 'cluj',
    name: 'Cluj-Napoca',
    county: 'Cluj (CJ)',
    uatCode: 'SIRUTA 54984',
    population: '286,598',
    elevationRangeM: '335m – 465m (Someș & Cetățuia)',
    morphology: 'River Valley Axis, Gothic Core & Perimeter Tower Blocks',
    osmCompleteness: '97% footprints · 71% height/levels',
    terrainAmplitude: 1.65,
    skyColor: '#eaeff5',
    groundTint: '#dcd8cf',
    roofAccent: '#8c3b2b',
    landmarkName: 'Biserica Sf. Mihail & Piața Unirii',
    landmarkType: 'gothic_spire',
    landmarkHeightM: 80,
    transitAgency: 'CTP Cluj-Napoca (GTFS Live)',
    cameraDistance: 28,
  },
  bucharest: {
    id: 'bucharest',
    name: 'București',
    county: 'Municipiul București (B)',
    uatCode: 'SIRUTA 179132',
    population: '1,716,961',
    elevationRangeM: '55m – 91m (Dâmbovița Plain)',
    morphology: 'Grand Civic Boulevards, Interwar Art Deco & High-Density Ring',
    osmCompleteness: '99% footprints · 82% height/levels',
    terrainAmplitude: 0.45,
    skyColor: '#eef0f3',
    groundTint: '#e0ddd6',
    roofAccent: '#6b7280',
    landmarkName: 'Ateneul Român & Bulevardul Civic',
    landmarkType: 'civic_dome',
    landmarkHeightM: 42,
    transitAgency: 'TPBI / STB (GTFS-RT Live)',
    cameraDistance: 29,
  },
};
