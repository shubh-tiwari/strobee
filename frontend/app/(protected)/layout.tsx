"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { isLoggedIn, consumeAuthFromHash } from "@/lib/auth";
import Header from "@/components/Header";

export default function ProtectedLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();

  useEffect(() => {
    // Pick up tokens passed from www domain via URL hash
    consumeAuthFromHash();

    if (!isLoggedIn()) {
      router.push("/login");
    }
  }, [router]);

  return (
    <div className="h-full flex flex-col">
      <Header />
      <main className="flex-1 overflow-hidden">{children}</main>
    </div>
  );
}
