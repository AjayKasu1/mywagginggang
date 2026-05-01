import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { fmtTime } from "../lib/format";
import type { Walk, Walker } from "../types";

// Approximate lat/lon for the seed addresses (mirrors backend mock geocode)
const APPROX: Record<string, [number, number]> = {
  "400 chambers": [40.7177, -74.014],
  "212 warren": [40.7167, -74.0125],
  "210 warren": [40.7166, -74.0124],
  "200 chambers": [40.7167, -74.0107],
  "80 chambers": [40.7146, -74.0073],
  "200 north end": [40.7151, -74.0163],
  "211 north end": [40.7158, -74.0164],
  "300 north end": [40.7176, -74.0167],
  "450 north end": [40.7196, -74.0177],
  "20 river terrace": [40.7159, -74.0173],
  "2 river terrace": [40.7142, -74.0166],
  "41 river terrace": [40.7166, -74.0177],
  "350 south end": [40.7106, -74.0162],
  "350 albany": [40.7112, -74.0157],
  "456 washington": [40.7197, -74.0107],
  "481 washington": [40.7202, -74.0114],
  "311 greenwich": [40.7176, -74.0095],
  "4 white": [40.718, -74.005],
  "7 dey": [40.7106, -74.0099],
};

function geo(addr: string | null): [number, number] | null {
  if (!addr) return null;
  const a = addr.toLowerCase();
  for (const [k, v] of Object.entries(APPROX)) if (a.includes(k)) return v;
  return null;
}

export default function MapPage() {
  const apiKey = (import.meta.env.VITE_GOOGLE_MAPS_API_KEY as string) || "";
  const walks = useQuery({ queryKey: ["walks-today"], queryFn: () => api.get<Walk[]>("/api/walks/today") });
  const walkers = useQuery({ queryKey: ["walkers"], queryFn: () => api.get<Walker[]>("/api/walkers") });
  const colorFor = new Map<number, string>();
  walkers.data?.forEach((w) => colorFor.set(w.id, w.color));

  // BBox over BPC/Tribeca: project lat/lon to SVG coords
  const minLat = 40.7095, maxLat = 40.7215, minLon = -74.019, maxLon = -74.003;
  const W = 800, H = 600;
  const px = ([lat, lon]: [number, number]): [number, number] => [
    ((lon - minLon) / (maxLon - minLon)) * W,
    H - ((lat - minLat) / (maxLat - minLat)) * H,
  ];

  // Group by walker for path lines
  const groups = new Map<number, Walk[]>();
  walks.data?.forEach((w) => {
    if (!w.walker_id) return;
    const list = groups.get(w.walker_id) ?? [];
    list.push(w);
    groups.set(w.walker_id, list);
  });

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold mb-1">Map</h1>
      <p className="text-sm text-slate-500 mb-4">
        {apiKey ? "Live Google Maps view will render here once Google Maps JS is wired (TODO)." : "Showing schematic offline view (set VITE_GOOGLE_MAPS_API_KEY for the real map)."}
      </p>
      <div className="card p-4 overflow-auto">
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-[60vh] bg-slate-50 rounded">
          {/* faint grid */}
          {Array.from({ length: 10 }, (_, i) => (
            <line key={`v${i}`} x1={(i * W) / 10} y1={0} x2={(i * W) / 10} y2={H} stroke="#e2e8f0" strokeWidth={0.5} />
          ))}
          {Array.from({ length: 10 }, (_, i) => (
            <line key={`h${i}`} x1={0} y1={(i * H) / 10} x2={W} y2={(i * H) / 10} stroke="#e2e8f0" strokeWidth={0.5} />
          ))}
          {/* lines per walker */}
          {[...groups.entries()].map(([wid, ws]) => {
            const sorted = ws.sort((a, b) => a.scheduled_start.localeCompare(b.scheduled_start));
            const pts = sorted
              .map((w) => geo(w.address))
              .filter(Boolean) as [number, number][];
            const path = pts.map((p, i) => (i === 0 ? "M" : "L") + px(p).join(",")).join(" ");
            return <path key={wid} d={path} stroke={colorFor.get(wid) || "#64748b"} fill="none" strokeWidth={2} strokeOpacity={0.6} />;
          })}
          {/* markers */}
          {walks.data?.map((w) => {
            const g = geo(w.address);
            if (!g) return null;
            const [x, y] = px(g);
            const c = w.walker_id ? colorFor.get(w.walker_id) || "#64748b" : "#94a3b8";
            return (
              <g key={w.id}>
                <circle cx={x} cy={y} r={8} fill={c} stroke="#fff" strokeWidth={2} />
                <text x={x + 12} y={y + 4} fontSize={11} fill="#0f172a">
                  {fmtTime(w.scheduled_start)} {w.dog_name}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
