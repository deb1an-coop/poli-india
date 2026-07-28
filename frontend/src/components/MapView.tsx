import { useEffect, useMemo, useState } from "react";
import DeckGL from "@deck.gl/react";
import { GeoJsonLayer } from "@deck.gl/layers";
import { Map } from "react-map-gl/maplibre";
import type { PickingInfo } from "@deck.gl/core";
import "maplibre-gl/dist/maplibre-gl.css";
import { api } from "../api/client";
import type { DistrictFeature, DistrictsGeoJSON, TreeType } from "../api/types";

// Free vector basemap, no API token required.
const MAP_STYLE = "https://tiles.openfreemap.org/styles/liberty";

const INITIAL_VIEW_STATE = {
  longitude: 80.5,
  latitude: 22.5,
  zoom: 3.6,
  pitch: 45,
  bearing: 0,
};

// Matches --admin / --political in src/index.css (light theme values --
// deck.gl layers render on a WebGL canvas and can't read CSS custom
// properties, so these are kept in sync by hand, same as GraphView's own
// hardcoded treeColor).
const ADMIN_COLOR: [number, number, number, number] = [37, 99, 235, 180];
const POLITICAL_COLOR: [number, number, number, number] = [194, 65, 12, 180];
const ELEVATION_PER_POST = 20000; // meters, tuned for visibility at country zoom

interface Props {
  treeType: TreeType;
  onSelectJurisdiction: (jurisdictionId: number) => void;
  onRootLabel: (label: string | null) => void;
}

export default function MapView({ treeType, onSelectJurisdiction, onRootLabel }: Props) {
  const [geojson, setGeojson] = useState<DistrictsGeoJSON | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .districtsGeoJson()
      .then((data) => {
        setGeojson(data);
        onRootLabel(`All India -- ${data.features.length} districts`);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load district map"))
      .finally(() => setLoading(false));
    // onRootLabel is a setState function from the parent, stable across renders.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const layers = useMemo(() => {
    if (!geojson) return [];
    const color = treeType === "administrative" ? ADMIN_COLOR : POLITICAL_COLOR;
    return [
      new GeoJsonLayer<DistrictFeature["properties"]>({
        id: "districts",
        data: geojson,
        filled: true,
        extruded: true,
        wireframe: true,
        stroked: true,
        getFillColor: color,
        getLineColor: [255, 255, 255, 60],
        getElevation: (f) =>
          (treeType === "administrative"
            ? f.properties.administrative_post_count
            : f.properties.political_post_count) * ELEVATION_PER_POST,
        pickable: true,
        autoHighlight: true,
        highlightColor: [255, 255, 255, 100],
        onClick: (info: PickingInfo<DistrictFeature>) => {
          const jurisdictionId = info.object?.properties.jurisdiction_id;
          if (jurisdictionId !== undefined) onSelectJurisdiction(jurisdictionId);
        },
      }),
    ];
  }, [geojson, treeType, onSelectJurisdiction]);

  const getTooltip = ({ object }: PickingInfo<DistrictFeature>) => {
    if (!object) return null;
    const count =
      treeType === "administrative" ? object.properties.administrative_post_count : object.properties.political_post_count;
    return {
      text: `${object.properties.name}, ${object.properties.state_name}\n${count} ${treeType} post${count === 1 ? "" : "s"} recorded`,
    };
  };

  return (
    <div className="map-view">
      {loading && <div className="graph-view__status">Loading nationwide district map...</div>}
      {error && <div className="graph-view__status graph-view__status--error">{error}</div>}
      <DeckGL initialViewState={INITIAL_VIEW_STATE} controller layers={layers} getTooltip={getTooltip}>
        <Map mapStyle={MAP_STYLE} reuseMaps />
      </DeckGL>
    </div>
  );
}
