import * as THREE from 'three';
import { TOWN_PRESETS, type RenderMode, type TownId } from './reportData';
import { estimateBuildingHeight } from './architecturePlanner';

export interface BuildingMetadata {
  id: string;
  name: string;
  typology: string;
  levels: number;
  heightM: number;
  heightSource: 'osm_levels' | 'heuristic_typology';
  roofShape: 'gabled' | 'hipped' | 'flat' | 'dome';
  uatCode: string;
  district: string;
}

export interface TransitRouteAgent {
  mesh: THREE.Group;
  curve: THREE.CatmullRomCurve3;
  speed: number;
  offset: number;
  label: string;
}

export interface BuiltTownScene {
  rootGroup: THREE.Group;
  interactables: THREE.Object3D[];
  transitGroup: THREE.Group;
  transitAgents: TransitRouteAgent[];
  disposables: { geometries: THREE.BufferGeometry[]; materials: THREE.Material[]; textures: THREE.Texture[] };
}

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function groundHeightAt(townId: TownId, x: number, z: number, amplitude: number): number {
  const r = Math.sqrt(x * x + z * z);
  if (townId === 'brasov') {
    // Flat historic valley center, rising sharply toward Tampa hill (+Z, +X)
    const hillWeight = Math.max(0, (z + x * 0.45 - 6.5) / 14);
    const tampa = hillWeight * hillWeight * amplitude * 2.1;
    const ridge = Math.max(0, (r - 13) / 10) * Math.sin(x * 0.18 + z * 0.14) * amplitude * 0.35;
    return Math.max(-0.2, tampa + ridge);
  }
  if (townId === 'sibiu') {
    // Upper citadel terrace (z > -2) vs Cibin lower river terrace (z < -2)
    const terrace = (1 / (1 + Math.exp(-(z + 2.5) * 0.65))) * amplitude * 1.15;
    const riverDip = Math.exp(-Math.pow(z + 6.5, 2) / 5.5) * -0.42;
    return terrace + riverDip;
  }
  if (townId === 'cluj') {
    // Somes river valley at z ~ -4.5, Cetatuia hill north (-Z), Feleac slope south (+Z)
    const riverDip = Math.exp(-Math.pow(z + 4.5, 2) / 7) * -0.45;
    const northHill = Math.max(0, (-z - 7.5) / 10) * amplitude * 1.35;
    const southSlope = Math.max(0, (z - 7) / 11) * amplitude * 0.95;
    return riverDip + northHill + southSlope;
  }
  // Bucharest: Gentle Dambovita canal depression along z ~ 0.15 * x - 3.5
  const canalCenter = 0.18 * x - 4.2;
  const canalDip = Math.exp(-Math.pow(z - canalCenter, 2) / 3.2) * -0.35;
  return canalDip + Math.sin(x * 0.08) * Math.cos(z * 0.08) * amplitude * 0.18;
}

function createCartographicGroundTexture(baseHex: string, maxAnisotropy: number): THREE.CanvasTexture {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = baseHex;
    ctx.fillRect(0, 0, size, size);

    // Subtle paper grain
    const rand = mulberry32(9182);
    for (let i = 0; i < 4200; i++) {
      const gx = rand() * size;
      const gy = rand() * size;
      const alpha = rand() * 0.045;
      ctx.fillStyle = rand() > 0.5 ? `rgba(28,25,23,${alpha})` : `rgba(255,255,255,${alpha * 1.2})`;
      ctx.fillRect(gx, gy, 2, 2);
    }

    // Subtle cartographic coordinate grid
    ctx.strokeStyle = 'rgba(28, 25, 23, 0.065)';
    ctx.lineWidth = 1;
    const step = 64;
    for (let p = 0; p <= size; p += step) {
      ctx.beginPath();
      ctx.moveTo(p, 0);
      ctx.lineTo(p, size);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(0, p);
      ctx.lineTo(size, p);
      ctx.stroke();
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(6, 6);
  tex.anisotropy = maxAnisotropy;
  return tex;
}

function createGabledRoofGeometry(width: number, depth: number, ridgeHeight: number): THREE.BufferGeometry {
  const hw = width / 2;
  const hd = depth / 2;
  const shape = new THREE.Shape();
  shape.moveTo(-hw, 0);
  shape.lineTo(hw, 0);
  shape.lineTo(0, ridgeHeight);
  shape.closePath();

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: false,
    steps: 1,
  });
  geo.translate(0, 0, -hd);
  geo.computeVertexNormals();
  return geo;
}

function buildHeroLandmark(
  townId: TownId,
  baseY: number,
  materials: {
    stoneMat: THREE.Material;
    plasterMat: THREE.Material;
    roofMat: THREE.Material;
    copperMat: THREE.Material;
    plazaMat: THREE.Material;
  },
  disposables: BuiltTownScene['disposables']
): THREE.Group {
  const preset = TOWN_PRESETS[townId];
  const group = new THREE.Group();
  group.position.set(0, baseY, 0);

  // Civic square plinth (disjoint Y offset >= 0.025 to prevent Z-fighting)
  const plazaGeo = new THREE.CylinderGeometry(3.4, 3.6, 0.14, 24);
  disposables.geometries.push(plazaGeo);
  const plaza = new THREE.Mesh(plazaGeo, materials.plazaMat);
  plaza.position.y = 0.07;
  plaza.receiveShadow = true;
  group.add(plaza);

  const meta: BuildingMetadata = {
    id: `landmark-${townId}`,
    name: preset.landmarkName,
    typology: 'National Heritage Monument (LoD2 GlTF Target)',
    levels: Math.round(preset.landmarkHeightM / 4.5),
    heightM: preset.landmarkHeightM,
    heightSource: 'osm_levels',
    roofShape: townId === 'bucharest' ? 'dome' : 'gabled',
    uatCode: preset.uatCode,
    district: 'Centrul Istoric',
  };

  if (preset.landmarkType === 'civic_dome') {
    // Bucharest Ateneul Roman style circular peristyle + dome
    const podiumGeo = new THREE.CylinderGeometry(2.0, 2.2, 0.45, 24);
    const drumGeo = new THREE.CylinderGeometry(1.55, 1.65, 1.8, 24);
    const colGeo = new THREE.CylinderGeometry(0.11, 0.13, 1.5, 10);
    const domePoints = [
      new THREE.Vector2(0, 1.15),
      new THREE.Vector2(0.55, 1.05),
      new THREE.Vector2(1.15, 0.72),
      new THREE.Vector2(1.58, 0.05),
      new THREE.Vector2(1.58, 0),
    ];
    const domeGeo = new THREE.LatheGeometry(domePoints, 24);
    const lanternGeo = new THREE.CylinderGeometry(0.24, 0.3, 0.55, 12);
    const porticoGeo = new THREE.BoxGeometry(1.4, 1.45, 1.0);
    const pedimentGeo = createGabledRoofGeometry(1.5, 1.05, 0.5);

    disposables.geometries.push(podiumGeo, drumGeo, colGeo, domeGeo, lanternGeo, porticoGeo, pedimentGeo);

    const podium = new THREE.Mesh(podiumGeo, materials.stoneMat);
    podium.position.y = 0.32;
    podium.castShadow = true;
    podium.receiveShadow = true;
    group.add(podium);

    const drum = new THREE.Mesh(drumGeo, materials.plasterMat);
    drum.position.y = 1.4;
    drum.castShadow = true;
    drum.receiveShadow = true;
    group.add(drum);

    for (let i = 0; i < 10; i++) {
      const angle = (i / 10) * Math.PI * 2;
      const col = new THREE.Mesh(colGeo, materials.stoneMat);
      col.position.set(Math.cos(angle) * 1.78, 1.25, Math.sin(angle) * 1.78);
      col.castShadow = true;
      group.add(col);
    }

    const dome = new THREE.Mesh(domeGeo, materials.copperMat);
    dome.position.y = 2.3;
    dome.castShadow = true;
    group.add(dome);

    const lantern = new THREE.Mesh(lanternGeo, materials.copperMat);
    lantern.position.y = 3.55;
    lantern.castShadow = true;
    group.add(lantern);

    const portico = new THREE.Mesh(porticoGeo, materials.plasterMat);
    portico.position.set(0, 1.25, 1.85);
    portico.castShadow = true;
    group.add(portico);

    const pediment = new THREE.Mesh(pedimentGeo, materials.roofMat);
    pediment.position.set(0, 1.98, 1.85);
    pediment.castShadow = true;
    group.add(pediment);
  } else {
    // Transylvanian Gothic/Citadel church + bell tower (Brasov / Sibiu / Cluj)
    const naveGeo = new THREE.BoxGeometry(2.1, 1.65, 3.6);
    const naveRoofGeo = createGabledRoofGeometry(2.25, 3.7, 1.1);
    const towerBaseGeo = new THREE.BoxGeometry(1.05, 3.3, 1.05);
    const belfryGeo = new THREE.BoxGeometry(1.18, 0.65, 1.18);
    const spireGeo = new THREE.ConeGeometry(0.68, 2.0, 4);
    const buttressGeo = new THREE.BoxGeometry(0.28, 1.35, 0.36);

    disposables.geometries.push(naveGeo, naveRoofGeo, towerBaseGeo, belfryGeo, spireGeo, buttressGeo);

    const nave = new THREE.Mesh(naveGeo, materials.stoneMat);
    nave.position.set(0, 0.96, 0.25);
    nave.castShadow = true;
    nave.receiveShadow = true;
    group.add(nave);

    const naveRoof = new THREE.Mesh(naveRoofGeo, materials.roofMat);
    naveRoof.position.set(0, 1.78, 0.25);
    naveRoof.castShadow = true;
    group.add(naveRoof);

    const tower = new THREE.Mesh(towerBaseGeo, materials.stoneMat);
    tower.position.set(0, 1.78, -1.65);
    tower.castShadow = true;
    tower.receiveShadow = true;
    group.add(tower);

    const belfry = new THREE.Mesh(belfryGeo, materials.plasterMat);
    belfry.position.set(0, 3.6, -1.65);
    belfry.castShadow = true;
    group.add(belfry);

    const spire = new THREE.Mesh(spireGeo, materials.copperMat);
    spire.rotation.y = Math.PI / 4;
    spire.position.set(0, 4.9, -1.65);
    spire.castShadow = true;
    group.add(spire);

    // 4 architectural buttresses along nave sides
    for (const side of [-1, 1]) {
      for (const zOff of [-0.7, 0.8]) {
        const buttress = new THREE.Mesh(buttressGeo, materials.stoneMat);
        buttress.position.set(side * 1.12, 0.8, zOff);
        buttress.castShadow = true;
        group.add(buttress);
      }
    }
  }

  group.traverse((child) => {
    if ((child as THREE.Mesh).isMesh) {
      child.userData.buildingMeta = meta;
    }
  });

  return group;
}

export function buildTownScene(
  townId: TownId,
  renderMode: RenderMode,
  maxAnisotropy: number
): BuiltTownScene {
  const preset = TOWN_PRESETS[townId];
  const rootGroup = new THREE.Group();
  const interactables: THREE.Object3D[] = [];
  const transitGroup = new THREE.Group();
  const transitAgents: TransitRouteAgent[] = [];
  const disposables: BuiltTownScene['disposables'] = {
    geometries: [],
    materials: [],
    textures: [],
  };

  // 1. Ground Terrain Mesh (Extended 44x44 world slice so perimeter never looks like a tiny square floating box)
  const terrainSize = 44;
  const segments = 64;
  const terrainGeo = new THREE.PlaneGeometry(terrainSize, terrainSize, segments, segments);
  terrainGeo.rotateX(-Math.PI / 2);
  const posAttr = terrainGeo.attributes.position;
  for (let i = 0; i < posAttr.count; i++) {
    const x = posAttr.getX(i);
    const z = posAttr.getZ(i);
    const y = groundHeightAt(townId, x, z, preset.terrainAmplitude);
    posAttr.setY(i, y);
  }
  terrainGeo.computeVertexNormals();
  disposables.geometries.push(terrainGeo);

  const groundTex = createCartographicGroundTexture(preset.groundTint, maxAnisotropy);
  disposables.textures.push(groundTex);

  const terrainMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    map: groundTex,
    roughness: 0.92,
    metalness: 0.02,
  });
  disposables.materials.push(terrainMat);

  const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
  terrainMesh.receiveShadow = true;
  rootGroup.add(terrainMesh);

  // Subtle plinth skirt below terrain so rotated angles show solid geological cross-section
  const skirtGeo = new THREE.BoxGeometry(terrainSize, 1.4, terrainSize);
  const skirtMat = new THREE.MeshStandardMaterial({
    color: '#bdb4a4',
    roughness: 0.95,
    metalness: 0.0,
  });
  disposables.geometries.push(skirtGeo);
  disposables.materials.push(skirtMat);
  const skirtMesh = new THREE.Mesh(skirtGeo, skirtMat);
  skirtMesh.position.y = -0.95;
  skirtMesh.receiveShadow = true;
  rootGroup.add(skirtMesh);

  // 1b. Subtle Cobble / Asphalt Main Avenues following terrain height (disjoint Y offset >= 0.03)
  const roadMat = new THREE.MeshStandardMaterial({
    color: '#b6aea0',
    roughness: 0.9,
    metalness: 0.02,
  });
  disposables.materials.push(roadMat);
  const buildRoadStrip = (axis: 'x' | 'z') => {
    const pts: THREE.Vector3[] = [];
    for (let s = -18; s <= 18; s += 2) {
      const rx = axis === 'x' ? s : 0;
      const rz = axis === 'z' ? s : 0;
      pts.push(new THREE.Vector3(rx, groundHeightAt(townId, rx, rz, preset.terrainAmplitude) + 0.04, rz));
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const geo = new THREE.TubeGeometry(curve, 36, 0.72, 4, false);
    geo.scale(1, 0.06, 1);
    disposables.geometries.push(geo);
    const mesh = new THREE.Mesh(geo, roadMat);
    mesh.receiveShadow = true;
    rootGroup.add(mesh);
  };
  buildRoadStrip('x');
  buildRoadStrip('z');

  // 2. River / Canal Ribbon (offset cleanly above river channel)
  if (townId !== 'brasov') {
    const riverPoints: THREE.Vector3[] = [];
    for (let x = -21; x <= 21; x += 3) {
      const z =
        townId === 'bucharest'
          ? 0.18 * x - 4.2 + Math.sin(x * 0.14) * 0.7
          : townId === 'cluj'
            ? -4.5 + Math.sin(x * 0.15) * 0.8
            : -6.5 + Math.cos(x * 0.12) * 0.6;
      const y = groundHeightAt(townId, x, z, preset.terrainAmplitude) + 0.14;
      riverPoints.push(new THREE.Vector3(x, y, z));
    }
    const riverCurve = new THREE.CatmullRomCurve3(riverPoints);
    const riverGeo = new THREE.TubeGeometry(riverCurve, 40, 0.72, 6, false);
    riverGeo.scale(1, 0.14, 1);
    const riverMat = new THREE.MeshStandardMaterial({
      color: '#4e7999',
      roughness: 0.18,
      metalness: 0.12,
    });
    disposables.geometries.push(riverGeo);
    disposables.materials.push(riverMat);
    const riverMesh = new THREE.Mesh(riverGeo, riverMat);
    riverMesh.receiveShadow = true;
    rootGroup.add(riverMesh);
  }

  // 3. Shared Architectural PBR Materials
  const stoneMat = new THREE.MeshStandardMaterial({
    color: '#d4cab9',
    roughness: 0.84,
    metalness: 0.04,
  });
  const plasterMat = new THREE.MeshStandardMaterial({
    color: '#f2ede4',
    roughness: 0.78,
    metalness: 0.02,
  });
  const terracottaMat = new THREE.MeshStandardMaterial({
    color: preset.roofAccent,
    roughness: 0.62,
    metalness: 0.05,
  });
  const slateMat = new THREE.MeshStandardMaterial({
    color: '#475569',
    roughness: 0.52,
    metalness: 0.18,
  });
  const copperMat = new THREE.MeshStandardMaterial({
    color: '#3f766a',
    roughness: 0.34,
    metalness: 0.55,
  });
  const plazaMat = new THREE.MeshStandardMaterial({
    color: '#c4bba9',
    roughness: 0.88,
    metalness: 0.02,
  });
  const modernistMat = new THREE.MeshStandardMaterial({
    color: '#c7c8ce',
    roughness: 0.7,
    metalness: 0.08,
  });

  disposables.materials.push(
    stoneMat,
    plasterMat,
    terracottaMat,
    slateMat,
    copperMat,
    plazaMat,
    modernistMat
  );

  // 4. Hero Landmark Group at Center
  const centerY = groundHeightAt(townId, 0, 0, preset.terrainAmplitude);
  const landmarkGroup = buildHeroLandmark(
    townId,
    centerY,
    { stoneMat, plasterMat, roofMat: townId === 'brasov' ? slateMat : terracottaMat, copperMat, plazaMat },
    disposables
  );
  rootGroup.add(landmarkGroup);
  landmarkGroup.traverse((c) => {
    if ((c as THREE.Mesh).isMesh) interactables.push(c);
  });

  // 5. Urban Building Stock (Vector/Isometric vs Voxel Mode)
  const rand = mulberry32(
    townId === 'brasov' ? 101 : townId === 'sibiu' ? 202 : townId === 'cluj' ? 303 : 404
  );

  interface PlacedBuilding {
    x: number;
    z: number;
    w: number;
    d: number;
    h: number;
    rotY: number;
    typology: 'historic_core' | 'interwar' | 'panel_block' | 'suburban';
    roofShape: 'gabled' | 'flat';
    meta: BuildingMetadata;
  }

  const buildings: PlacedBuilding[] = [];
  const streetNames =
    townId === 'brasov'
      ? ['Str. Republicii', 'Str. Michael Weiss', 'Str. Mureșenilor', 'B-dul Eroilor', 'Str. Castelului']
      : townId === 'sibiu'
        ? ['Str. Nicolae Bălcescu', 'Piața Mică', 'Str. Mitropoliei', 'Str. Ocnei', 'B-dul Victoriei']
        : townId === 'cluj'
          ? ['Str. Memorandumului', 'B-dul Eroilor', 'Str. Napoca', 'Str. Horea', 'Calea Dorobanților']
          : ['Calea Victoriei', 'B-dul Magheru', 'Str. Lipscani', 'B-dul Regina Elisabeta', 'B-dul Unirii'];

  const gridRange = 16;
  let bIndex = 0;

  for (let gx = -gridRange; gx <= gridRange; gx += 2.65) {
    for (let gz = -gridRange; gz <= gridRange; gz += 2.65) {
      const dist = Math.sqrt(gx * gx + gz * gz);
      if (dist < 4.1 || dist > 17.5) continue;
      // Leave boulevard / river corridors open
      if (Math.abs(gx) < 1.15 || Math.abs(gz) < 1.15) continue;
      if (townId === 'cluj' && Math.abs(gz + 4.5) < 1.6) continue;
      if (townId === 'sibiu' && Math.abs(gz + 6.5) < 1.5) continue;
      if (townId === 'bucharest' && Math.abs(gz - (0.18 * gx - 4.2)) < 1.7) continue;
      if (townId === 'brasov' && gz + gx * 0.45 > 11.5) continue; // Keep Tampa forested

      if (rand() < 0.22) continue; // Courtyards & squares

      const jitterX = gx + (rand() - 0.5) * 0.65;
      const jitterZ = gz + (rand() - 0.5) * 0.65;
      const isCore = dist < 9.5;
      const typology: PlacedBuilding['typology'] = isCore
        ? townId === 'bucharest'
          ? 'interwar'
          : 'historic_core'
        : rand() > 0.45
          ? 'panel_block'
          : 'suburban';

      const w = typology === 'panel_block' ? 1.5 + rand() * 0.9 : 1.05 + rand() * 0.75;
      const d = typology === 'panel_block' ? 1.15 + rand() * 0.65 : 1.05 + rand() * 0.75;
      const footprintAreaSqm = Math.round(w * d * 190);
      const hasOsmLevels = rand() > 0.3;
      const explicitLevels = hasOsmLevels
        ? typology === 'panel_block'
          ? 4 + Math.floor(rand() * 6)
          : typology === 'interwar'
            ? 3 + Math.floor(rand() * 4)
            : 2 + Math.floor(rand() * 2)
        : null;

      const heightEst = estimateBuildingHeight(footprintAreaSqm, explicitLevels, typology);
      const sceneH = Math.max(0.75, heightEst.heightM * 0.095);
      const roofShape: PlacedBuilding['roofShape'] =
        typology === 'panel_block' || (townId === 'bucharest' && rand() > 0.35) ? 'flat' : 'gabled';

      bIndex += 1;
      const street = streetNames[bIndex % streetNames.length];
      buildings.push({
        x: jitterX,
        z: jitterZ,
        w,
        d,
        h: sceneH,
        rotY: isCore ? (rand() - 0.5) * 0.14 : Math.floor(rand() * 2) * (Math.PI / 2) * 0.06,
        typology,
        roofShape,
        meta: {
          id: `bldg-${townId}-${bIndex}`,
          name: `${street} nr. ${10 + ((bIndex * 3) % 88)}`,
          typology:
            typology === 'historic_core'
              ? 'Historic Urban Core (Pitched)'
              : typology === 'interwar'
                ? 'Interwar Civic / Art Deco'
                : typology === 'panel_block'
                  ? 'Collective Housing Block (P+4/P+8)'
                  : 'Low-Rise Residential',
          levels: explicitLevels ?? Math.max(1, Math.round(heightEst.heightM / 3.1)),
          heightM: heightEst.heightM,
          heightSource: heightEst.source,
          roofShape,
          uatCode: preset.uatCode,
          district: isCore ? 'Centrul Istoric' : 'Zona Periurbană',
        },
      });
    }
  }

  if (renderMode === 'voxel') {
    // Quantize buildings into crisp 0.42-unit voxel blocks (warsaw-vibe-voxel style)
    const voxelSize = 0.44;
    const voxelGeo = new THREE.BoxGeometry(voxelSize * 0.96, voxelSize * 0.96, voxelSize * 0.96);
    const voxelMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.72,
      metalness: 0.04,
    });
    disposables.geometries.push(voxelGeo);
    disposables.materials.push(voxelMat);

    const voxelEntries: { x: number; y: number; z: number; color: THREE.Color; meta: BuildingMetadata }[] = [];
    const wallColors = [new THREE.Color('#eae3d5'), new THREE.Color('#dfd7c7'), new THREE.Color('#d2cec7')];
    const roofColor = new THREE.Color(preset.roofAccent);
    const flatRoofColor = new THREE.Color('#94a3b8');

    for (const b of buildings) {
      const baseY = groundHeightAt(townId, b.x, b.z, preset.terrainAmplitude);
      const nx = Math.max(2, Math.round(b.w / voxelSize));
      const nz = Math.max(2, Math.round(b.d / voxelSize));
      const ny = Math.max(2, Math.round(b.h / voxelSize));
      const wallCol = wallColors[Math.floor(rand() * wallColors.length)];

      for (let ix = 0; ix < nx; ix++) {
        for (let iz = 0; iz < nz; iz++) {
          for (let iy = 0; iy < ny; iy++) {
            // Only hollow outer shell for performance
            const isShell = ix === 0 || ix === nx - 1 || iz === 0 || iz === nz - 1 || iy === ny - 1;
            if (!isShell) continue;
            const vx = b.x + (ix - (nx - 1) / 2) * voxelSize;
            const vz = b.z + (iz - (nz - 1) / 2) * voxelSize;
            const vy = baseY + (iy + 0.5) * voxelSize;
            const isTop = iy === ny - 1;
            voxelEntries.push({
              x: vx,
              y: vy,
              z: vz,
              color: isTop ? (b.roofShape === 'gabled' ? roofColor : flatRoofColor) : wallCol,
              meta: b.meta,
            });
          }
        }
      }
    }

    const instMesh = new THREE.InstancedMesh(voxelGeo, voxelMat, voxelEntries.length);
    instMesh.castShadow = true;
    instMesh.receiveShadow = true;
    const dummy = new THREE.Object3D();
    voxelEntries.forEach((v, idx) => {
      dummy.position.set(v.x, v.y, v.z);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      instMesh.setMatrixAt(idx, dummy.matrix);
      instMesh.setColorAt(idx, v.color);
    });
    instMesh.instanceMatrix.needsUpdate = true;
    if (instMesh.instanceColor) instMesh.instanceColor.needsUpdate = true;
    instMesh.computeBoundingSphere();
    instMesh.userData.instanceMetas = voxelEntries.map((v) => v.meta);
    rootGroup.add(instMesh);
    interactables.push(instMesh);
  } else {
    // Vector / Isometric PBR architectural extrusions with pitched & flat roofs
    const unitBoxGeo = new THREE.BoxGeometry(1, 1, 1);
    const unitRoofGeo = createGabledRoofGeometry(1.06, 1.04, 0.44);
    disposables.geometries.push(unitBoxGeo, unitRoofGeo);

    const wallShades = [
      new THREE.MeshStandardMaterial({ color: '#ece5d8', roughness: 0.8, metalness: 0.02 }),
      new THREE.MeshStandardMaterial({ color: '#e2dacb', roughness: 0.82, metalness: 0.03 }),
      new THREE.MeshStandardMaterial({ color: '#d7d5d1', roughness: 0.72, metalness: 0.06 }),
    ];
    disposables.materials.push(...wallShades);

    for (let i = 0; i < buildings.length; i++) {
      const b = buildings[i];
      const baseY = groundHeightAt(townId, b.x, b.z, preset.terrainAmplitude);
      const bGroup = new THREE.Group();
      bGroup.position.set(b.x, baseY, b.z);
      bGroup.rotation.y = b.rotY;

      const mat = b.typology === 'panel_block' ? modernistMat : wallShades[i % wallShades.length];
      const body = new THREE.Mesh(unitBoxGeo, mat);
      body.scale.set(b.w, b.h, b.d);
      body.position.y = b.h / 2;
      body.castShadow = true;
      body.receiveShadow = true;
      body.userData.buildingMeta = b.meta;
      bGroup.add(body);
      interactables.push(body);

      if (b.roofShape === 'gabled') {
        const roof = new THREE.Mesh(unitRoofGeo, terracottaMat);
        roof.scale.set(b.w, b.w * 0.9, b.d);
        roof.position.y = b.h;
        roof.castShadow = true;
        roof.userData.buildingMeta = b.meta;
        bGroup.add(roof);
        interactables.push(roof);
      } else {
        // Modernist penthouse / parapet cap
        const cap = new THREE.Mesh(unitBoxGeo, slateMat);
        cap.scale.set(b.w * 0.78, 0.14, b.d * 0.78);
        cap.position.y = b.h + 0.07;
        cap.castShadow = true;
        cap.userData.buildingMeta = b.meta;
        bGroup.add(cap);
      }

      rootGroup.add(bGroup);
    }
  }

  // 6. Instanced Carpathian Trees & Urban Parks (> 20 instances -> InstancedMesh)
  const treeCount = townId === 'brasov' ? 140 : 85;
  const trunkGeo = new THREE.CylinderGeometry(0.06, 0.09, 0.35, 6);
  trunkGeo.translate(0, 0.175, 0);
  const crownGeo =
    renderMode === 'voxel'
      ? new THREE.BoxGeometry(0.45, 0.7, 0.45)
      : new THREE.ConeGeometry(0.32, 0.85, 7);
  crownGeo.translate(0, 0.65, 0);

  const trunkMat = new THREE.MeshStandardMaterial({ color: '#6b4f3a', roughness: 0.9, metalness: 0.0 });
  const crownMat = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.82, metalness: 0.0 });
  disposables.geometries.push(trunkGeo, crownGeo);
  disposables.materials.push(trunkMat, crownMat);

  const trunkInst = new THREE.InstancedMesh(trunkGeo, trunkMat, treeCount);
  const crownInst = new THREE.InstancedMesh(crownGeo, crownMat, treeCount);
  trunkInst.castShadow = true;
  crownInst.castShadow = true;
  crownInst.receiveShadow = true;

  const treeDummy = new THREE.Object3D();
  const treePalette = [new THREE.Color('#4a6b48'), new THREE.Color('#3b5a3d'), new THREE.Color('#5a7a4f')];
  let placedTrees = 0;

  for (let attempt = 0; attempt < 420 && placedTrees < treeCount; attempt++) {
    const tx =
      townId === 'brasov' && attempt % 2 === 0
        ? 4 + rand() * 15
        : (rand() - 0.5) * 36;
    const tz =
      townId === 'brasov' && attempt % 2 === 0
        ? 7 + rand() * 12
        : (rand() - 0.5) * 36;

    const distCenter = Math.sqrt(tx * tx + tz * tz);
    if (distCenter < 3.8) continue;
    // Skip main avenues
    if (Math.abs(tx) < 1.2 || Math.abs(tz) < 1.2) continue;
    // Skip close to any building
    const collides = buildings.some((b) => Math.abs(b.x - tx) < 1.25 && Math.abs(b.z - tz) < 1.25);
    if (collides) continue;

    const ty = groundHeightAt(townId, tx, tz, preset.terrainAmplitude);
    const scaleJitter = 0.85 + rand() * 0.3;
    treeDummy.position.set(tx, ty, tz);
    treeDummy.rotation.y = rand() * Math.PI * 2;
    treeDummy.scale.setScalar(scaleJitter);
    treeDummy.updateMatrix();

    trunkInst.setMatrixAt(placedTrees, treeDummy.matrix);
    crownInst.setMatrixAt(placedTrees, treeDummy.matrix);
    crownInst.setColorAt(placedTrees, treePalette[placedTrees % treePalette.length]);
    placedTrees++;
  }

  trunkInst.count = placedTrees;
  crownInst.count = placedTrees;
  trunkInst.instanceMatrix.needsUpdate = true;
  crownInst.instanceMatrix.needsUpdate = true;
  if (crownInst.instanceColor) crownInst.instanceColor.needsUpdate = true;
  trunkInst.computeBoundingSphere();
  crownInst.computeBoundingSphere();

  rootGroup.add(trunkInst);
  rootGroup.add(crownInst);

  // 7. Live Transit Corridors & Animated Vehicles (mnml.ro/stb + smallsf.com inspired)
  const routeDefs: { pts: [number, number][]; color: string; label: string; speed: number }[] = [
    {
      pts: [
        [-16, -0.45],
        [-5, -0.45],
        [-3.8, -3.5],
        [3.8, -3.5],
        [5, -0.45],
        [16, -0.45],
      ],
      color: '#1e3a8a',
      label: `${preset.transitAgency} · Linia 1`,
      speed: 0.045,
    },
    {
      pts: [
        [-0.45, -16],
        [-0.45, -4.5],
        [3.8, 0],
        [-0.45, 4.5],
        [-0.45, 16],
      ],
      color: '#9a3412',
      label: `${preset.transitAgency} · Linia 41`,
      speed: 0.036,
    },
  ];

  const vehicleBodyGeo = new THREE.BoxGeometry(0.32, 0.22, 0.68);
  const vehicleRoofGeo = new THREE.BoxGeometry(0.24, 0.07, 0.44);
  const lineGlowMat = new THREE.MeshBasicMaterial({ color: '#1e3a8a', transparent: true, opacity: 0.38 });
  disposables.geometries.push(vehicleBodyGeo, vehicleRoofGeo);
  disposables.materials.push(lineGlowMat);

  routeDefs.forEach((route) => {
    const curvePts = route.pts.map(
      ([rx, rz]) => new THREE.Vector3(rx, groundHeightAt(townId, rx, rz, preset.terrainAmplitude) + 0.12, rz)
    );
    const curve = new THREE.CatmullRomCurve3(curvePts, false, 'catmullrom', 0.25);
    const railGeo = new THREE.TubeGeometry(curve, 48, 0.055, 5, false);
    const railMat = new THREE.MeshBasicMaterial({ color: route.color, transparent: true, opacity: 0.42 });
    disposables.geometries.push(railGeo);
    disposables.materials.push(railMat);
    const railMesh = new THREE.Mesh(railGeo, railMat);
    transitGroup.add(railMesh);

    const vMat = new THREE.MeshStandardMaterial({ color: route.color, roughness: 0.35, metalness: 0.2 });
    const vRoofMat = new THREE.MeshStandardMaterial({ color: '#f8fafc', roughness: 0.4, metalness: 0.1 });
    disposables.materials.push(vMat, vRoofMat);

    for (let k = 0; k < 2; k++) {
      const vGroup = new THREE.Group();
      const body = new THREE.Mesh(vehicleBodyGeo, vMat);
      body.position.y = 0.13;
      body.castShadow = true;
      const roof = new THREE.Mesh(vehicleRoofGeo, vRoofMat);
      roof.position.y = 0.27;
      vGroup.add(body, roof);
      transitGroup.add(vGroup);

      transitAgents.push({
        mesh: vGroup,
        curve,
        speed: route.speed,
        offset: k * 0.5,
        label: route.label,
      });
    }
  });

  rootGroup.add(transitGroup);

  return {
    rootGroup,
    interactables,
    transitGroup,
    transitAgents,
    disposables,
  };
}
