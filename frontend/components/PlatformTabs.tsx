"use client";

interface Props {
  tabs: string[];
  active: string;
  onChange: (tab: string) => void;
}

export default function PlatformTabs({ tabs, active, onChange }: Props) {
  return (
    <div className="flex border-b border-slate-200 bg-white px-4 overflow-x-auto">
      {tabs.map((tab) => (
        <button key={tab} onClick={() => onChange(tab)}
          className={`px-4 py-2.5 text-xs font-semibold border-b-2 transition-colors whitespace-nowrap ${
            active === tab
              ? "border-indigo-500 text-indigo-600"
              : "border-transparent text-slate-400 hover:text-slate-600"
          }`}>
          {tab}
        </button>
      ))}
    </div>
  );
}
