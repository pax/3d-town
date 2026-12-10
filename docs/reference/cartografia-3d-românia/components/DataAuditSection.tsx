'use client';

import React, { useState } from 'react';
import { ROMANIAN_DATA_SOURCES, type RomanianDataSource } from '@/lib/reportData';
import { estimateBuildingHeight } from '@/lib/architecturePlanner';

type CategoryFilter = 'all' | RomanianDataSource['category'];

const COVERAGE_TIERS = [
  {
    tier: 'Capital (București)',
    townCount: '1',
    osmFootprints: '99%',
    heightTags: '82%',
    google3dTiles: 'Full',
    gtfsLive: 'TPBI / STB GTFS-RT',
  },
  {
    tier: 'Major County Seats (Cluj, Timișoara, Brașov, Iași, Sibiu)',
    townCount: '10',
    osmFootprints: '93%–97%',
    heightTags: '65%–76%',
    google3dTiles: 'Partial (core)',
    gtfsLive: 'Active in 6+ cities',
  },
  {
    tier: 'Medium Municipalities (Alba Iulia, Deva, Suceava, Tulcea)',
    townCount: '92',
    osmFootprints: '70%–88%',
    heightTags: '25%–45%',
    google3dTiles: 'None',
    gtfsLive: 'Static GTFS / None',
  },
  {
    tier: 'Small Towns & Spa Resorts (Sighișoara, Sinaia, Sulina)',
    townCount: '217',
    osmFootprints: '45%–75% (95% w/ Overture)',
    heightTags: '< 20%',
    google3dTiles: 'None',
    gtfsLive: 'None',
  },
];

export default function DataAuditSection() {
  const [category, setCategory] = useState<CategoryFilter>('all');
  const [sampleArea, setSampleArea] = useState<number>(540);
  const [sampleLevels, setSampleLevels] = useState<string>('');
  const [sampleTypology, setSampleTypology] = useState<
    'historic_core' | 'interwar' | 'panel_block' | 'suburban'
  >('panel_block');

  const filteredSources =
    category === 'all'
      ? ROMANIAN_DATA_SOURCES
      : ROMANIAN_DATA_SOURCES.filter((s) => s.category === category);

  const parsedLevels = sampleLevels.trim() === '' ? null : Number(sampleLevels);
  const heightResult = estimateBuildingHeight(sampleArea, parsedLevels, sampleTypology);

  return (
    <section id="data-audit" className="py-16 border-t border-[#DDD6CA]">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6 mb-10">
        <div>
          <p className="text-xs font-mono text-[#57534E]">
            02. Romanian Geospatial Data Audit
          </p>
          <h2 className="mt-2 font-serif text-3xl lg:text-4xl font-semibold text-[#1C1917] tracking-tight [text-wrap:balance]">
            Open Datasets & Coverage Across 320 Romanian Towns
          </h2>
          <p className="mt-3 text-[15px] leading-relaxed text-[#57534E] max-w-2xl">
            Unlike Warsaw (which benefits from open nationwide GUGiK LiDAR), Romania lacks a single public 3D building dataset. Conflating Overture Maps footprints with OSM tags, FabDEM terrain, and ANCPI UAT limits solves coverage nationwide.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1 p-1 bg-[#EBE6DF] rounded-lg self-start lg:self-auto">
          {(
            [
              { id: 'all', label: 'All Layers' },
              { id: 'buildings', label: 'Buildings' },
              { id: 'terrain', label: 'Terrain' },
              { id: 'cadastre', label: 'Cadastre & Census' },
              { id: 'transit', label: 'Transit' },
            ] as const
          ).map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setCategory(tab.id)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 ${
                category === tab.id
                  ? 'bg-[#FBF9F5] text-[#1C1917] shadow-sm'
                  : 'text-[#57534E] hover:text-[#1C1917]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Data Sources Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-12">
        {filteredSources.map((src) => (
          <article
            key={src.id}
            className="rounded-xl border border-[#DDD6CA] bg-[#FBF9F5] p-6 flex flex-col justify-between"
          >
            <div>
              <div className="flex flex-wrap items-center gap-2 text-xs font-mono text-[#57534E]">
                <span>{src.categoryLabel}</span>
                <span aria-hidden="true">·</span>
                <span>{src.format}</span>
                <span aria-hidden="true">·</span>
                <span>{src.license}</span>
              </div>
              <h3 className="mt-2 font-serif text-xl font-semibold text-[#1C1917]">{src.name}</h3>
              <p className="mt-1 text-xs text-[#57534E]">Provider: {src.provider}</p>

              <dl className="mt-4 pt-4 border-t border-[#E7E0D4] space-y-2.5 text-sm">
                <div className="flex justify-between gap-4">
                  <dt className="text-[#57534E] shrink-0">Major Cities</dt>
                  <dd className="text-right text-[#1C1917] font-mono text-xs tabular-nums">
                    {src.coverageMajorCities}
                  </dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[#57534E] shrink-0">Small Towns</dt>
                  <dd className="text-right text-[#1C1917] font-mono text-xs tabular-nums">
                    {src.coverageSmallTowns}
                  </dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[#57534E] shrink-0">Height / Elevation</dt>
                  <dd className="text-right text-[#57534E] text-xs">{src.heightAttributes}</dd>
                </div>
              </dl>
            </div>

            <p className="mt-4 pt-3 border-t border-[#E7E0D4] text-xs text-[#1E3A8A] font-medium">
              Role: {src.recommendedRole}
            </p>
          </article>
        ))}
      </div>

      {/* Coverage by Urban Tier + Interactive Romanian Height Imputation Sandbox */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-7 border border-[#DDD6CA] rounded-xl bg-[#FBF9F5] overflow-hidden">
          <div className="px-5 py-4 border-b border-[#DDD6CA] bg-[#F3EFE6]">
            <h3 className="font-serif text-lg font-semibold text-[#1C1917]">
              Romanian Urban Coverage Matrix (320 Municipalities & Towns)
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-[#DDD6CA] text-xs font-mono text-[#57534E]">
                  <th className="py-2.5 px-4 font-medium">Town Tier</th>
                  <th className="py-2.5 px-4 font-medium text-right">Count</th>
                  <th className="py-2.5 px-4 font-medium">OSM Recall</th>
                  <th className="py-2.5 px-4 font-medium">Height Tags</th>
                  <th className="py-2.5 px-4 font-medium">Google 3D</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E7E0D4]">
                {COVERAGE_TIERS.map((row) => (
                  <tr key={row.tier}>
                    <td className="py-3 px-4 text-[#1C1917] font-medium">{row.tier}</td>
                    <td className="py-3 px-4 text-right font-mono tabular-nums text-[#1C1917]">
                      {row.townCount}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs tabular-nums text-[#57534E]">
                      {row.osmFootprints}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs tabular-nums text-[#57534E]">
                      {row.heightTags}
                    </td>
                    <td className="py-3 px-4 text-xs text-[#57534E]">{row.google3dTiles}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Interactive Height-Imputation Formula Tester */}
        <div className="lg:col-span-5 border border-[#DDD6CA] rounded-xl bg-[#F3EFE6] p-6">
          <p className="text-xs font-mono uppercase tracking-wider text-[#57534E]">
            Height Imputation Rule Engine
          </p>
          <h3 className="mt-1 font-serif text-lg font-semibold text-[#1C1917]">
            Romanian Building Height Estimator
          </h3>
          <p className="mt-1.5 text-xs text-[#57534E] leading-relaxed">
            When OSM <code className="font-mono text-[#1C1917]">height</code> is absent, our pipeline derives elevation from <code className="font-mono text-[#1C1917]">building:levels</code> or footprint area + INSSE urban typology.
          </p>

          <div className="mt-4 space-y-3 text-sm">
            <div>
              <label htmlFor="typology-select" className="block text-xs font-medium text-[#1C1917] mb-1">
                Romanian Urban Typology
              </label>
              <select
                id="typology-select"
                value={sampleTypology}
                onChange={(e) =>
                  setSampleTypology(
                    e.target.value as 'historic_core' | 'interwar' | 'panel_block' | 'suburban'
                  )
                }
                className="w-full rounded-lg border border-[#DDD6CA] bg-[#FBF9F5] px-3 py-2 text-sm text-[#1C1917]"
              >
                <option value="historic_core">Transylvanian / Moldavian Historic Core (Pitched)</option>
                <option value="interwar">Interwar Boulevard / Art Deco</option>
                <option value="panel_block">Socialist Collective Housing (P+4 / P+8 / P+10)</option>
                <option value="suburban">Periurban / Single-Family House</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="footprint-input" className="block text-xs font-medium text-[#1C1917] mb-1">
                  Footprint (m²)
                </label>
                <input
                  id="footprint-input"
                  type="number"
                  min={40}
                  max={3000}
                  value={sampleArea}
                  onChange={(e) => setSampleArea(Math.max(20, Number(e.target.value) || 100))}
                  className="w-full rounded-lg border border-[#DDD6CA] bg-[#FBF9F5] px-3 py-2 font-mono text-sm tabular-nums text-[#1C1917]"
                />
              </div>

              <div>
                <label htmlFor="levels-input" className="block text-xs font-medium text-[#1C1917] mb-1">
                  OSM Levels (optional)
                </label>
                <input
                  id="levels-input"
                  type="number"
                  min={1}
                  max={30}
                  placeholder="Missing"
                  value={sampleLevels}
                  onChange={(e) => setSampleLevels(e.target.value)}
                  className="w-full rounded-lg border border-[#DDD6CA] bg-[#FBF9F5] px-3 py-2 font-mono text-sm tabular-nums text-[#1C1917]"
                />
              </div>
            </div>
          </div>

          <div className="mt-5 pt-4 border-t border-[#DDD6CA] flex items-baseline justify-between">
            <div>
              <span className="text-xs font-mono text-[#57534E]">Estimated Height</span>
              <div className="font-mono text-2xl font-semibold text-[#1E3A8A] tabular-nums">
                {heightResult.heightM} m
              </div>
            </div>
            <div className="text-right">
              <span className="text-xs font-mono text-[#57534E]">Resolution Path</span>
              <div className="text-xs font-mono text-[#1C1917] mt-0.5">
                {heightResult.source === 'osm_levels' ? 'OSM building:levels tag' : 'INSSE Typology Fallback'}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
