import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { AlertTriangle, Bug, CheckCircle2, ExternalLink, MapPin, Radio, ShieldAlert } from "lucide-react";
import { api, EntomologySite, IhipSummary, MalariaCase, RRTAlert } from "../api";
import { dict, Lang } from "../i18n";

type MapLayerType = "g_roads" | "g_hybrid" | "g_terrain" | "osm";

const MAP_LAYERS: Record<MapLayerType, { label: string; url: string; attribution: string }> = {
  g_roads: {
    label: "Google Roads",
    url: "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}",
    attribution: "&copy; Google Maps | NCVBDC GIS",
  },
  g_hybrid: {
    label: "Google Satellite",
    url: "https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
    attribution: "&copy; Google Satellite | NCVBDC GIS",
  },
  g_terrain: {
    label: "Google Terrain",
    url: "https://mt1.google.com/vt/lyrs=p&x={x}&y={y}&z={z}",
    attribution: "&copy; Google Terrain | NCVBDC GIS",
  },
  osm: {
    label: "OSM Fallback",
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: "&copy; OpenStreetMap contributors | NCVBDC GIS",
  },
};

interface Props {
  lang: Lang;
  district?: string;
  summary: IhipSummary | null;
  onRefresh: () => void;
}

export function GisFociView({ lang, district, summary, onRefresh }: Props) {
  const t = dict[lang];
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  const [mapType, setMapType] = useState<MapLayerType>("g_roads");
  const [pins, setPins] = useState<MalariaCase[]>([]);
  const [alerts, setAlerts] = useState<RRTAlert[]>([]);
  const [breedingSites, setBreedingSites] = useState<EntomologySite[]>([]);
  const [showEntomology, setShowEntomology] = useState<boolean>(true);
  const [showHotspots, setShowHotspots] = useState<boolean>(true);
  const [teamInputs, setTeamInputs] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);

  const loadGis = async () => {
    const [data, sites] = await Promise.all([
      api.getGisFoci(district),
      api.listEntomologySites({ district }).catch(() => [] as EntomologySite[]),
    ]);
    setPins(data.pins);
    setAlerts(data.rrt_alerts);
    setBreedingSites(sites);
  };

  useEffect(() => {
    loadGis();
  }, [summary, district]);

  useEffect(() => {
    if (!mapRef.current) return;
    if (district === "Alluri Sitharama Raju") {
      mapRef.current.setView([18.02, 82.45], 9);
    } else {
      mapRef.current.setView([21.5, 85.2], 5);
    }
  }, [district]);

  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return;
    const map = L.map(mapContainerRef.current).setView(
      district === "Alluri Sitharama Raju" ? [18.02, 82.45] : [21.5, 85.2],
      district === "Alluri Sitharama Raju" ? 9 : 5
    );
    const layerCfg = MAP_LAYERS[mapType];
    const tl = L.tileLayer(layerCfg.url, {
      attribution: layerCfg.attribution,
      maxZoom: 20,
    }).addTo(map);
    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    tileLayerRef.current = tl;
    layerGroupRef.current = group;

    return () => {
      map.remove();
      mapRef.current = null;
      tileLayerRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (tileLayerRef.current) {
      map.removeLayer(tileLayerRef.current);
    }
    const layerCfg = MAP_LAYERS[mapType];
    tileLayerRef.current = L.tileLayer(layerCfg.url, {
      attribution: layerCfg.attribution,
      maxZoom: 20,
    }).addTo(map);
  }, [mapType]);

  useEffect(() => {
    const group = layerGroupRef.current;
    if (!group) return;
    group.clearLayers();

    pins.forEach((p: MalariaCase & { location_shared?: boolean }) => {
      const color =
        p.species === "Negative"
          ? "#15803D"
          : p.species === "P. falciparum"
            ? "#BA1A1A"
            : "#B45309";
      if (showHotspots && p.species !== "Negative") {
        L.circle([p.latitude, p.longitude], {
          radius: p.species === "P. falciparum" ? 1800 : 1200,
          color: "transparent",
          fillColor: p.species === "P. falciparum" ? "#EF4444" : "#F59E0B",
          fillOpacity: 0.16,
          interactive: false,
        }).addTo(group);
      }
      if (p.location_shared) {
        L.circleMarker([p.latitude, p.longitude], {
          radius: 15,
          color: "#0D9488",
          weight: 2,
          fillColor: "#14B8A6",
          fillOpacity: 0.25,
        }).addTo(group);
      }
      const gpsBadge = p.location_shared
        ? `<span style="background:#0D9488;color:#fff;padding:1px 6px;border-radius:999px;font-size:10px;font-weight:700;margin-left:4px;">GPS Live</span>`
        : "";
      L.circleMarker([p.latitude, p.longitude], {
        radius: p.severe_danger_signs ? 10 : 7,
        color: "#FFFFFF",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.9,
      })
        .bindPopup(
          `<div style="font-size:12px;line-height:1.4">
            <strong>${p.patient_name || p.case_uid}</strong> (${p.species})${gpsBadge}<br/>
            ${p.village}, ${p.block}, ${p.district}<br/>
            <em>${p.regimen_name}</em><br/>
            <a href="https://www.google.com/maps/dir/?api=1&destination=${p.latitude},${p.longitude}" target="_blank" rel="noreferrer" style="color:#1B3A6B;font-weight:bold;text-decoration:underline;">Open in Google Maps &rarr;</a>
          </div>`
        )
        .addTo(group);
    });

    alerts.forEach((a) => {
      L.circle([a.latitude, a.longitude], {
        radius: 1000,
        color: a.status === "Open" ? "#BA1A1A" : "#1B3A6B",
        fillColor: a.status === "Open" ? "#BA1A1A" : "#1B3A6B",
        fillOpacity: 0.14,
        weight: 2,
      })
        .bindPopup(
          `<strong>${a.alert_uid} — ${a.severity}</strong><br/>${a.village}, ${a.block}<br/>1km Cluster Cases: ${a.case_count_1km}`
        )
        .addTo(group);
    });

    if (showEntomology) {
      breedingSites.forEach((s) => {
        const isHighOrActive = s.status === "Active" || s.larval_density === "High";
        const siteColor = isHighOrActive ? "#7C3AED" : "#0D9488";
        L.circleMarker([s.latitude, s.longitude], {
          radius: isHighOrActive ? 9 : 7,
          color: "#FFFFFF",
          weight: 2,
          fillColor: siteColor,
          fillOpacity: 0.92,
        })
          .bindPopup(
            `<div style="font-size:12px;line-height:1.45">
              <strong style="color:${siteColor}">Larval Breeding Site • ${s.site_uid}</strong><br/>
              <strong>${s.village}</strong> (${s.block})<br/>
              Habitat: ${s.habitat_type} • Vector: <em>${s.vector_species}</em><br/>
              Larval Density: <strong>${s.larval_density}</strong> • Status: <strong>${s.status}</strong><br/>
              Intervention: ${s.intervention}
            </div>`
          )
          .addTo(group);
      });
    }
  }, [pins, alerts, breedingSites, showEntomology, showHotspots]);

  const handleDispatch = async (alertId: number) => {
    const team = teamInputs[alertId]?.trim() || "District RRT Alpha-1";
    setBusyId(alertId);
    try {
      await api.dispatchRrt(alertId, team, "Dispatched");
      await loadGis();
      onRefresh();
    } finally {
      setBusyId(null);
    }
  };

  const m4 = summary?.m4_consolidated;

  return (
    <div className="space-y-5">
      {/* Spacious KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <div className="gov-card rounded border border-[#E2E8F0] border-t-4 border-t-[#1B3A6B] bg-white p-4 shadow-xs">
          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
            {t.kpiTested}
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#1B3A6B]">
            {m4?.total_suspects_tested ?? "—"}
          </div>
          <div className="mt-1 text-xs text-[#64748B]">IHIP M1 + M2 Denominator</div>
        </div>

        <div className="gov-card rounded border border-[#E2E8F0] border-t-4 border-t-[#BA1A1A] bg-white p-4 shadow-xs">
          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
            {t.kpiPositive}
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#BA1A1A]">
            {m4?.total_positive ?? "—"}
          </div>
          <div className="mt-1 text-xs text-[#64748B]">
            Pf: {m4?.pf_cases ?? 0} | Pv: {m4?.pv_cases ?? 0}
          </div>
        </div>

        <div className="gov-card rounded border border-[#E2E8F0] border-t-4 border-t-[#B45309] bg-white p-4 shadow-xs">
          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
            {t.kpiImported}
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#B45309]">
            {m4?.imported_cases ?? "—"}
          </div>
          <div className="mt-1 text-xs text-[#64748B]">
            Indigenous: {m4?.indigenous_cases ?? 0}
          </div>
        </div>

        <div className="gov-card rounded border border-[#E2E8F0] border-t-4 border-t-[#15803D] bg-white p-4 shadow-xs">
          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
            {t.kpiAdherence}
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#15803D]">
            {m4 ? `${m4.avg_14d_pq_adherence_pct}%` : "—"}
          </div>
          <div className="mt-1 text-xs text-[#64748B]">Radical Cure Follow-Up</div>
        </div>

        <div className="gov-card rounded border border-[#E2E8F0] border-t-4 border-t-[#0F766E] bg-white p-4 shadow-xs">
          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
            {t.kpiTpr}
          </div>
          <div className="mt-1.5 text-2xl font-bold text-[#0F766E]">
            {m4 ? `${m4.test_positivity_rate_pct}%` : "—"}
          </div>
          <div className="mt-1 text-xs text-[#64748B]">Target 2027: 0 Indigenous</div>
        </div>
      </div>

      {/* Large GIS Map + Floating RRT Drawer (equal height stretched) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12 xl:items-stretch">
        <section
          aria-label="GIS Foci Map"
          className="gov-card flex h-full flex-col rounded border border-[#E2E8F0] bg-white p-4 shadow-xs xl:col-span-8"
        >
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2.5">
            <div className="flex items-center gap-2">
              <MapPin className="h-5 w-5 text-[#1B3A6B]" />
              <h2 className="text-base font-bold text-[#0F172A]">
                Google Maps GIS Foci &amp; 1 km Cluster Map
              </h2>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
              <div className="flex items-center gap-1 rounded border border-[#CBD5E1] bg-[#F8FAFC] p-0.5">
                {(Object.keys(MAP_LAYERS) as MapLayerType[]).map((k) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setMapType(k)}
                    className={`rounded px-2 py-0.5 text-[11px] font-bold ${
                      mapType === k
                        ? "bg-[#1B3A6B] text-white"
                        : "text-[#475569] hover:text-[#1B3A6B]"
                    }`}
                  >
                    {MAP_LAYERS[k].label}
                  </button>
                ))}
              </div>
              <button
                type="button"
                onClick={() => setShowEntomology((v) => !v)}
                className={`inline-flex items-center gap-1 rounded border px-2 py-1 text-[11px] font-bold transition-colors ${
                  showEntomology
                    ? "border-[#7C3AED] bg-[#F5F3FF] text-[#6D28D9]"
                    : "border-[#CBD5E1] bg-white text-[#64748B]"
                }`}
              >
                <Bug className="h-3 w-3" />
                Larval Sites ({breedingSites.length})
              </button>
              <button
                type="button"
                onClick={() => setShowHotspots((v) => !v)}
                className={`inline-flex items-center gap-1 rounded border px-2 py-1 text-[11px] font-bold transition-colors ${
                  showHotspots
                    ? "border-[#DC2626] bg-[#FEF2F2] text-[#B91C1C]"
                    : "border-[#CBD5E1] bg-white text-[#64748B]"
                }`}
              >
                <Radio className="h-3 w-3" />
                Hotspot Rings
              </button>
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#BA1A1A]" /> Pf
              </span>
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#B45309]" /> Pv
              </span>
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#15803D]" /> Neg
              </span>
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#7C3AED]" /> Breeding
              </span>
            </div>
          </div>
          <div
            ref={mapContainerRef}
            className="relative isolate z-0 min-h-[360px] w-full flex-1 overflow-hidden rounded-lg border border-[#CBD5E1] sm:min-h-[520px]"
          />
        </section>

        <section
          aria-label="RRT Outbreak Alerts"
          className="gov-card flex h-full flex-col rounded border border-[#E2E8F0] bg-white p-4 shadow-xs xl:col-span-4"
        >
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2.5">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-[#BA1A1A]" />
              <h2 className="text-base font-bold text-[#0F172A]">RRT Outbreak Drawer</h2>
            </div>
            <span className="rounded-full bg-[#FEE2E2] px-2.5 py-0.5 text-[11px] font-bold text-[#BA1A1A]">
              {alerts.filter((a) => a.status === "Open").length} Open
            </span>
          </div>

          <div className="space-y-3">
            {alerts.map((a) => (
              <div
                key={a.id}
                className={`rounded border p-3.5 ${
                  a.status === "Open"
                    ? "border-[#FCA5A5] bg-[#FEF2F2]"
                    : "border-[#E2E8F0] bg-[#F8FAFC]"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-[#0F172A]">
                    {a.alert_uid} — {a.village}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                      a.status === "Open"
                        ? "bg-[#BA1A1A] text-white"
                        : "bg-[#15803D] text-white"
                    }`}
                  >
                    {a.status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-[#334155]">
                  {a.block}, {a.district} • 1 km Cluster: <strong>{a.case_count_1km} cases</strong>{" "}
                  ({a.severity})
                </p>
                <a
                  href={`https://www.google.com/maps/dir/?api=1&destination=${a.latitude},${a.longitude}`}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-bold text-[#1B3A6B] hover:underline"
                >
                  <ExternalLink className="h-3 w-3" /> Google Maps Directions
                </a>

                {a.status === "Open" ? (
                  <div className="mt-2.5 flex gap-2">
                    <input
                      type="text"
                      placeholder="Assign RRT Unit (e.g. Paderu RRT-1)"
                      value={teamInputs[a.id] ?? ""}
                      onChange={(e) =>
                        setTeamInputs((prev) => ({ ...prev, [a.id]: e.target.value }))
                      }
                      className="w-full rounded-lg border border-[#94A3B8] bg-white px-2.5 py-1.5 text-xs"
                    />
                    <button
                      type="button"
                      disabled={busyId === a.id}
                      onClick={() => handleDispatch(a.id)}
                      className="shrink-0 rounded-lg bg-[#1B3A6B] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
                    >
                      {busyId === a.id ? "..." : "Dispatch"}
                    </button>
                  </div>
                ) : (
                  <div className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-[#15803D]">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    <span>{a.assigned_team}</span>
                  </div>
                )}
              </div>
            ))}
            {alerts.length === 0 && (
              <div className="flex items-center gap-2 text-xs text-[#64748B]">
                <AlertTriangle className="h-4 w-4" /> No active RRT cluster alerts.
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
