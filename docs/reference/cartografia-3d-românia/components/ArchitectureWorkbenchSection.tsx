'use client';

import React from 'react';
import { AlertTriangle, Check } from 'lucide-react';
import { ARCHITECTURE_TRACKS } from '@/lib/reportData';
import {
  type ArchitectureRecommendation,
  type PlannerConstraints,
  type RotationRequirement,
  type TownScope,
  type VisualStyle,
} from '@/lib/architecturePlanner';

interface ArchitectureWorkbenchSectionProps {
  constraints: PlannerConstraints;
  onChangeConstraints: (next: PlannerConstraints) => void;
  recommendation: ArchitectureRecommendation;
}

export default function ArchitectureWorkbenchSection({
  constraints,
  onChangeConstraints,
  recommendation,
}: ArchitectureWorkbenchSectionProps) {
  return (
    <section id="architecture" className="py-16 border-t border-[#DDD6CA]">
      <div className="mb-10">
        <p className="text-xs font-mono text-[#57534E]">
          03. Rendering Stack & Architecture Options
        </p>
        <h2 className="mt-2 font-serif text-3xl lg:text-4xl font-semibold text-[#1C1917] tracking-tight [text-wrap:balance]">
          Four Engineering Tracks & Interactive Stack Selector
        </h2>
        <p className="mt-3 text-[15px] leading-relaxed text-[#57534E] max-w-2xl">
          Because your requirement specifies <strong>rotatable 3D maps</strong> across Romanian towns, real-time WebGL vector or chunked voxel engines outperform static pre-rendered tile pyramids. Configure your product constraints below to evaluate the exact stack and trade-offs.
        </p>
      </div>

      {/* Interactive Constraints Selector + Live Recommendation */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 mb-12 items-stretch">
        <div className="lg:col-span-5 rounded-xl border border-[#DDD6CA] bg-[#F3EFE6] p-6 flex flex-col justify-between">
          <div className="space-y-5">
            <div>
              <h3 className="font-serif text-xl font-semibold text-[#1C1917]">
                Target Product Parameters
              </h3>
              <p className="mt-1 text-xs text-[#57534E]">
                Adjusting these updates both the recommended stack and the downloadable brief.
              </p>
            </div>

            <div>
              <span className="block text-xs font-medium text-[#1C1917] mb-1.5">
                Romanian Geographic Scope
              </span>
              <div className="grid grid-cols-1 gap-1.5">
                {(
                  [
                    { id: 'single_core', label: 'Single Historic Core (e.g., Brașov / Sibiu)' },
                    { id: 'county_seats', label: '41 County Seats (Municipii Reședință)' },
                    { id: 'all_320_towns', label: 'All 320 Romanian Cities & Towns' },
                  ] as { id: TownScope; label: string }[]
                ).map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => onChangeConstraints({ ...constraints, scope: opt.id })}
                    className={`text-left px-3 py-2 text-xs font-medium rounded-lg border transition-colors ${
                      constraints.scope === opt.id
                        ? 'bg-[#1C1917] text-[#FBF9F5] border-[#1C1917]'
                        : 'bg-[#FBF9F5] text-[#1C1917] border-[#DDD6CA] hover:border-[#1C1917]'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <span className="block text-xs font-medium text-[#1C1917] mb-1.5">
                Camera Rotation Requirement
              </span>
              <div className="grid grid-cols-3 gap-1.5">
                {(
                  [
                    { id: 'orbit_360', label: '360° Orbit' },
                    { id: 'cardinal_4', label: '4 Angles' },
                    { id: 'static_ortho', label: 'Fixed Iso' },
                  ] as { id: RotationRequirement; label: string }[]
                ).map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => onChangeConstraints({ ...constraints, rotation: opt.id })}
                    className={`px-2.5 py-2 text-xs font-medium rounded-lg border transition-colors whitespace-nowrap ${
                      constraints.rotation === opt.id
                        ? 'bg-[#1E3A8A] text-white border-[#1E3A8A]'
                        : 'bg-[#FBF9F5] text-[#1C1917] border-[#DDD6CA] hover:border-[#1E3A8A]'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <span className="block text-xs font-medium text-[#1C1917] mb-1.5">
                Visual Aesthetic Direction
              </span>
              <div className="grid grid-cols-2 gap-1.5">
                {(
                  [
                    { id: 'vector_pbr', label: 'Architectural PBR' },
                    { id: 'voxel_diorama', label: 'Voxel Diorama' },
                    { id: 'illustrated_pixel', label: 'Pixel LoRA Atlas' },
                    { id: 'photorealistic', label: 'Photoreal 3D Tiles' },
                  ] as { id: VisualStyle; label: string }[]
                ).map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => onChangeConstraints({ ...constraints, style: opt.id })}
                    className={`px-2.5 py-2 text-xs font-medium rounded-lg border transition-colors whitespace-nowrap ${
                      constraints.style === opt.id
                        ? 'bg-[#1E3A8A] text-white border-[#1E3A8A]'
                        : 'bg-[#FBF9F5] text-[#1C1917] border-[#DDD6CA] hover:border-[#1E3A8A]'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap gap-4 pt-1">
              <label className="inline-flex items-center gap-2 text-xs font-medium text-[#1C1917] cursor-pointer">
                <input
                  type="checkbox"
                  checked={constraints.includeTerrainRelief}
                  onChange={(e) =>
                    onChangeConstraints({ ...constraints, includeTerrainRelief: e.target.checked })
                  }
                  className="accent-[#1E3A8A] w-4 h-4 rounded"
                />
                <span>FabDEM Terrain Relief</span>
              </label>

              <label className="inline-flex items-center gap-2 text-xs font-medium text-[#1C1917] cursor-pointer">
                <input
                  type="checkbox"
                  checked={constraints.includeLiveTransit}
                  onChange={(e) =>
                    onChangeConstraints({ ...constraints, includeLiveTransit: e.target.checked })
                  }
                  className="accent-[#1E3A8A] w-4 h-4 rounded"
                />
                <span>Live GTFS-RT Transit</span>
              </label>
            </div>
          </div>
        </div>

        {/* Live Recommendation Output Panel */}
        <div
          data-testid="stack-recommendation-card"
          className="lg:col-span-7 rounded-xl border border-[#DDD6CA] bg-[#FBF9F5] p-6 lg:p-8 flex flex-col justify-between"
        >
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-[#57534E]">
              <span>Recommended Primary Architecture</span>
              <span className="text-[#1E3A8A] font-medium">
                GPU Load: {recommendation.clientGpuLoad} · {recommendation.estimatedBuildWeeks}
              </span>
            </div>

            <h3 className="mt-2 font-serif text-2xl font-semibold text-[#1C1917]">
              {recommendation.primaryTrack.code}: {recommendation.primaryTrack.name}
            </h3>
            <p className="mt-2 text-sm text-[#57534E] leading-relaxed">
              {recommendation.primaryTrack.idealFor}. Based on <span className="text-[#1C1917] font-medium">{recommendation.primaryTrack.referenceBasis}</span>.
            </p>

            {recommendation.warnings.length > 0 && (
              <div className="mt-4 rounded-lg border border-[#D97706]/40 bg-[#FEF3C7]/45 p-3.5 space-y-1.5">
                {recommendation.warnings.map((warn, idx) => (
                  <div key={idx} className="flex items-start gap-2 text-xs text-[#92400E] leading-relaxed">
                    <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                    <span>{warn}</span>
                  </div>
                ))}
              </div>
            )}

            <div className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-4 pt-5 border-t border-[#E7E0D4]">
              <div>
                <p className="text-xs font-mono text-[#57534E]">Client Footprint</p>
                <p className="mt-1 text-sm font-medium text-[#1C1917] tabular-nums">
                  {recommendation.primaryTrack.clientFootprint}
                </p>
              </div>
              <div>
                <p className="text-xs font-mono text-[#57534E]">Hosting Cost Est.</p>
                <p className="mt-1 text-sm font-medium text-[#1C1917] tabular-nums">
                  {recommendation.monthlyHostingEstimate}
                </p>
              </div>
              <div>
                <p className="text-xs font-mono text-[#57534E]">Fallback Track</p>
                <p className="mt-1 text-sm font-medium text-[#1C1917]">
                  {recommendation.secondaryTrack.code}
                </p>
              </div>
            </div>

            <div className="mt-6 pt-5 border-t border-[#E7E0D4]">
              <p className="text-xs font-mono uppercase tracking-wider text-[#57534E] mb-2.5">
                Recommended Ingestion & Build Pipeline
              </p>
              <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {recommendation.dataPipelineTools.map((tool) => (
                  <li key={tool} className="flex items-center gap-2 text-xs font-mono text-[#1C1917]">
                    <Check className="w-3.5 h-3.5 text-[#1E3A8A] shrink-0" />
                    <span>{tool}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>

      {/* Full 4-Track Reference Comparison Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {ARCHITECTURE_TRACKS.map((track) => {
          const isPrimary = track.id === recommendation.primaryTrack.id;
          return (
            <div
              key={track.id}
              className={`rounded-xl border p-6 transition-colors ${
                isPrimary
                  ? 'border-[#1E3A8A] bg-[#F8FAFC]'
                  : 'border-[#DDD6CA] bg-[#FBF9F5]'
              }`}
            >
              <div className="flex items-center justify-between gap-3 text-xs font-mono text-[#57534E]">
                <span>{track.code} · {track.referenceBasis}</span>
                {isPrimary && <span className="text-[#1E3A8A] font-semibold">Selected Track</span>}
              </div>
              <h4 className="mt-1.5 font-serif text-xl font-semibold text-[#1C1917]">{track.name}</h4>
              <p className="mt-2 font-mono text-xs text-[#1E3A8A]">{track.coreStack}</p>

              <dl className="mt-4 pt-4 border-t border-[#E7E0D4] space-y-2 text-xs">
                <div>
                  <dt className="inline font-semibold text-[#1C1917]">Rotation: </dt>
                  <dd className="inline text-[#57534E]">{track.rotationCapability}</dd>
                </div>
                <div>
                  <dt className="inline font-semibold text-[#1C1917]">Romania Fit: </dt>
                  <dd className="inline text-[#57534E]">{track.romanianDataFit}</dd>
                </div>
                <div>
                  <dt className="inline font-semibold text-[#1C1917]">Hosting: </dt>
                  <dd className="inline text-[#57534E]">{track.hostingModel}</dd>
                </div>
                <div>
                  <dt className="inline font-semibold text-[#9A3412]">Trade-off: </dt>
                  <dd className="inline text-[#57534E]">{track.tradeoff}</dd>
                </div>
              </dl>
            </div>
          );
        })}
      </div>
    </section>
  );
}
