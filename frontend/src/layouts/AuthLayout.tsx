import { Outlet } from "react-router-dom";

export function AuthLayout() {
  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "linear-gradient(135deg, #1f4e79 0%, #2ca58d 100%)",
        padding: 20,
      }}
    >
      <div style={{ width: "100%", maxWidth: 420 }}>
        <h1 style={{ textAlign: "center", color: "#fff", marginBottom: 24 }}>DocuMentor</h1>
        <div className="dm-card">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
