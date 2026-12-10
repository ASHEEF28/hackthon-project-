"use client";

import { useRef } from "react";
import { Autocomplete, useJsApiLoader } from "@react-google-maps/api";
import { MapPin } from "lucide-react";
import GoogleMapView from "@/components/GoogleMapView";
import { CAMPUS_ZONES, GOOGLE_MAPS_LIBRARIES } from "@/lib/utils";

interface LocationPickerBoxProps {
  zone: string;
  lat: string;
  lng: string;
  eventTime: string;
  onZoneChange: (zone: string) => void;
  onLatChange: (lat: string) => void;
  onLngChange: (lng: string) => void;
  onTimeChange: (time: string) => void;
  onPlacePicked: (zone: string, lat: number, lng: number) => void;
}

export default function LocationPickerBox({
  zone,
  lat,
  lng,
  eventTime,
  onZoneChange,
  onLatChange,
  onLngChange,
  onTimeChange,
  onPlacePicked,
}: LocationPickerBoxProps) {
  const apiKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || "";
  const { isLoaded } = useJsApiLoader({
    id: "khojai-google-maps",
    googleMapsApiKey: apiKey,
    libraries: GOOGLE_MAPS_LIBRARIES,
  });
  const autocompleteRef = useRef<google.maps.places.Autocomplete | null>(null);

  const parsedLat = Number.isFinite(parseFloat(lat)) ? parseFloat(lat) : 17.4408;
  const parsedLng = Number.isFinite(parseFloat(lng)) ? parseFloat(lng) : 78.3505;

  const zoneInput = (
    <input
      id="report-zone"
      type="text"
      required
      list="khojai-zone-suggestions"
      value={zone}
      onChange={(e) => onZoneChange(e.target.value)}
      placeholder="Type any location or search place"
      className="glass-input mt-1 w-full rounded-xl px-3 py-2.5 text-sm"
    />
  );

  return (
    <div className="glass-subcard space-y-4 rounded-2xl p-4">
      <p className="flex items-center gap-1.5 text-sm font-bold text-white">
        <MapPin className="h-4 w-4 text-amber-400" aria-hidden="true" />
        Location &amp; Event Timestamp
      </p>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="report-zone" className="block text-xs font-bold uppercase tracking-wide text-slate-200">
            Location / Area Name
          </label>
          {apiKey && isLoaded ? (
            <Autocomplete
              onLoad={(ac) => {
                autocompleteRef.current = ac;
              }}
              onPlaceChanged={() => {
                const place = autocompleteRef.current?.getPlace();
                const loc = place?.geometry?.location;
                if (loc) {
                  onPlacePicked(
                    place?.name || place?.formatted_address || zone,
                    loc.lat(),
                    loc.lng()
                  );
                }
              }}
            >
              {zoneInput}
            </Autocomplete>
          ) : (
            zoneInput
          )}
          <datalist id="khojai-zone-suggestions">
            {CAMPUS_ZONES.map((z) => (
              <option key={z.name} value={z.name} />
            ))}
          </datalist>
        </div>

        <div>
          <label htmlFor="report-time" className="block text-xs font-bold uppercase tracking-wide text-slate-200">
            Date &amp; Time
          </label>
          <input
            id="report-time"
            type="datetime-local"
            required
            value={eventTime}
            onChange={(e) => onTimeChange(e.target.value)}
            className="glass-input mt-1 w-full rounded-xl px-3 py-2.5 text-sm"
          />
        </div>

        <div>
          <label htmlFor="report-lat" className="block text-xs font-bold uppercase tracking-wide text-slate-200">
            Latitude
          </label>
          <input
            id="report-lat"
            type="number"
            step="0.0001"
            value={lat}
            onChange={(e) => onLatChange(e.target.value)}
            className="glass-input mt-1 w-full rounded-xl px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label htmlFor="report-lng" className="block text-xs font-bold uppercase tracking-wide text-slate-200">
            Longitude
          </label>
          <input
            id="report-lng"
            type="number"
            step="0.0001"
            value={lng}
            onChange={(e) => onLngChange(e.target.value)}
            className="glass-input mt-1 w-full rounded-xl px-3 py-2 text-sm"
          />
        </div>
      </div>

      <GoogleMapView
        pickerMode
        pickedPoint={{ lat: parsedLat, lng: parsedLng }}
        onPickLocation={(newLat, newLng) => {
          onLatChange(newLat.toFixed(4));
          onLngChange(newLng.toFixed(4));
        }}
      />
    </div>
  );
}
