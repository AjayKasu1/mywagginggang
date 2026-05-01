import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { useAuth } from "./hooks/useAuth";
import Customers from "./pages/Customers";
import Login from "./pages/Login";
import MapPage from "./pages/MapPage";
import MyDay from "./pages/MyDay";
import Payments from "./pages/Payments";
import Schedule from "./pages/Schedule";
import Settings from "./pages/Settings";
import Today from "./pages/Today";
import Walkers from "./pages/Walkers";
import Walks from "./pages/Walks";

function Protected({ children }: { children: JSX.Element }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8 text-slate-500">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected><Layout /></Protected>}>
        {user?.role === "walker" ? (
          <>
            <Route index element={<Navigate to="/me" replace />} />
            <Route path="me" element={<MyDay />} />
            <Route path="*" element={<Navigate to="/me" replace />} />
          </>
        ) : (
          <>
            <Route index element={<Today />} />
            <Route path="schedule" element={<Schedule />} />
            <Route path="walks" element={<Walks />} />
            <Route path="walkers" element={<Walkers />} />
            <Route path="customers" element={<Customers />} />
            <Route path="payments" element={<Payments />} />
            <Route path="map" element={<MapPage />} />
            <Route path="settings" element={<Settings />} />
            <Route path="me" element={<MyDay />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </>
        )}
      </Route>
    </Routes>
  );
}
