import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuthViewModel } from "../viewmodels/AuthViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";

// RF17 (adaptado) / RNF02 — registro de cuenta real (JWT + bcrypt), en vez
// de la sesión anónima de 24h del IEEE 830 original.
export function RegisterView() {
  const { register, loading } = useAuthViewModel();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("La contraseña debe tener al menos 8 caracteres.");
      return;
    }
    try {
      await register(name, email, password);
      navigate("/dashboard");
    } catch (err: any) {
      setError(err?.message ?? "No fue posible completar el registro.");
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2 style={{ marginTop: 0 }}>Crear cuenta</h2>
      {error && <Alert type="error">{error}</Alert>}
      <div style={{ marginBottom: 14 }}>
        <label className="dm-label" htmlFor="name">
          Nombre completo
        </label>
        <input id="name" required className="dm-input" value={name} onChange={(e) => setName(e.target.value)} />
      </div>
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
          Contraseña (mínimo 8 caracteres)
        </label>
        <input
          id="password"
          type="password"
          required
          minLength={8}
          className="dm-input"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
      </div>
      <button type="submit" className="dm-btn dm-btn-primary" style={{ width: "100%" }} disabled={loading}>
        {loading ? <Spinner /> : "Registrarme"}
      </button>
      <p style={{ textAlign: "center", marginTop: 16, fontSize: 14 }}>
        ¿Ya tienes una cuenta? <Link to="/login">Inicia sesión</Link>
      </p>
    </form>
  );
}
