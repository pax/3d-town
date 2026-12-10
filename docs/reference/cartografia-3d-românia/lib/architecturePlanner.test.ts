import test from 'node:test';
import assert from 'node:assert/strict';
import {
  estimateBuildingHeight,
  recommendArchitecture,
  generateProjectBriefMarkdown,
} from './architecturePlanner';

test('estimateBuildingHeight uses explicit OSM levels when provided', () => {
  const res = estimateBuildingHeight(300, 4, 'panel_block');
  assert.equal(res.source, 'osm_levels');
  assert.equal(res.heightM, 12.6);
});

test('estimateBuildingHeight applies typology heuristic when levels missing', () => {
  const tower = estimateBuildingHeight(1050, null, 'panel_block');
  const smallHouse = estimateBuildingHeight(120, undefined, 'suburban');
  assert.equal(tower.source, 'heuristic_typology');
  assert.equal(smallHouse.source, 'heuristic_typology');
  assert.ok(tower.heightM > 25);
  assert.ok(smallHouse.heightM < 8);
});

test('recommendArchitecture warns when 360 orbit is paired with illustrated pixel style', () => {
  const rec = recommendArchitecture({
    scope: 'county_seats',
    rotation: 'orbit_360',
    style: 'illustrated_pixel',
    includeLiveTransit: true,
    includeTerrainRelief: true,
  });
  assert.equal(rec.primaryTrack.id, 'track_b');
  assert.ok(rec.warnings.length >= 1);
});

test('recommendArchitecture selects Track A for all 320 Romanian towns with vector PBR and 360 orbit', () => {
  const rec = recommendArchitecture({
    scope: 'all_320_towns',
    rotation: 'orbit_360',
    style: 'vector_pbr',
    includeLiveTransit: true,
    includeTerrainRelief: true,
  });
  assert.equal(rec.primaryTrack.id, 'track_a');
  assert.ok(rec.dataPipelineTools.some((t) => t.includes('PMTiles')));
});

test('generateProjectBriefMarkdown includes selected track and Romanian data sources', () => {
  const constraints = {
    scope: 'county_seats' as const,
    rotation: 'orbit_360' as const,
    style: 'vector_pbr' as const,
    includeLiveTransit: true,
    includeTerrainRelief: true,
  };
  const rec = recommendArchitecture(constraints);
  const md = generateProjectBriefMarkdown(constraints, rec);
  assert.match(md, /Track A/);
  assert.match(md, /Overture Maps Foundation/);
  assert.match(md, /ANCPI Geoportal/);
});
