import type {
  Jurisdiction,
  JurisdictionWithChildren,
  PostSummary,
  SubtreeNode,
  PersonProfile,
  SearchResultItem,
  GeoLookup,
  DistrictsGeoJSON,
  TreeType,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    throw new Error(`Request to ${path} failed: ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  about: () => getJson<Record<string, unknown>>("/api/about"),
  jurisdictionRoots: () => getJson<Jurisdiction[]>("/api/jurisdictions/roots"),
  jurisdiction: (id: number) => getJson<JurisdictionWithChildren>(`/api/jurisdictions/${id}`),
  postRoots: (treeType: TreeType) => getJson<PostSummary[]>(`/api/posts/roots?tree_type=${treeType}`),
  postSubtree: (postId: number, maxDepth = 3) =>
    getJson<SubtreeNode>(`/api/posts/${postId}/subtree?max_depth=${maxDepth}`),
  person: (id: number) => getJson<PersonProfile>(`/api/people/${id}`),
  search: (q: string) => getJson<SearchResultItem[]>(`/api/search?q=${encodeURIComponent(q)}`),
  pincode: (pincode: string) => getJson<GeoLookup>(`/api/geo/pincode/${pincode}`),
  districtsGeoJson: () => getJson<DistrictsGeoJSON>("/api/geo/districts/geojson"),
  submitCorrection: async (payload: {
    entity_type: string;
    entity_id: number;
    field_name?: string | null;
    message: string;
    requester_contact?: string | null;
  }) => {
    const res = await fetch(`${API_BASE}/api/corrections`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`Correction submission failed: ${res.status}`);
    return res.json();
  },
};

export { API_BASE };
