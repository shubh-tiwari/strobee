"use client";
import { useState, useEffect } from "react";
import { isLoggedIn, setTokens, clearTokens } from "../auth";
import { apiJSON } from "../api";
import type { TokenResponse } from "../types";

export function useAuth() {
  const [loggedIn, setLoggedIn] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoggedIn(isLoggedIn());
    setLoading(false);
  }, []);

  async function signup(name: string, email: string, password: string) {
    const data = await apiJSON<TokenResponse>("/auth/signup", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
    setTokens(data.access_token, data.refresh_token);
    setLoggedIn(true);
    return data;
  }

  async function login(email: string, password: string) {
    const data = await apiJSON<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setTokens(data.access_token, data.refresh_token);
    setLoggedIn(true);
    return data;
  }

  function logout() {
    clearTokens();
    setLoggedIn(false);
  }

  return { loggedIn, loading, signup, login, logout };
}
