import StrobeeLogo from "./StrobeeLogo";

export default function BouncingDots() {
  return (
    <div className="flex items-center gap-2">
      <StrobeeLogo size="sm" />
      <div className="bg-white border border-slate-200 rounded-[4px_16px_16px_16px] px-4 py-2.5 flex gap-1 ml-2">
        {[0, 1, 2].map((i) => (
          <div key={i} className="w-[7px] h-[7px] rounded-full bg-amber-500 opacity-60"
            style={{ animation: `bounce-dot 1s ${i * 0.2}s infinite` }} />
        ))}
      </div>
    </div>
  );
}
