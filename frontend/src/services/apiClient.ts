// RNF02 (Seguridad) — cliente HTTP compartido: adjunta el JWT guardado como
// header Authorization en cada petición (interceptor más abajo), y RNF03
// (Fiabilidad) — traduce errores de red/HTTP a mensajes claros en español.
import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const apiClient = axios.create({ baseURL });

const TOKEN_STORAGE_KEY = "documentor_token";

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_STORAGE_KEY, token);
    else localStorage.removeItem(TOKEN_STORAGE_KEY);
  } catch {
    // almacenamiento no disponible: la sesión simplemente no persiste entre recargas
  }
}

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function extractErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (error.code === "ERR_NETWORK") {
      return "No fue posible comunicarse con el servidor. Verifica tu conexión e inténtalo nuevamente.";
    }
  }
  return "Ocurrió un error inesperado. Intenta nuevamente.";
}
