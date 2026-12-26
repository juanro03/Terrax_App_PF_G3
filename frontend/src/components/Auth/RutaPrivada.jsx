import { Navigate, Outlet } from "react-router-dom";

// Páginas internas: sin sesión guardada, se vuelve al login
const RutaPrivada = () =>
  localStorage.getItem("accessToken") ? <Outlet /> : <Navigate to="/login" replace />;

export default RutaPrivada;
