'use client';

import React, { useMemo, useState } from 'react';
import { motion } from 'motion/react';
import HeaderNav from './HeaderNav';
import TownViewport3D from './TownViewport3D';
import ReferenceBenchmarksSection from './ReferenceBenchmarksSection';
import DataAuditSection from './DataAuditSection';
import ArchitectureWorkbenchSection from './ArchitectureWorkbenchSection';
import RoadmapBriefSection from './RoadmapBriefSection';
import {
  recommendArchitecture,
  type PlannerConstraints,
} from '@/lib/architecturePlanner';

export default function ReportClientApp() {
  const [constraints, setConstraints] = useState<PlannerConstraints>({
    scope: 'county_seats',
    rotation: 'orbit_360',
    style: 'vector_pbr',
    includeLiveTransit: true,
    includeTerrainRelief: true,
  });

  const recommendation = useMemo(
    () => recommendArchitecture(constraints),
    [constraints]
  );

  const jumpToBrief = () => {
    const el = document.getElementById('project-brief');
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <div id="top" className="min-h-screen bg-[#FBF9F5] text-[#1C1917]">
      <HeaderNav onJumpToBrief={jumpToBrief} />

      <main className="mx-auto max-w-[1200px] px-6 pb-24">
        {/* Institutional Monograph Hero & Live 3D Prototype */}
        <motion.section
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
          className="pt-8 pb-12"
        >
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-end mb-6">
            <div className="lg:col-span-8">
              <p className="text-xs font-mono text-[#57534E]">
                Technical Feasibility Monograph · Romanian Urban Cartography
              </p>
              <h1 className="mt-2 font-serif text-4xl lg:text-[44px] font-semibold text-[#1C1917] tracking-tight leading-[1.1] [text-wrap:balance]">
                3D Rotatable Rendered Maps for Romanian Towns
              </h1>
              <p className="mt-3 text-[15px] leading-relaxed text-[#57534E] max-w-2xl">
                An architectural feasibility report, geospatial data audit, and live interactive 3D prototype evaluating how to build rotatable town-scale urban visualisations across Romania’s 320 cities using open datasets.
              </p>
            </div>

            <div className="lg:col-span-4 flex flex-col items-start lg:items-end justify-end gap-3">
              <div className="text-xs font-mono text-[#57534E] lg:text-right space-y-1 tabular-nums">
                <div>Scope: 320 Romanian Towns · 41 County Seats</div>
                <div>Benchmarks: 7 Reference Engines Evaluated</div>
              </div>
              <div className="flex items-center gap-3">
                <a
                  href="#architecture"
                  className="px-4 py-2 text-xs font-medium rounded-lg bg-[#1E3A8A] text-white hover:bg-[#172E6E] transition-colors whitespace-nowrap shrink-0"
                >
                  Configure Stack
                </a>
                <a
                  href="#benchmarks"
                  className="px-4 py-2 text-xs font-medium rounded-lg border border-[#DDD6CA] bg-[#F3EFE6] text-[#1C1917] hover:bg-[#EBE6DF] transition-colors whitespace-nowrap shrink-0"
                >
                  Read Benchmarks
                </a>
              </div>
            </div>
          </div>

          {/* Interactive 3D Romanian Town Renderer Prototype */}
          <TownViewport3D initialTown="brasov" initialMode="vector" />

          {/* Summary KPI Strip Below Viewport */}
          <div className="mt-6 grid grid-cols-2 lg:grid-cols-4 gap-4 border-t border-b border-[#DDD6CA] py-5">
            <div>
              <p className="text-xs font-mono text-[#57534E]">Recommended Core</p>
              <p className="mt-1 font-serif text-lg font-semibold text-[#1C1917]">
                {recommendation.primaryTrack.code} (Hybrid WebGL)
              </p>
            </div>
            <div>
              <p className="text-xs font-mono text-[#57534E]">Footprint Backbone</p>
              <p className="mt-1 font-serif text-lg font-semibold text-[#1C1917]">
                Overture + OSM + ANCPI
              </p>
            </div>
            <div>
              <p className="text-xs font-mono text-[#57534E]">Terrain Relief</p>
              <p className="mt-1 font-serif text-lg font-semibold text-[#1C1917] tabular-nums">
                FabDEM 30m Bare-Earth
              </p>
            </div>
            <div>
              <p className="text-xs font-mono text-[#57534E]">Delivery Horizon</p>
              <p className="mt-1 font-serif text-lg font-semibold text-[#1C1917] tabular-nums">
                {recommendation.estimatedBuildWeeks}
              </p>
            </div>
          </div>
        </motion.section>

        <ReferenceBenchmarksSection />
        <DataAuditSection />
        <ArchitectureWorkbenchSection
          constraints={constraints}
          onChangeConstraints={setConstraints}
          recommendation={recommendation}
        />
        <RoadmapBriefSection
          constraints={constraints}
          recommendation={recommendation}
        />
      </main>

      <footer className="border-t border-[#DDD6CA] bg-[#F3EFE6] py-8">
        <div className="mx-auto max-w-[1200px] px-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs text-[#57534E]">
          <span>Cartografia 3D România · Technical Feasibility & Urban Visualization Brief</span>
          <span className="font-mono">
            Datasets: Overture Maps · OpenStreetMap · ANCPI INSPIRE · Copernicus FabDEM · INSSE
          </span>
        </div>
      </footer>
    </div>
  );
}
