'use client';

import React from 'react';

interface HeaderNavProps {
  onJumpToBrief: () => void;
}

export default function HeaderNav({ onJumpToBrief }: HeaderNavProps) {
  return (
    <header className="border-b border-[#DDD6CA] bg-[#FBF9F5]">
      <div className="mx-auto max-w-[1200px] px-6 py-4 flex items-center justify-between gap-8">
        <a
          href="#top"
          className="font-serif text-lg font-semibold tracking-tight text-[#1C1917] whitespace-nowrap shrink-0"
        >
          Cartografia 3D România
        </a>

        <nav aria-label="Report sections" className="hidden md:flex items-center gap-7 text-sm font-medium text-[#57534E]">
          <a
            href="#benchmarks"
            className="hover:text-[#1C1917] hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
          >
            Benchmarks
          </a>
          <a
            href="#data-audit"
            className="hover:text-[#1C1917] hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
          >
            Data Audit
          </a>
          <a
            href="#architecture"
            className="hover:text-[#1C1917] hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
          >
            Stack & Cost
          </a>
          <a
            href="#roadmap"
            className="hover:text-[#1C1917] hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
          >
            Roadmap
          </a>
        </nav>

        <div className="shrink-0">
          <button
            type="button"
            onClick={onJumpToBrief}
            className="px-4 py-2 text-xs font-medium text-[#FBF9F5] bg-[#1C1917] rounded-lg hover:bg-[#1E3A8A] transition-colors whitespace-nowrap shrink-0"
          >
            Export Brief
          </button>
        </div>
      </div>
    </header>
  );
}
