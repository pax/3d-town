// Types of the scene contract v1 (docs/specs/scene-contract.md).
export type HeightMethod = 'override' | 'landmark_model' | 'osm_height' | 'osm_levels' | 'eubucco_estimate' | 'default';

export interface HomeCamera {
  bearing: number;
  tilt: number;
  zoom: number;
}

export interface SourceCredit {
  name: string;
  release?: string;
  licence?: string;
  credit: string;
  url?: string;
}

export interface Manifest {
  schema: number;
  id: string;
  name: string;
  built: string;
  size_m: number;
  buffer_m: number;
  home_camera: HomeCamera;
  files: { scene: { path: string }; buildings: { path: string } };
  sources: SourceCredit[];
  stats: { buildings: number; by_height_method: Record<string, number> };
}

export interface HeightSource {
  dataset?: string;
  id?: string;
  iou?: number;
  interval_m?: [number, number];
}

export interface Building {
  osm?: string;
  name?: string;
  kind: 'building' | 'landmark' | 'context';
  height_m: number;
  eave_m?: number;
  levels?: number | null;
  roof_shape?: string;
  height_method: HeightMethod | string;
  height_source?: HeightSource;
  centroid?: [number, number];
}

export interface BuildingsFile {
  schema: number;
  buildings: Record<string, Building>;
}

export type Overlay = 'none' | 'method';

export interface ViewState {
  town: string;
  bearing: number; // degrees, 0 = north up
  tilt: number; // degrees from the horizon
  zoom: number;
  cx: number; // scene x of the view centre
  cz: number; // scene z of the view centre
  selected: number | null; // fid
  overlay: Overlay;
}
