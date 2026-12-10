'use client';

import React, { useState } from 'react';
import { Check, Copy, Download } from 'lucide-react';
import { ROADMAP_PHASES } from '@/lib/reportData';
import {
  generateProjectBriefMarkdown,
  type ArchitectureRecommendation,
  type PlannerConstraints,
} from '@/lib/architecturePlanner';

interface RoadmapBriefSectionProps {
  constraints: PlannerConstraints;
  recommendation: ArchitectureRecommendation;
}

const PIPELINE_STAGES = [
  {
    step: '01',
    stage: 'Extract & Conflate',
    tools: 'DuckDB + Osmium',
    detail: 'Clip Overture Buildings + Geofabrik OSM Romania to ANCPI SIRUTA UAT polygons.',
  },
  {
    step: '02',
    stage: 'Synthesize Heights & Terrain',
    tools: 'GDAL + INSSE Priors',
    detail: 'Impute missing heights via levels/typology; bake FabDEM 30m into Terrain-RGB.',
  },
  {
    step: '03',
    stage: 'Tile & Quantize',
    tools: 'Tippecanoe / Voxelizer',
    detail: 'Emit single-file PMTiles or 1m binary voxel chunks + LoD2 glTF landmark models.',
  },
  {
    step: '04',
    stage: 'Edge & WebGL Runtime',
    tools: 'Cloudflare R2 + Three.js',
    detail: 'Zero-backend static CDN delivery into a damped 360° rotatable browser viewport.',
  },
];

export default function RoadmapBriefSection({
  constraints,
  recommendation,
}: RoadmapBriefSectionProps) {
  const [copied, setCopied] = useState(false);

  const briefMarkdown = generateProjectBriefMarkdown(constraints, recommendation);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(briefMarkdown);
      setCopied(true);
      setTimeout(() => setCopied(false), 2200);
    } catch {
      setCopied(false);
    }
  };

  const handleDownload = () => {
    const blob = new Blob([briefMarkdown], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `romania-3d-town-map-brief-${recommendation.primaryTrack.id}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <section id="roadmap" className="py-16 border-t border-[#DDD6CA]">
      {/* Offline-to-Runtime Pipeline Strip */}
      <div className="mb-14">
        <p className="text-xs font-mono text-[#57534E]">
          04. Offline-to-Runtime System Architecture
        </p>
        <h2 className="mt-2 font-serif text-3xl lg:text-4xl font-semibold text-[#1C1917] tracking-tight [text-wrap:balance]">
          Zero-Server Static Pipeline & 12-Week Delivery Roadmap
        </h2>

        <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {PIPELINE_STAGES.map((s) => (
            <div
              key={s.step}
              className="rounded-xl border border-[#DDD6CA] bg-[#FBF9F5] p-5"
            >
              <div className="flex items-center justify-between text-xs font-mono text-[#57534E]">
                <span>Stage {s.step}</span>
                <span className="text-[#1E3A8A]">{s.tools}</span>
              </div>
              <h3 className="mt-2 font-serif text-lg font-semibold text-[#1C1917]">{s.stage}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#57534E]">{s.detail}</p>
            </div>
          ))}
        </div>
      </div>

      {/* 4-Phase Roadmap */}
      <div className="mb-14">
        <p className="text-xs font-mono text-[#57534E] mb-6">
          05. Phased Implementation Roadmap
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {ROADMAP_PHASES.map((phase) => (
            <article
              key={phase.phaseNumber}
              className="rounded-xl border border-[#DDD6CA] bg-[#FBF9F5] p-6"
            >
              <div className="flex items-center justify-between gap-4 text-xs font-mono text-[#57534E]">
                <span>{phase.phaseNumber}</span>
                <span className="text-[#9A3412] font-medium tabular-nums">{phase.duration}</span>
              </div>
              <h3 className="mt-1.5 font-serif text-xl font-semibold text-[#1C1917]">
                {phase.title}
              </h3>
              <ul className="mt-4 space-y-2 text-sm text-[#1C1917]">
                {phase.deliverables.map((d) => (
                  <li key={d} className="flex items-start gap-2.5">
                    <span aria-hidden="true" className="text-[#1E3A8A] font-mono text-xs mt-1">
                      —
                    </span>
                    <span className="leading-relaxed text-[13px]">{d}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-4 pt-3 border-t border-[#E7E0D4] text-xs text-[#57534E]">
                <strong className="text-[#1C1917]">Exit Gate:</strong> {phase.validationGate}
              </p>
            </article>
          ))}
        </div>
      </div>

      {/* Exportable General Technical Brief */}
      <div
        id="project-brief"
        className="rounded-xl border border-[#DDD6CA] bg-[#F3EFE6] p-6 lg:p-8"
      >
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-5 border-b border-[#DDD6CA]">
          <div>
            <p className="text-xs font-mono uppercase tracking-wider text-[#57534E]">
              General Engineering Brief
            </p>
            <h3 className="mt-1 font-serif text-2xl font-semibold text-[#1C1917]">
              Ready-to-Execute Specification ({recommendation.primaryTrack.code})
            </h3>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-medium rounded-lg border border-[#DDD6CA] bg-[#FBF9F5] text-[#1C1917] hover:bg-[#EBE6DF] transition-colors whitespace-nowrap shrink-0"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-[#14532D]" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? 'Copied Brief' : 'Copy Markdown'}</span>
            </button>
            <button
              type="button"
              onClick={handleDownload}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-medium rounded-lg bg-[#1C1917] text-[#FBF9F5] hover:bg-[#1E3A8A] transition-colors whitespace-nowrap shrink-0"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download .md</span>
            </button>
          </div>
        </div>

        <pre className="mt-5 p-4 rounded-lg bg-[#FBF9F5] border border-[#DDD6CA] text-xs font-mono text-[#1C1917] leading-relaxed overflow-x-auto max-h-[380px] overflow-y-auto whitespace-pre-wrap">
          {briefMarkdown}
        </pre>
      </div>
    </section>
  );
}
