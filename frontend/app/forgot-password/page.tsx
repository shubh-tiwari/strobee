"use client";
import { useState } from "react";
import Link from "next/link";
import StrobeeLogo from "@/components/StrobeeLogo";
import { apiJSON } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiJSON("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setSent(true);
    } catch (e: any) {
      setError(e.message || "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-full flex items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <Link href="/" className="inline-block">
            <StrobeeLogo size="lg" className="mx-auto mb-3" />
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">Reset Password</h1>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
          {sent ? (
            <div className="text-center py-4">
              <div className="text-3xl mb-3">📧</div>
              <h2 className="font-bold text-slate-900 mb-2">Check your email</h2>
              <p className="text-sm text-slate-500 leading-relaxed">
                If <strong>{email}</strong> is registered, you&apos;ll receive a password reset link.
                Check your inbox (and spam folder).
              </p>
              <p className="text-sm text-slate-400 mt-4">Link expires in 15 minutes.</p>
              <Link href="/login" className="inline-block mt-6 text-sm text-amber-600 font-semibold hover:text-amber-700">
                Back to login
              </Link>
            </div>
          ) : (
            <>
              <p className="text-sm text-slate-500 mb-4">
                Enter your email and we&apos;ll send you a link to reset your password.
              </p>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">Email</label>
                  <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="founder@brand.com" required
                    className="w-full px-3 py-2.5 rounded-lg border border-slate-200 bg-slate-50 text-sm focus:outline-none focus:border-amber-500 focus:ring-1 focus:ring-amber-500" />
                </div>
                {error && <p className="text-sm text-red-600 bg-red-50 rounded-lg px-3 py-2">{error}</p>}
                <button type="submit" disabled={loading}
                  className="w-full py-2.5 bg-slate-900 text-white font-semibold rounded-lg hover:bg-slate-800 transition-colors disabled:opacity-50 text-sm">
                  {loading ? "..." : "Send Reset Link"}
                </button>
              </form>
              <p className="text-center text-xs text-slate-400 mt-4">
                <Link href="/login" className="text-amber-600 font-semibold">Back to login</Link>
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
