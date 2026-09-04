"use client";

import maplibregl, { type Map as MapLibreMap, type StyleSpecification } from "maplibre-gl";
import * as React from "react";

import { cn } from "@/lib/cn";
import type { Band, Coordinates, WaterFeature } from "@/lib/types";

import "maplibre-gl/dist/maplibre-gl.css";

const MAPBOX_TOKEN = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;

const BAND_COLOUR: Record<Band, string> = {
  low: "#2F7D5D",
  moderate: "#6C8F3E",
  elevated: "#B98218",
  high: "#C4551F",
  severe: "#8E2B21",
};

type Basemap = "map" | "satellite";

function styleFor(basemap: Basemap): StyleSpecification {
  if (basemap === "satellite" && MAPBOX_TOKEN) {
    return {
      version: 8,
      sources: {
        satellite: {
          type: "raster",
          tiles: [
            `https://api.mapbox.com/v4/mapbox.satellite/{z}/{x}/{y}@2x.jpg90?access_token=${MAPBOX_TOKEN}`,
          ],
          tileSize: 256,
          attribution: "© Mapbox © Maxar",
        },
      },
      layers: [{ id: "satellite", type: "raster", source: "satellite" }],
    };
  }
  return {
    version: 8,
    sources: {
      osm: {
        type: "raster",
        tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
        tileSize: 256,
        maxzoom: 19,
        attribution: "© OpenStreetMap contributors",
      },
    },
    layers: [{ id: "osm", type: "raster", source: "osm" }],
  };
}

interface MapCanvasProps {
  center: Coordinates;
  zoom?: number;
  band?: Band;
  waterFeatures?: WaterFeature[];
  onPick?: (coords: Coordinates) => void;
  className?: string;
}

/**
 * A thin wrapper over MapLibre rather than a wrapper library: the map is one
 * imperative object with a long life, and pretending otherwise costs more than
 * it saves. Satellite imagery needs a Mapbox token; without one the control is
 * hidden instead of shown broken.
 */
export function MapCanvas({
  center,
  zoom = 14,
  band = "moderate",
  waterFeatures = [],
  onPick,
  className,
}: MapCanvasProps) {
  const container = React.useRef<HTMLDivElement | null>(null);
  const map = React.useRef<MapLibreMap | null>(null);
  const marker = React.useRef<maplibregl.Marker | null>(null);
  const [basemap, setBasemap] = React.useState<Basemap>("map");
  const pickRef = React.useRef(onPick);
  pickRef.current = onPick;

  React.useEffect(() => {
    if (!container.current || map.current) return;

    const instance = new maplibregl.Map({
      container: container.current,
      style: styleFor("map"),
      center: [center.lng, center.lat],
      zoom,
      attributionControl: { compact: true },
    });
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    instance.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");
    instance.on("click", (event) => {
      pickRef.current?.({ lat: event.lngLat.lat, lng: event.lngLat.lng });
    });
    if (onPick) instance.getCanvas().style.cursor = "crosshair";

    map.current = instance;
    return () => {
      instance.remove();
      map.current = null;
      marker.current = null;
    };
    // The map is created once; every later change is applied imperatively below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  React.useEffect(() => {
    map.current?.setStyle(styleFor(basemap));
  }, [basemap]);

  React.useEffect(() => {
    const instance = map.current;
    if (!instance) return;

    instance.easeTo({ center: [center.lng, center.lat], zoom, duration: 700 });

    const element = document.createElement("div");
    element.setAttribute("aria-label", "Selected property");
    element.style.cssText = [
      "width:18px",
      "height:18px",
      "border-radius:9999px",
      `background:${BAND_COLOUR[band]}`,
      "border:3px solid white",
      "box-shadow:0 0 0 6px rgba(30,110,140,0.18)",
    ].join(";");

    marker.current?.remove();
    marker.current = new maplibregl.Marker({ element })
      .setLngLat([center.lng, center.lat])
      .addTo(instance);
  }, [center.lat, center.lng, zoom, band]);

  React.useEffect(() => {
    const instance = map.current;
    if (!instance) return;

    const points = waterFeatures.filter((f) => f.lat !== null && f.lng !== null).slice(0, 30);
    const data = {
      type: "FeatureCollection" as const,
      features: points.map((feature) => ({
        type: "Feature" as const,
        geometry: { type: "Point" as const, coordinates: [feature.lng!, feature.lat!] },
        properties: {
          label: feature.name ? `${feature.name} — ${feature.kind}` : feature.kind,
          distance: `${Math.round(feature.distance_m)} m away`,
        },
      })),
    };

    const apply = () => {
      const source = instance.getSource("water") as maplibregl.GeoJSONSource | undefined;
      if (source) {
        source.setData(data);
        return;
      }
      instance.addSource("water", { type: "geojson", data });
      instance.addLayer({
        id: "water-halo",
        type: "circle",
        source: "water",
        paint: {
          "circle-radius": 11,
          "circle-color": "#1E6E8C",
          "circle-opacity": 0.16,
        },
      });
      instance.addLayer({
        id: "water-point",
        type: "circle",
        source: "water",
        paint: {
          "circle-radius": 4.5,
          "circle-color": "#1E6E8C",
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#ffffff",
        },
      });
      instance.on("click", "water-point", (event) => {
        const feature = event.features?.[0];
        if (!feature) return;
        new maplibregl.Popup({ closeButton: false, offset: 12 })
          .setLngLat(event.lngLat)
          .setHTML(
            `<div style="font:500 12px/1.4 system-ui">${feature.properties?.label ?? ""}<br><span style="opacity:.65">${
              feature.properties?.distance ?? ""
            }</span></div>`,
          )
          .addTo(instance);
      });
    };

    if (instance.isStyleLoaded()) apply();
    else instance.once("styledata", apply);
  }, [waterFeatures, basemap]);

  return (
    <div className={cn("relative overflow-hidden rounded-lg border border-rule", className)}>
      <div ref={container} className="h-full w-full" />
      {MAPBOX_TOKEN ? (
        <div className="absolute left-3 top-3 flex overflow-hidden rounded-md border border-rule bg-surface text-xs">
          {(["map", "satellite"] as const).map((option) => (
            <button
              key={option}
              onClick={() => setBasemap(option)}
              className={cn(
                "px-3 py-1.5 capitalize transition-colors",
                basemap === option ? "bg-ink text-paper" : "text-muted hover:text-ink",
              )}
            >
              {option}
            </button>
          ))}
        </div>
      ) : null}
      {onPick ? (
        <p className="pointer-events-none absolute bottom-3 left-1/2 -translate-x-1/2 rounded-full border border-rule bg-surface/90 px-3 py-1 font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
          Click the map to drop a pin
        </p>
      ) : null}
    </div>
  );
}
