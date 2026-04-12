interface Props {
  size?: "sm" | "md" | "lg";
  className?: string;
}

const SIZES = {
  sm: { box: "w-7 h-7", svg: 16 },
  md: { box: "w-8 h-8", svg: 18 },
  lg: { box: "w-14 h-14", svg: 32 },
};

export default function StrobeeLogo({ size = "md", className = "" }: Props) {
  const s = SIZES[size];
  return (
    <div className={`${s.box} rounded-lg bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center shrink-0 shadow-sm ${className}`}>
      <svg width={s.svg} height={s.svg} viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
        {/* Wings */}
        <ellipse cx="20" cy="22" rx="12" ry="8" fill="white" fillOpacity="0.7" transform="rotate(-20 20 22)" />
        <ellipse cx="44" cy="22" rx="12" ry="8" fill="white" fillOpacity="0.7" transform="rotate(20 44 22)" />
        {/* Body */}
        <ellipse cx="32" cy="36" rx="13" ry="17" fill="#1e293b" />
        {/* Stripes */}
        <rect x="19" y="30" width="26" height="4" rx="2" fill="#fbbf24" />
        <rect x="19" y="38" width="26" height="4" rx="2" fill="#fbbf24" />
        <rect x="21" y="46" width="22" height="3" rx="1.5" fill="#fbbf24" />
        {/* Eyes */}
        <circle cx="27" cy="25" r="3" fill="white" />
        <circle cx="37" cy="25" r="3" fill="white" />
        <circle cx="27.5" cy="25.5" r="1.5" fill="#1e293b" />
        <circle cx="37.5" cy="25.5" r="1.5" fill="#1e293b" />
        {/* Antennae */}
        <line x1="28" y1="19" x2="24" y2="11" stroke="#1e293b" strokeWidth="2" strokeLinecap="round" />
        <line x1="36" y1="19" x2="40" y2="11" stroke="#1e293b" strokeWidth="2" strokeLinecap="round" />
        <circle cx="24" cy="10" r="2" fill="#fbbf24" />
        <circle cx="40" cy="10" r="2" fill="#fbbf24" />
        {/* Stinger / speed lines */}
        <line x1="32" y1="53" x2="32" y2="58" stroke="#1e293b" strokeWidth="2" strokeLinecap="round" />
      </svg>
    </div>
  );
}
