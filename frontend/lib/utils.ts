import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCountdown(seconds: number): string {
  if (seconds <= 0) return "Expired";
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  return `${hours}h ${String(mins).padStart(2, "0")}m`;
}

export function formatDistance(meters: number): string {
  if (meters >= 1000) {
    return `${(meters / 1000).toFixed(2)} km`;
  }
  return `${Math.round(meters)}m`;
}

export function formatTimeGap(minutes: number): string {
  if (minutes < 0) {
    return `${Math.abs(minutes)} min earlier`;
  }
  if (minutes < 60) {
    return `${minutes} minutes`;
  }
  const hrs = Math.floor(minutes / 60);
  const rem = minutes % 60;
  return rem > 0 ? `${hrs}h ${rem}m` : `${hrs}h`;
}

export const GOOGLE_MAPS_LIBRARIES: ("places")[] = ["places"];

export const CAMPUS_ZONES = [
  { name: "Cafeteria", lat: 17.4400, lng: 78.3500 },
  { name: "Library 2F", lat: 17.4420, lng: 78.3520 },
  { name: "Auditorium Gate B", lat: 17.4412, lng: 78.3488 },
  { name: "Innovation Lab", lat: 17.4392, lng: 78.3514 },
  { name: "Student Center", lat: 17.4406, lng: 78.3506 },
  { name: "Main Gate", lat: 17.4385, lng: 78.3490 },
  { name: "Sports Complex", lat: 17.4430, lng: 78.3495 },
];
