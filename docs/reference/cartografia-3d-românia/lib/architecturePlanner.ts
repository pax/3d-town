import { ARCHITECTURE_TRACKS, type ArchitectureTrack } from './reportData';

export type TownScope = 'single_core' | 'county_seats' | 'all_320_towns';
export type RotationRequirement = 'orbit_360' | 'cardinal_4' | 'static_ortho';
export type VisualStyle = 'vector_pbr' | 'voxel_diorama' | 'illustrated_pixel' | 'photorealistic';

export interface PlannerConstraints {
  scope: TownScope;
  rotation: RotationRequirement;
  style: VisualStyle;
  includeLiveTransit: boolean;
  includeTerrainRelief: boolean;
}

export interface ArchitectureRecommendation {
  primaryTrack: ArchitectureTrack;
  secondaryTrack: ArchitectureTrack;
  warnings: string[];
  estimatedBuildWeeks: string;
  dataPipelineTools: string[];
  monthlyHostingEstimate: string;
  clientGpuLoad: 'Low' | 'Moderate' | 'High';
}

export function estimateBuildingHeight(
  footprintAreaSqm: number,
  levelsTag?: number | null,
  typology: 'historic_core' | 'interwar' | 'panel_block' | 'suburban' = 'historic_core'
): { heightM: number; source: 'osm_levels' | 'heuristic_typology' } {
  if (typeof levelsTag === 'number' && Number.isFinite(levelsTag) && levelsTag > 0) {
    const floorHeight = typology === 'interwar' ? 3.4 : typology === 'historic_core' ? 3.3 : 2.95;
    const roofAllowance = typology === 'historic_core' ? 3.2 : typology === 'suburban' ? 2.4 : 0.8;
    return {
      heightM: Number((levelsTag * floorHeight + roofAllowance).toFixed(1)),
      source: 'osm_levels',
    };
  }

  const safeArea = Math.max(20, footprintAreaSqm);
  if (typology === 'panel_block') {
    const inferredFloors = safeArea > 900 ? 10 : safeArea > 500 ? 8 : 4;
    return {
      heightM: Number((inferredFloors * 2.95 + 1.0).toFixed(1)),
      source: 'heuristic_typology',
    };
  }

  if (typology === 'interwar') {
    const inferredFloors = safeArea > 700 ? 5 : 3;
    return {
      heightM: Number((inferredFloors * 3.4 + 1.5).toFixed(1)),
      source: 'heuristic_typology',
    };
  }

  if (typology === 'suburban') {
    return {
      heightM: safeArea > 220 ? 7.8 : 5.6,
      source: 'heuristic_typology',
    };
  }

  // Historic core fallback
  const inferredFloors = safeArea > 650 ? 3 : 2;
  return {
    heightM: Number((inferredFloors * 3.3 + 3.2).toFixed(1)),
    source: 'heuristic_typology',
  };
}

export function recommendArchitecture(constraints: PlannerConstraints): ArchitectureRecommendation {
  const warnings: string[] = [];
  const trackMap = Object.fromEntries(ARCHITECTURE_TRACKS.map((t) => [t.id, t])) as Record<
    ArchitectureTrack['id'],
    ArchitectureTrack
  >;

  let primaryId: ArchitectureTrack['id'] = 'track_a';
  let secondaryId: ArchitectureTrack['id'] = 'track_b';

  if (constraints.style === 'illustrated_pixel') {
    if (constraints.rotation === 'orbit_360') {
      warnings.push(
        'Continuous 360° rotation is incompatible with pre-rendered 2D pixel-art tile pyramids (Track C). Switch to Track B (real-time voxel/stylized Three.js) for true rotation, or accept 4 cardinal angles.'
      );
      primaryId = 'track_b';
      secondaryId = 'track_c';
    } else {
      primaryId = 'track_c';
      secondaryId = 'track_b';
    }
  } else if (constraints.style === 'voxel_diorama') {
    primaryId = 'track_b';
    secondaryId = 'track_a';
    if (constraints.scope === 'all_320_towns') {
      warnings.push(
        'Client-side voxel chunking across all 320 Romanian towns requires lazy per-town chunk streaming (2×2 km districts) rather than loading regional voxel meshes at once.'
      );
    }
  } else if (constraints.style === 'photorealistic') {
    if (constraints.scope !== 'single_core') {
      warnings.push(
        'Google Photorealistic 3D Tiles lack mesh coverage in most small and medium Romanian towns. Track A (Overture + OSM + FabDEM) is recommended for nationwide consistency.'
      );
      primaryId = 'track_a';
      secondaryId = 'track_d';
    } else {
      primaryId = 'track_d';
      secondaryId = 'track_a';
    }
  } else {
    primaryId = 'track_a';
    secondaryId = 'track_b';
  }

  if (constraints.rotation === 'orbit_360' && primaryId === 'track_c') {
    warnings.push('Pre-rendered tiles cannot orbit continuously; select Track A or Track B for smooth rotation.');
  }

  if (constraints.includeLiveTransit && constraints.scope === 'all_320_towns') {
    warnings.push(
      'Real-time GTFS-RT feeds are currently active primarily in major Romanian hubs (Bucharest TPBI, Cluj CTP, Brașov RATBV, Timișoara STPT). Smaller towns should fall back to static route polylines.'
    );
  }

  const dataPipelineTools = ['DuckDB (Overture GeoParquet)', 'Osmium / Geofabrik (.osm.pbf)'];
  if (constraints.includeTerrainRelief) {
    dataPipelineTools.push('GDAL / rio-rgbify (FabDEM 30m COG)');
  }
  if (primaryId === 'track_a') {
    dataPipelineTools.push('Tippecanoe -> PMTiles');
  } else if (primaryId === 'track_b') {
    dataPipelineTools.push('Python/Rust Voxel Quantizer -> Binary Chunks');
  } else if (primaryId === 'track_c') {
    dataPipelineTools.push('Headless Three.js/Blender + LoRA Inference + vips dzsave');
  } else {
    dataPipelineTools.push('3D Tileset Stream + ANCPI UAT Clipping');
  }

  const estimatedBuildWeeks =
    constraints.scope === 'single_core'
      ? '4–6 weeks'
      : constraints.scope === 'county_seats'
        ? '8–10 weeks'
        : '10–14 weeks';

  const monthlyHostingEstimate =
    primaryId === 'track_d'
      ? '$120–$450+ / mo (metered 3D Tiles API)'
      : constraints.scope === 'all_320_towns'
        ? '$15–$45 / mo (Cloudflare R2 + Workers)'
        : '$0–$15 / mo (Static CDN / Edge)';

  const clientGpuLoad: ArchitectureRecommendation['clientGpuLoad'] =
    primaryId === 'track_c' ? 'Low' : primaryId === 'track_d' ? 'High' : 'Moderate';

  return {
    primaryTrack: trackMap[primaryId],
    secondaryTrack: trackMap[secondaryId],
    warnings,
    estimatedBuildWeeks,
    dataPipelineTools,
    monthlyHostingEstimate,
    clientGpuLoad,
  };
}

export function generateProjectBriefMarkdown(
  constraints: PlannerConstraints,
  rec: ArchitectureRecommendation
): string {
  const scopeLabel: Record<TownScope, string> = {
    single_core: 'Single Historic Town Core (e.g., Brașov or Sibiu)',
    county_seats: '41 Romanian County Seats (Municipii Reședință de Județ)',
    all_320_towns: 'All 320 Romanian Cities & Towns (Full Urban Network)',
  };

  const rotationLabel: Record<RotationRequirement, string> = {
    orbit_360: 'Full 360° Continuous Orbit & Pitch',
    cardinal_4: '4 Cardinal Isometric Snap Angles (N/E/S/W)',
    static_ortho: 'Fixed 45° Isometric Panorama',
  };

  const warningBlock =
    rec.warnings.length > 0
      ? `\n### Architectural Caveats & Mitigations\n${rec.warnings.map((w) => `- ${w}`).join('\n')}\n`
      : '';

  return `# Project Brief: 3D Rotatable Rendered Maps for Romanian Towns

## 1. Objective & Scope
- **Target Geographic Scope**: ${scopeLabel[constraints.scope]}
- **Camera & Rotation Model**: ${rotationLabel[constraints.rotation]}
- **Primary Aesthetic Direction**: ${constraints.style.replace('_', ' ').toUpperCase()}
- **Terrain Relief (Carpathian/Valley DEM)**: ${constraints.includeTerrainRelief ? 'Enabled (FabDEM 30m bare-earth)' : 'Flat baseline'}
- **Live Civic Transit Layer**: ${constraints.includeLiveTransit ? 'Enabled (GTFS-RT where available, static GTFS fallback)' : 'Disabled'}

## 2. Recommended Architecture
- **Selected Track**: ${rec.primaryTrack.code} — ${rec.primaryTrack.name}
- **Reference Precedents**: ${rec.primaryTrack.referenceBasis}
- **Core Stack**: ${rec.primaryTrack.coreStack}
- **Secondary Fallback**: ${rec.secondaryTrack.code} — ${rec.secondaryTrack.name}
- **Estimated Delivery**: ${rec.estimatedBuildWeeks}
- **Estimated Hosting Cost**: ${rec.monthlyHostingEstimate}
- **Client GPU Profile**: ${rec.clientGpuLoad}
${warningBlock}
## 3. Romanian Open Geospatial Data Stack
1. **Building Footprints**: Overture Maps Foundation (Buildings theme GeoParquet) conflated with Geofabrik OpenStreetMap Romania.
2. **Height & Roof Synthesis**: Use OSM \`height\` / \`building:levels\` and Overture \`num_floors\` where present; apply INSSE SIRUTA building-epoch heuristics (pre-1945 pitched core vs. communist-era P+4/P+8/P+10 blocks) for missing tags.
3. **Terrain Relief**: Copernicus GLO-30 / FabDEM bare-earth DEM converted to Terrain-RGB or quantized meshes.
4. **Administrative Boundaries**: ANCPI Geoportal / INSPIRE UAT boundaries (OGL ROU 1.0) for exact Romanian town clipping.
5. **Transit Feeds (Optional)**: Bucharest TPBI/STB, Cluj-Napoca CTP, Brașov RATBV, Timișoara STPT GTFS / GTFS-RT.

## 4. Processing Pipeline
${rec.dataPipelineTools.map((tool, i) => `${i + 1}. ${tool}`).join('\n')}

## 5. Phased Execution Plan
- **Phase 1 (Weeks 1–3)**: Automated Overture + OSM + FabDEM ingestion & Romanian height-imputation validator.
- **Phase 2 (Weeks 4–6)**: Rotatable Three.js / MapLibre WebGL viewport, procedural pitched/flat roof generation, and instanced foliage.
- **Phase 3 (Weeks 7–9)**: Custom 3D hero landmarks per town, solar azimuth lighting rig, and raycast building metadata inspector.
- **Phase 4 (Weeks 10–12)**: Multi-town static PMTiles/chunk publishing to edge CDN, deep-link camera URLs, and mobile performance hardening.
`;
}
