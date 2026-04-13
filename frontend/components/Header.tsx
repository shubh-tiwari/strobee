"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/hooks/useAuth";
import { useBrandProfile } from "@/lib/hooks/useBrandProfile";
import StrobeeLogo from "./StrobeeLogo";

const NAV = [
  { href: "/chat", label: "Chat" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/connect", label: "Connect" },
  { href: "/settings", label: "Settings" },
];

export default function Header() {
  const path = usePathname();
  const { logout } = useAuth();
  const { profile } = useBrandProfile();
  const [menuOpen, setMenuOpen] = useState(false);

  // Primary label = brand name when loaded; fall back to "Strobee" before profile
  // arrives so the first paint isn't a weird blank. Strobee stays as secondary
  // identity so the user sees whose tool this is without it dominating.
  const brandName = profile?.name?.trim() || "Strobee";
  const showStrobeeTag = brandName !== "Strobee";

  return (
    <header className="bg-slate-900 px-4 md:px-5 py-3 flex items-center justify-between relative">
      <div className="flex items-center gap-3">
        <StrobeeLogo size="md" />
        <div>
          <div className="text-white font-bold text-sm">{brandName}</div>
          <div className="text-slate-500 text-[11px] hidden sm:block">
            {showStrobeeTag ? "Growth OS · Strobee" : "The Pulse of Your Brand"}
          </div>
        </div>
      </div>

      {/* Desktop nav */}
      <nav className="hidden md:flex items-center gap-1">
        {NAV.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              path === item.href
                ? "bg-slate-800 text-white"
                : "text-slate-400 hover:text-white"
            }`}
          >
            {item.label}
          </Link>
        ))}
        <button
          onClick={() => { logout(); window.location.href = "/login"; }}
          className="ml-2 px-3 py-1.5 text-xs text-slate-500 hover:text-red-400 transition-colors"
        >
          Logout
        </button>
      </nav>

      {/* Mobile hamburger */}
      <button onClick={() => setMenuOpen(!menuOpen)} className="md:hidden text-slate-400 p-1">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          {menuOpen
            ? <path d="M18 6L6 18M6 6l12 12" />
            : <path d="M4 6h16M4 12h16M4 18h16" />}
        </svg>
      </button>

      {/* Mobile dropdown */}
      {menuOpen && (
        <div className="absolute top-full left-0 right-0 bg-slate-900 border-t border-slate-800 z-40 md:hidden">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMenuOpen(false)}
              className={`block px-5 py-3 text-sm font-semibold border-b border-slate-800 ${
                path === item.href ? "text-white bg-slate-800" : "text-slate-400"
              }`}
            >
              {item.label}
            </Link>
          ))}
          <button
            onClick={() => { logout(); window.location.href = "/login"; }}
            className="block w-full text-left px-5 py-3 text-sm text-slate-500 hover:text-red-400"
          >
            Logout
          </button>
        </div>
      )}
    </header>
  );
}
