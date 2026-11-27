import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuthViewModel } from "../viewmodels/AuthViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";

// RF17 (adaptado) / RNF02 — inicio de sesión con cuenta real (JWT).
export function LoginView() {
  const { login, loading } = useAuthViewModel();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err: any) {
      setError(err?.message ?? "No fue posible iniciar sesión.");
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2 style={{ marginTop: 0 }}>Iniciar sesión</h2>
      {error && <Alert type="error">{error}</Alert>}
      <div style={{ marginBottom: 14 }}>
        <label className="dm-label" htmlFor="email">
          Correo electrónico
        </label>
        <input
          id="email"
          type="email"
          required
          className="dm-input"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </div>
      <div style={{ marginBottom: 18 }}>
        <label className="dm-label" htmlFor="password">
          Contraseña
        </label>
        <input
          id="password"
          type="password"
          required
          className="dm-input"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
      </div>
      <button type="submit" className="dm-btn dm-btn-primary" style={{ width: "100%" }} disabled={loading}>
        {loading ? <Spinner /> : "Ingresar"}
      </button>
      <p style={{ textAlign: "center", marginTop: 16, fontSize: 14 }}>
        ¿No tienes una cuenta? <Link to="/register">Regístrate</Link>
      </p>
    </form>
  );
}
