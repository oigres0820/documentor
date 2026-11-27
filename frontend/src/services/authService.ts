// RF17 (adaptado) / RNF02 — registro e inicio de sesión con cuenta real
// (JWT), en vez de la sesión anónima de 24h del IEEE 830 original.
import { apiClient } from "./apiClient";
import type { AuthResponse, User } from "../types";

export const authService = {
  async register(name: string, email: string, password: string): Promise<AuthResponse> {
    const { data } = await apiClient.post<AuthResponse>("/auth/register", { name, email, password });
    return data;
  },

  async login(email: string, password: string): Promise<AuthResponse> {
    const { data } = await apiClient.post<AuthResponse>("/auth/login", { email, password });
    return data;
  },

  async me(): Promise<User> {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  },
};
