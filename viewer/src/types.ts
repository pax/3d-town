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
  licence_url?: string;
  /** What the pipeline changed in this source (v1.2). */
  changes?: string;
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
  /** Licence of the whole release (v1.2). Old releases have none. */
  licence?: string;
  licence_url?: string;
  sources: SourceCredit[];
  stats: { buildings: number; by_height_method: Record<string, number> };
}

export interface HeightSource {
  dataset?: string;
  id?: string;
  iou?: number;
  interval_m?: [number, number];
  /** Pipeline details that the card does not show. */
  tag?: string;
  rule?: string;
  n?: number;
}

export interface Building {
  osm?: string;
  name?: string;
  kind: 'building' | 'landmark' | 'context';
  height_m: number;
  eave_m?: number;
  /** Roof pitch after the height fit, degrees (v1.2, optional). */
  roof_pitch_deg?: number;
  /** Plinth: floor height above the lowest wall point, metres (v1.2, optional). */
  floor_m?: number;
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
  selectedOsm?: string | null; // OSM reference of the selection; written to the link instead of the fid
  overlay: Overlay;
}
