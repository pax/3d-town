'use client';

import React, { useState } from 'react';
import { ArrowUpRight } from 'lucide-react';
import { REFERENCE_BENCHMARKS, type ReferenceBenchmark } from '@/lib/reportData';

type ParadigmFilter = 'all' | ReferenceBenchmark['paradigm'];

export default function ReferenceBenchmarksSection() {
  const [filter, setFilter] = useState<ParadigmFilter>('all');
  const [expandedId, setExpandedId] = useState<string>(REFERENCE_BENCHMARKS[0].id);

  const visibleBenchmarks =
    filter === 'all'
      ? REFERENCE_BENCHMARKS
      : REFERENCE_BENCHMARKS.filter((b) => b.paradigm === filter);

  return (
    <section id="benchmarks" className="py-16 border-t border-[#DDD6CA]">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6 mb-10">
        <div>
          <p className="text-xs font-mono text-[#57534E]">
            01. Reference Benchmark Analysis
          </p>
          <h2 className="mt-2 font-serif text-3xl lg:text-4xl font-semibold text-[#1C1917] tracking-tight [text-wrap:balance]">
            Seven Precedents in Web Urban Cartography
          </h2>
          <p className="mt-3 text-[15px] leading-relaxed text-[#57534E] max-w-2xl">
            Each cited example resolves the trade-off between camera freedom, data availability, and visual craft differently. Only real-time WebGL engines support continuous 360° town rotation; tile-baked atlases trade rotation for illustrative detail.
          </p>
        </div>

        {/* Interactive Filter Tabs */}
        <div role="tablist" aria-label="Filter reference architectures" className="flex flex-wrap items-center gap-1 p-1 bg-[#EBE6DF] rounded-lg self-start lg:self-auto">
          {(
            [
              { id: 'all', label: `All (${REFERENCE_BENCHMARKS.length})` },
              { id: 'vector_realtime', label: 'Vector 3D' },
              { id: 'voxel_procedural', label: 'Voxel / Code' },
              { id: 'tile_ai', label: 'Tile / LoRA' },
            ] as const
          ).map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={filter === tab.id}
              onClick={() => setFilter(tab.id)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 ${
                filter === tab.id
                  ? 'bg-[#FBF9F5] text-[#1C1917] shadow-sm'
                  : 'text-[#57534E] hover:text-[#1C1917]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Benchmark Matrix Table */}
      <div className="overflow-x-auto border border-[#DDD6CA] rounded-xl bg-[#FBF9F5]">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-[#DDD6CA] bg-[#F3EFE6] text-[12px] font-mono text-[#57534E]">
              <th className="py-3 px-4 font-medium">Project</th>
              <th className="py-3 px-4 font-medium">Rendering Paradigm</th>
              <th className="py-3 px-4 font-medium">Rotation Support</th>
              <th className="py-3 px-4 font-medium">Primary Stack</th>
              <th className="py-3 px-4 font-medium text-right">Details</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E7E0D4] text-sm">
            {visibleBenchmarks.map((item) => {
              const isOpen = expandedId === item.id;
              return (
                <React.Fragment key={item.id}>
                  <tr className="hover:bg-[#F7F4EC] transition-colors">
                    <td className="py-3.5 px-4 align-top">
                      <div className="font-semibold text-[#1C1917]">{item.name}</div>
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-0.5 inline-flex items-center gap-1 text-xs font-mono text-[#1E3A8A] hover:underline"
                      >
                        <span>{item.url.replace(/^https?:\/\//, '')}</span>
                        <ArrowUpRight className="w-3 h-3 shrink-0" />
                      </a>
                    </td>
                    <td className="py-3.5 px-4 align-top text-[#1C1917]">{item.paradigmLabel}</td>
                    <td className="py-3.5 px-4 align-top text-[#57534E]">{item.rotationSupport}</td>
                    <td className="py-3.5 px-4 align-top font-mono text-xs text-[#57534E] max-w-xs">
                      {item.primaryEngine}
                    </td>
                    <td className="py-3.5 px-4 align-top text-right">
                      <button
                        type="button"
                        aria-expanded={isOpen}
                        onClick={() => setExpandedId(isOpen ? '' : item.id)}
                        className="px-2.5 py-1 text-xs font-medium text-[#1E3A8A] hover:bg-[#EBE6DF] rounded-md transition-colors whitespace-nowrap shrink-0"
                      >
                        {isOpen ? 'Hide' : 'Inspect'}
                      </button>
                    </td>
                  </tr>
                  {isOpen && (
                    <tr className="bg-[#F5F1E8]">
                      <td colSpan={5} className="px-4 py-5">
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-sm">
                          <div>
                            <p className="text-xs font-mono uppercase tracking-wider text-[#57534E]">
                              Data & Pipeline
                            </p>
                            <p className="mt-1.5 text-[#1C1917] leading-relaxed">{item.pipelineSummary}</p>
                            <p className="mt-2 text-xs font-mono text-[#57534E]">
                              Inputs: {item.dataSources}
                            </p>
                          </div>
                          <div>
                            <p className="text-xs font-mono uppercase tracking-wider text-[#14532D]">
                              Relevance for Romanian Towns
                            </p>
                            <p className="mt-1.5 text-[#1C1917] leading-relaxed">
                              {item.strengthsForRomania}
                            </p>
                          </div>
                          <div>
                            <p className="text-xs font-mono uppercase tracking-wider text-[#9A3412]">
                              Key Limitation / Trade-off
                            </p>
                            <p className="mt-1.5 text-[#1C1917] leading-relaxed">{item.keyLimitation}</p>
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
