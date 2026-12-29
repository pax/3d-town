// Types of the scene contract (docs/specs/scene-contract.md): schema 1 (one scene.glb) and schema 2 (tiles).
export type HeightMethod = 'override' | 'landmark_model' | 'osm_height' | 'osm_levels' | 'eubucco_estimate' | 'eubucco_area' | 'open_buildings' | 'default';

export interface HomeCamera {
  bearing: number;
  tilt: number;
  zoom: number;
  /** Scene contract v2.31: the ground point [x, z] of the home view and the start of the orbit target. Default: the origin. */
  target?: [number, number];
}

/** A named view of the town menu (contract v2.24). `cx` and `cz` are local metres, as in the link key `c=`. */
export interface NamedView extends HomeCamera {
  id: string;
  name: string;
  cx: number;
  cz: number;
  /** v2.70: the view is also a link in the row under the title. */
  link?: boolean;
}

export interface SourceCredit {
  name: string;
  release?: string;
  licence?: string;
  licence_url?: string;
  /** What the pipeline changed in this source (v1.2). */
  changes?: string;
  caveat?: string;
  credit: string;
  url?: string;
}

export interface Manifest {
  schema: number;
  id: string;
  name: string;
  built: string;
  /** The scene origin: `elevation` is the height above sea level of scene y = 0 (metres). */
  origin?: { elevation?: number; lon?: number; lat?: number; east?: number; north?: number; crs?: string };
  /** Scene contract v2.31: `area` is a mountain scene. Absent: a town. */
  kind?: 'area';
  roads?: { style: 'detailed' }; // brief 107 (experiment): the release carries the layers roads_top and road_marks
  /** The side of a square scene, or `[width, depth]` of a rectangle (scene contract v2.38). */
  size_m: number | [number, number];
  buffer_m: number;
  home_camera: HomeCamera;
  /** v2.24: named views for the town menu, and the camera of the thumbnail (used by the thumbnail script only). */
  views?: NamedView[];
  /** v2.48: tokens of the link key `l=` for a link that has no `l=`. */
  default_layers?: string[];
  thumb_camera?: HomeCamera & { cx?: number; cz?: number };
  /** Schema 1 has `scene`; schema 2 has `overview` and `tiles`. */
  files: {
    scene?: { path: string };
    overview?: { path: string; bytes?: number; gzip_bytes?: number };
    buildings: { path: string; bytes?: number };
    info?: { path: string; bytes?: number; gzip_bytes?: number };
    /** Scene contract v2.63: the named streets. Loaded after the first view. */
    streets?: { path: string; bytes?: number; gzip_bytes?: number };
    layers?: { path: string; bytes?: number; gzip_bytes?: number };
    /** Scene contract v2.36 (area scene): the overview terrain as a height grid, and the land cover texture as a PNG. The GLB has no `ovt_` nodes then. */
    overview_terrain?: { path: string; bytes?: number; gzip_bytes?: number; n?: number; ny?: number; cell_m?: number };
    overview_cover?: { path: string; bytes?: number; gzip_bytes?: number; mpp?: number; size?: number | [number, number] };
    /** Scene contract v2.34: the historical photos. */
    photos?: { path: string; bytes?: number; gzip_bytes?: number };
    /** Scene contract v2.31: the routes and the places of an area scene. */
    routes?: { path: string; bytes?: number; gzip_bytes?: number };
    places?: { path: string; bytes?: number; gzip_bytes?: number };
    /** Scene contract v2.35: the ground photo of an area scene (`aerial: {ground_photo: true}`): a WebP over the box `box` = [x0, z0, x1, z1] in scene metres, row 0 = the north edge. Loaded on first use. */
    ortho?: {
      path: string;
      bytes?: number;
      px_m?: number;
      size?: number;
      box?: number[];
      /** Brief 105 (trial): a photo for each detail tile, on the tile square; a tile without photo has no entry. */
      tiles?: { px_m: number; files: Record<string, { path: string; bytes?: number; sha256?: string }> };
    };
    /** Scene contract v2.31: the owner's own tracks (private; never in a public release). */
    tracks?: { path: string; bytes?: number; gzip_bytes?: number; sha256?: string; private?: boolean };
  };
  /** Scene contract v2.37 (area scene): the tiles hold no forest tree; the viewer scatters them with this rule. Absent: the tiles hold their trees (`forest_trees`). */
  forest?: { mode: 'viewer'; spacing_m: number; seed: number; cap_per_tile: number };
  /** Schema 2: square tiles of the detailed scene. Bounds are scene coordinates [x0, z0, x1, z1]. */
  tiles?: {
    tile_m: number;
    grid: [number, number];
    list: { id: string; i: number; j: number; bounds: [number, number, number, number]; path: string; bytes: number; gzip_bytes?: number }[];
  };
  /** Licence of the whole release (v1.2). Old releases have none. */
  licence?: string;
  licence_url?: string;
  sources: SourceCredit[];
  stats: { buildings: number; by_height_method: Record<string, number>; aerial?: { trees_green?: { trees_kept?: number; tint_png_bytes?: number } } };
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
  /** OSM reference; null for a building that comes from EUBUCCO only (v1.3). */
  osm?: string | null;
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
  /** Roof colour taken from the aerial image (v2.9, optional): `#rrggbb` of the scene, its family and the method. Absent: palette colour. */
  roof_colour?: string;
  roof_family?: string;
  roof_source?: { method: string; px?: number; score?: number };
  /** The palette colour of the same roof without the aerial stage (v2.20, optional): the roof switch shows it. */
  roof_palette?: string;
  centroid?: [number, number];
  /** Schema 2: the tile that holds the building. */
  tile?: string | null;
  /** OSM id of the outline when this record is one piece of a building with parts (v2.7, optional). Key of `groups`. */
  parent?: string;
}

/** A building with parts (v2.7): the pieces of one OSM outline. The key in `groups` is the OSM id of the outline. */
export interface Group {
  name: string | null;
  kind: string;
  /** Height of the tallest piece (the top of the building). */
  height_m: number;
  /** `fid` of the tallest piece: a link to the group opens at this piece. */
  top: number;
  /** `fid` of the piece with the largest footprint (v2.8, optional): the card shows its height and source. Absent: `top`. */
  main?: number;
  /** Height of that piece (v2.8, optional). Absent: `height_m`. */
  main_height_m?: number;
  /** Every piece, by `fid`. */
  fids: number[];
}

export interface BuildingsFile {
  schema: number;
  buildings: Record<string, Building>;
  /** Buildings with parts (v2.7). Old releases have none. */
  groups?: Record<string, Group>;
}

export type Overlay = 'none' | 'method' | 'colour';

/** The switches of the display menu that a link can turn off (v2.20): roofs from the palette, no aerial trees, no aerial yard green. */
export type AerialOff = 'roof' | 'trees' | 'green';

export type Look = 'normal' | 'mesh' | 'clay';

export interface ViewState {
  town: string;
  bearing: number; // degrees, 0 = north up
  tilt: number; // degrees from the horizon
  zoom: number;
  cx: number; // scene x of the view centre
  cz: number; // scene z of the view centre
  selected: number | null; // fid
  selectedOsm?: string | null; // OSM reference of the selection; written to the link instead of the fid
  group?: string | null; // OSM id of the selected group (a building with parts), or null: `selected` is then the whole selection
  overlay: Overlay;
  /** Aerial switches that are off. Absent or empty: all on. */
  off?: AerialOff[];
  /** Route layers that are off (area scene, `l=`). Absent or empty: all on. */
  layersOff?: ('hiking' | 'bike' | 'piste' | 'lift')[];
  /** The look of the model (contract v2.51): `mesh` = own colours and edges, `clay` = one pale tone and edges. The link key `m=`. Absent: normal. */
  look?: Look;
  /** Winter look (area scene, `w=1`). */
  winter?: boolean;
  /** The layer "Curbe de nivel" is on (area scene): the token `contours` in `l=`. */
  contours?: boolean;
  /** The layer "Ortofoto" is on (area scene with `files.ortho`): the token `ortho` in `l=`. */
  ortho?: boolean;
  /** Strength of the far-view effects (brief T07 part E), percent, as the values of the tokens in `l=` (`contours:60`). Missing = 100. `relief`: hill shading, on by default, 0 to 200, 0 = off. `orthoSat`: saturation of the photo, 0 (grey tones) to 100 (colour); missing = 100. */
  fx?: { contours?: number; ortho?: number; relief?: number; orthoSat?: number; orthoRoof?: boolean };
  /** The layer "Urmele mele" is on (area scene with tracks, `k=1`). */
  tracks?: boolean;
  /** The names of the streets are on (contract v2.63): the token `streets` in `l=`. Absent: off. */
  streetsOn?: boolean;
  /** Key of the selected route (`relation/123` or `way/123`); written to the link as `s=` instead of a building. */
  route?: string | null;
  /** Information layers that are on (contract v2.23): the link key `l=`. */
  layers?: string[];
  /** Id of the open historical photo (contract v2.34): the link key `f=`. */
  photo?: string | null;
}

/** The width (east) and the depth (north) of the scene in metres: both are `size_m` for a square (scene contract v2.38). */
export function sceneSides(size: number | readonly number[]): [number, number] {
  return typeof size === 'number' ? [size, size] : [size[0]!, size[1]!];
}
