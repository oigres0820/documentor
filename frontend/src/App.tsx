import { BrowserRouter } from "react-router-dom";
import { AuthProvider } from "./viewmodels/AuthViewModel";
import { AppRouter } from "./router/AppRouter";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRouter />
      </AuthProvider>
    </BrowserRouter>
  );
}
