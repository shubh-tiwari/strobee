"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/hooks/useAuth";
import { useBrandProfile } from "@/lib/hooks/useBrandProfile";
import StrobeeLogo from "./StrobeeLogo";

// Team-first IA: the primary trio is how you run the team; Data + Ask are
// contextual surfaces, kept reachable but visibly secondary.
const PRIMARY = [
  { href: "/pulse", label: "Pulse" },
  { href: "/desk", label: "Desk" },
];
const SECONDARY = [
  { href: "/dashboard", label: "Data" },
  { href: "/setup", label: "Setup" },
];

function isActive(path: string, href: string) {
  return path === href || path.startsWith(href + "/");
}

export default function Header() {
  const path = usePathname();
  const { logout } = useAuth();
  const { profile } = useBrandProfile();
  const [menuOpen, setMenuOpen] = useState(false);

  const brandName = profile?.name?.trim() || "Strobee";
  const showStrobeeTag = brandName !== "Strobee";

  return (
    <header className="bg-surface border-b border-line px-4 md:px-5 py-3 flex items-center justify-between relative">
      <div className="flex items-center gap-3">
        <StrobeeLogo size="md" />
        <div>
          <div className="text-ink font-bold text-sm">{brandName}</div>
          <div className="text-muted text-[11px] hidden sm:block">
            {showStrobeeTag ? "Your AI growth team · Strobee" : "The Pulse of Your Brand"}
          </div>
        </div>
      </div>

      {/* Desktop nav */}
      <nav className="hidden md:flex items-center gap-1">
        {PRIMARY.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
              isActive(path, item.href) ? "bg-accent/10 text-accent" : "text-muted hover:text-ink"
            }`}
          >
            {item.label}
          </Link>
        ))}
        <span className="mx-1.5 h-4 w-px bg-line" aria-hidden="true" />
        {SECONDARY.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`px-2.5 py-1.5 rounded-lg text-[11px] font-medium transition-colors ${
              isActive(path, item.href) ? "text-accent" : "text-muted hover:text-ink"
            }`}
          >
            {item.label}
          </Link>
        ))}
        <button
          onClick={() => { logout(); window.location.href = "/login"; }}
          className="ml-1.5 px-3 py-1.5 text-[11px] text-muted hover:text-clay transition-colors"
        >
          Logout
        </button>
      </nav>

      {/* Mobile hamburger */}
      <button onClick={() => setMenuOpen(!menuOpen)} className="md:hidden text-muted p-1">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          {menuOpen ? <path d="M18 6L6 18M6 6l12 12" /> : <path d="M4 6h16M4 12h16M4 18h16" />}
        </svg>
      </button>

      {/* Mobile dropdown */}
      {menuOpen && (
        <div className="absolute top-full left-0 right-0 bg-surface border-t border-line z-40 md:hidden">
          {[...PRIMARY, ...SECONDARY].map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMenuOpen(false)}
              className={`block px-5 py-3 text-sm font-semibold border-b border-line ${
                isActive(path, item.href) ? "text-accent bg-accent/10" : "text-muted"
              }`}
            >
              {item.label}
            </Link>
          ))}
          <button
            onClick={() => { logout(); window.location.href = "/login"; }}
            className="block w-full text-left px-5 py-3 text-sm text-muted hover:text-clay"
          >
            Logout
          </button>
        </div>
      )}
    </header>
  );
}
