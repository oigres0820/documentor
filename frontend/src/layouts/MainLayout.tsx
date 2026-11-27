import { Link, Outlet, useNavigate } from "react-router-dom";
import { useAuthViewModel } from "../viewmodels/AuthViewModel";

export function MainLayout() {
  const { user, logout } = useAuthViewModel();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div>
      <nav className="dm-navbar">
        <Link to="/dashboard" style={{ fontWeight: 700, fontSize: 18 }}>
          DocuMentor
        </Link>
        <div className="dm-navbar-links">
          <Link to="/dashboard">Historial</Link>
          <Link to="/documents/new">Cargar plantilla</Link>
          {user && <span style={{ opacity: 0.85 }}>{user.name}</span>}
          <button
            onClick={handleLogout}
            className="dm-btn dm-btn-outline"
            style={{ color: "#fff", borderColor: "rgba(255,255,255,0.5)" }}
          >
            Cerrar sesión
          </button>
        </div>
      </nav>
      <Outlet />
    </div>
  );
}
