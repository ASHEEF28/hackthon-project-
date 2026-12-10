"use client";

import type { MouseEvent } from "react";
import { GoogleMap, Marker, Polyline, useJsApiLoader } from "@react-google-maps/api";
import { Crosshair, MapPin, Navigation, ShieldCheck } from "lucide-react";
import { formatDistance, formatTimeGap, GOOGLE_MAPS_LIBRARIES } from "@/lib/utils";

type Point = {
  lat: number;
  lng: number;
  label: string;
  zone?: string | null;
};

type Props = {
  lost?: Point;
  found?: Point;
  desk?: Point;
  extraPoints?: Array<Point & { kind: "lost" | "found" | "desk" }>;
  distanceMeters?: number;
  timeGapMinutes?: number;
  plausibility?: string;
  pickerMode?: boolean;
  pickedPoint?: { lat: number; lng: number };
  onPickLocation?: (lat: number, lng: number) => void;
};

const containerStyle = {
  width: "100%",
  height: "320px",
};

function CampusFallbackMap({
  lost,
  found,
  desk,
  extraPoints,
  distanceMeters,
  timeGapMinutes,
  plausibility,
  pickerMode,
  pickedPoint,
  onPickLocation,
}: Props) {
  const allPoints = [
    ...(lost ? [{ ...lost, kind: "lost" as const }] : []),
    ...(found ? [{ ...found, kind: "found" as const }] : []),
    ...(desk ? [{ ...desk, kind: "desk" as const }] : []),
    ...(extraPoints || []),
    ...(pickerMode && pickedPoint
      ? [{ lat: pickedPoint.lat, lng: pickedPoint.lng, label: "Selected Pin", zone: "Selected Pin", kind: "lost" as const }]
      : []),
  ];

  const lats = allPoints.map((p) => p.lat);
  const lngs = allPoints.map((p) => p.lng);
  const minLat = Math.min(17.438, ...(lats.length ? lats : [17.44])) - 0.0012;
  const maxLat = Math.max(17.444, ...(lats.length ? lats : [17.442])) + 0.0012;
  const minLng = Math.min(78.348, ...(lngs.length ? lngs : [78.35])) - 0.0012;
  const maxLng = Math.max(78.353, ...(lngs.length ? lngs : [78.352])) + 0.0012;

  const project = (lat: number, lng: number) => {
    const x = 60 + ((lng - minLng) / Math.max(0.0005, maxLng - minLng)) * 480;
    const y = 260 - ((lat - minLat) / Math.max(0.0005, maxLat - minLat)) * 200;
    return { x, y };
  };

  const handleSvgClick = (e: MouseEvent<SVGSVGElement>) => {
    if (!pickerMode || !onPickLocation) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const viewX = ((e.clientX - rect.left) / rect.width) * 600;
    const viewY = ((e.clientY - rect.top) / rect.height) * 320;
    const lngRatio = Math.max(0, Math.min(1, (viewX - 60) / 480));
    const latRatio = Math.max(0, Math.min(1, (260 - viewY) / 200));
    const clickedLat = Number((minLat + latRatio * (maxLat - minLat)).toFixed(4));
    const clickedLng = Number((minLng + lngRatio * (maxLng - minLng)).toFixed(4));
    onPickLocation(clickedLat, clickedLng);
  };

  const lostXY = lost ? project(lost.lat, lost.lng) : null;
  const foundXY = found ? project(found.lat, found.lng) : null;
  const deskXY = desk ? project(desk.lat, desk.lng) : null;

  const polylinePoints = [lostXY, foundXY, deskXY]
    .filter(Boolean)
    .map((pt) => `${pt!.x},${pt!.y}`)
    .join(" ");

  return (
    <div className="relative h-[320px] w-full overflow-hidden bg-gradient-to-br from-slate-950/90 via-indigo-950/60 to-slate-950/90">
      <svg
        viewBox="0 0 600 320"
        onClick={handleSvgClick}
        className={`h-full w-full ${pickerMode ? "cursor-crosshair" : ""}`}
        role="img"
        aria-label="Interactive campus map showing lost location, found location, and security pickup desk"
      >
        <defs>
          <pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse">
            <path d="M 30 0 L 0 0 0 30" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="0.7" />
          </pattern>
        </defs>
        <rect width="600" height="320" fill="url(#grid)" />

        <path d="M 40 240 Q 250 180 540 120" fill="none" stroke="rgba(148,163,184,0.22)" strokeWidth="10" strokeLinecap="round" />
        <path d="M 140 40 L 340 290" fill="none" stroke="rgba(148,163,184,0.18)" strokeWidth="8" strokeLinecap="round" />

        {polylinePoints && (
          <polyline
            points={polylinePoints}
            fill="none"
            stroke="#FBBF24"
            strokeWidth="4"
            strokeDasharray="8 6"
            strokeLinecap="round"
          />
        )}

        {allPoints.map((pt, idx) => {
          const { x, y } = project(pt.lat, pt.lng);
          const color =
            pt.kind === "lost" ? "#60A5FA" : pt.kind === "found" ? "#34D399" : "#FBBF24";
          const letter = pt.kind === "lost" ? "L" : pt.kind === "found" ? "F" : "D";
          return (
            <g key={`${pt.kind}-${idx}-${pt.label}`}>
              <circle cx={x} cy={y} r="20" fill={color} opacity="0.22" />
              <circle cx={x} cy={y} r="12" fill={color} stroke="#0F172A" strokeWidth="2.5" />
              <text
                x={x}
                y={y + 4}
                textAnchor="middle"
                fontSize="11"
                fontWeight="bold"
                fill="#0F172A"
              >
                {letter}
              </text>
              <rect
                x={Math.min(Math.max(x - 65, 8), 460)}
                y={Math.max(y - 38, 8)}
                width="130"
                height="20"
                rx="8"
                fill="rgba(15, 23, 42, 0.85)"
                stroke="rgba(255,255,255,0.2)"
              />
              <text
                x={Math.min(Math.max(x - 65, 8), 460) + 65}
                y={Math.max(y - 38, 8) + 14}
                textAnchor="middle"
                fontSize="10"
                fill="#F8FAFC"
              >
                {pt.zone || pt.label.slice(0, 20)}
              </text>
            </g>
          );
        })}
      </svg>

      {lost && found && (
        <div className="glass-panel absolute bottom-3 left-3 max-w-xs rounded-2xl p-3.5 text-xs text-slate-100">
          <p className="flex items-center gap-1.5 font-semibold text-amber-300">
            <Navigation className="h-3.5 w-3.5" aria-hidden="true" />
            Likely movement path
          </p>
          <p className="mt-1 text-slate-200">
            {lost.zone || lost.label} → {found.zone || found.label}
            {typeof distanceMeters === "number" ? ` • ${formatDistance(distanceMeters)}` : ""}
            {typeof timeGapMinutes === "number" ? ` • ${formatTimeGap(timeGapMinutes)}` : ""}
          </p>
          {plausibility && (
            <p className="mt-1 font-medium text-emerald-300">
              Location plausibility: {plausibility}
            </p>
          )}
        </div>
      )}

      <div className="absolute right-3 top-3 rounded-full border border-white/15 bg-slate-950/65 px-3 py-1 text-[11px] font-medium text-slate-200 backdrop-blur-md">
        {pickerMode
          ? "Click anywhere on map to drop pin"
          : "Campus Vector Fallback (add NEXT_PUBLIC_GOOGLE_MAPS_API_KEY for live tiles)"}
      </div>
    </div>
  );
}

export default function GoogleMapView(props: Props) {
  const {
    lost,
    found,
    desk,
    extraPoints,
    distanceMeters,
    timeGapMinutes,
    plausibility,
    pickerMode,
    pickedPoint,
    onPickLocation,
  } = props;
  const apiKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || "";

  const { isLoaded, loadError } = useJsApiLoader({
    id: "khojai-google-maps",
    googleMapsApiKey: apiKey,
    libraries: GOOGLE_MAPS_LIBRARIES,
  });

  const center = pickedPoint || found || lost || desk || { lat: 17.4408, lng: 78.3505 };
  const path = [lost, found, desk].filter(Boolean) as Point[];

  return (
    <section
      aria-label="Google Maps lost and found location view"
      className="glass-card overflow-hidden rounded-3xl"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-3.5">
        <div>
          <p className="flex items-center gap-1.5 text-sm font-bold text-white">
            {pickerMode ? (
              <Crosshair className="h-4 w-4 text-amber-400" aria-hidden="true" />
            ) : (
              <MapPin className="h-4 w-4 text-amber-400" aria-hidden="true" />
            )}
            {pickerMode ? "Interactive Pin-Drop Location Picker" : "Google Maps Location Intelligence"}
          </p>
          <p className="text-xs text-slate-300">
            {pickerMode
              ? "Click on the map to set exact coordinates, or pick a campus zone above."
              : "Lost point, found point, and secure pickup desk mapped for verified recovery."}
          </p>
        </div>
        {!pickerMode && (
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
            <span className="inline-flex items-center gap-1 rounded-full border border-blue-400/30 bg-blue-500/20 px-2.5 py-1 text-blue-200">
              <span className="h-2 w-2 rounded-full bg-blue-400" /> Lost (L)
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/30 bg-emerald-500/20 px-2.5 py-1 text-emerald-200">
              <span className="h-2 w-2 rounded-full bg-emerald-400" /> Found (F)
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/30 bg-amber-500/20 px-2.5 py-1 text-amber-200">
              <ShieldCheck className="h-3 w-3" aria-hidden="true" /> Desk (D)
            </span>
          </div>
        )}
      </div>

      {!apiKey || loadError || !isLoaded ? (
        <CampusFallbackMap {...props} />
      ) : (
        <div className="relative">
          <GoogleMap
            mapContainerStyle={containerStyle}
            center={center}
            zoom={16}
            onClick={(e) => {
              if (pickerMode && onPickLocation && e.latLng) {
                onPickLocation(
                  Number(e.latLng.lat().toFixed(4)),
                  Number(e.latLng.lng().toFixed(4))
                );
              }
            }}
          >
            {pickerMode && pickedPoint && (
              <Marker position={pickedPoint} label="P" title="Selected Pin" />
            )}
            {lost && (
              <Marker
                position={{ lat: lost.lat, lng: lost.lng }}
                label="L"
                title={lost.label}
                icon={{ url: "https://maps.google.com/mapfiles/ms/icons/blue-dot.png" }}
              />
            )}
            {found && (
              <Marker
                position={{ lat: found.lat, lng: found.lng }}
                label="F"
                title={found.label}
                icon={{ url: "https://maps.google.com/mapfiles/ms/icons/green-dot.png" }}
              />
            )}
            {desk && (
              <Marker
                position={{ lat: desk.lat, lng: desk.lng }}
                label="D"
                title={desk.label}
                icon={{ url: "https://maps.google.com/mapfiles/ms/icons/yellow-dot.png" }}
              />
            )}
            {extraPoints?.map((pt, idx) => (
              <Marker
                key={`${pt.kind}-${idx}`}
                position={{ lat: pt.lat, lng: pt.lng }}
                label={pt.kind === "lost" ? "L" : pt.kind === "found" ? "F" : "D"}
                title={pt.label}
              />
            ))}

            {path.length >= 2 && (
              <Polyline
                path={path.map((p) => ({ lat: p.lat, lng: p.lng }))}
                options={{
                  strokeColor: "#F2A900",
                  strokeOpacity: 0.9,
                  strokeWeight: 4,
                }}
              />
            )}
          </GoogleMap>

          {lost && found && (
            <div className="glass-panel absolute bottom-3 left-3 max-w-xs rounded-2xl p-3.5 text-xs text-slate-100">
              <p className="font-bold text-amber-300">Likely movement path</p>
              <p className="mt-1 text-slate-200">
                {lost.zone || lost.label} → {found.zone || found.label}
                {typeof distanceMeters === "number" ? ` (${formatDistance(distanceMeters)})` : ""}
                {typeof timeGapMinutes === "number" ? ` • ${formatTimeGap(timeGapMinutes)}` : ""}
              </p>
              {plausibility && (
                <p className="mt-1 font-semibold text-emerald-300">
                  Location plausibility: {plausibility}
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
