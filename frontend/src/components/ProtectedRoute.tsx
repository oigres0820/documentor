import { Navigate, Outlet } from "react-router-dom";
import { useAuthViewModel } from "../viewmodels/AuthViewModel";
import { Spinner } from "./Spinner";

// RNF02 (Seguridad) — bloquea el acceso a las rutas privadas en el frontend
// si no hay un usuario autenticado; la protección real ocurre igualmente en
// el backend (JWT en cada endpoint), esto sólo evita mostrar la pantalla.
export function ProtectedRoute() {
  const { user, loading } = useAuthViewModel();

  if (loading) {
    return (
      <div style={{ display: "flex", justifyContent: "center", padding: 60 }}>
        <Spinner dark />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <Outlet />;
}
