import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { cls } from "../lib/format";

const navAdmin = [
  { to: "/", label: "Today", end: true },
  { to: "/schedule", label: "Schedule" },
  { to: "/walks", label: "Walks" },
  { to: "/walkers", label: "Walkers" },
  { to: "/customers", label: "Customers & Dogs" },
  { to: "/payments", label: "Payments" },
  { to: "/map", label: "Map" },
  { to: "/settings", label: "Settings" },
];
const navWalker = [{ to: "/me", label: "My Day", end: true }];

export default function Layout() {
  const { user, logout } = useAuth();
  const items = user?.role === "admin" ? navAdmin : navWalker;
  return (
    <div className="min-h-screen flex">
      <aside className="w-60 bg-white border-r border-slate-200 flex flex-col">
        <div className="p-4 border-b border-slate-200 flex items-center gap-3">
          <img src="/logo.png" alt="MyWaggingGang" className="w-10 h-10 rounded-md object-contain" onError={(e) => ((e.target as HTMLImageElement).src = "/logo.svg")} />
          <div>
            <div className="font-semibold text-brand-dog leading-tight">MyWaggingGang</div>
            <div className="text-xs text-slate-500">Downtown Manhattan</div>
          </div>
        </div>
        <nav className="flex-1 p-2 space-y-1">
          {items.map((i) => (
            <NavLink
              key={i.to}
              to={i.to}
              end={i.end}
              className={({ isActive }) =>
                cls(
                  "block px-3 py-2 rounded-md text-sm font-medium",
                  isActive ? "bg-brand text-white" : "text-slate-700 hover:bg-slate-100",
                )
              }
            >
              {i.label}
            </NavLink>
          ))}
        </nav>
        <div className="p-3 border-t border-slate-200 text-xs">
          <div className="font-medium">{user?.full_name}</div>
          <div className="text-slate-500">{user?.email}</div>
          <button onClick={logout} className="mt-2 text-brand-dog hover:underline">Sign out</button>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
}
