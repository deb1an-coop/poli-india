export interface Jurisdiction {
  id: number;
  name: string;
  level: string;
  parent_id: number | null;
}

export interface PostSummary {
  id: number;
  title: string;
  tree_type: "administrative" | "political";
  cadre: string | null;
  jurisdiction_id: number;
  current_person_id: number | null;
  current_person_name: string | null;
}

export interface JurisdictionWithChildren extends Jurisdiction {
  children: Jurisdiction[];
  administrative_posts: PostSummary[];
  political_posts: PostSummary[];
}

export interface SubtreeNode {
  post_id: number;
  title: string;
  tree_type: "administrative" | "political";
  cadre: string | null;
  jurisdiction_id: number;
  edge_label: string | null;
  current_person_id: number | null;
  current_person_name: string | null;
  children: SubtreeNode[];
  has_more_children: boolean;
}

export interface Provenance {
  source_name: string;
  source_url: string;
  license: string;
  fetched_at: string;
  confidence: string;
  field_name: string | null;
  notes: string | null;
}

export interface PoliticalAffiliation {
  party_name: string;
  party_abbreviation: string | null;
  as_of_date: string | null;
}

export interface Tenure {
  id: number;
  person_id: number;
  post_id: number;
  post_title: string;
  start_date: string | null;
  end_date: string | null;
  is_current: boolean;
  political_affiliation: PoliticalAffiliation | null;
  provenance: Provenance[];
}

export interface CareerEvent {
  title: string;
  organization: string | null;
  start_date: string | null;
  end_date: string | null;
}

export interface ElectedDeclaration {
  election_year: number;
  election_type: string;
  constituency_name: string | null;
  education_declared: string | null;
  total_assets_declared: string | null;
  total_liabilities_declared: string | null;
  criminal_cases_declared: Record<string, string>[];
  affidavit_source_url: string | null;
  self_declared: boolean;
}

export interface ChainOfCommandEntry {
  post_id: number;
  title: string;
  edge_label: string | null;
  current_person_id: number | null;
  current_person_name: string | null;
}

export interface PersonProfile {
  id: number;
  canonical_name: string;
  name_variants: string[];
  photo_url: string | null;
  photo_license: string | null;
  date_of_birth: string | null;
  gender: string | null;
  education_summary: string | null;
  current_posts: Tenure[];
  career_history: CareerEvent[];
  elected_declarations: ElectedDeclaration[];
  political_affiliation_note: string | null;
  chain_of_command: ChainOfCommandEntry[];
  provenance: Provenance[];
}

export interface SearchResultItem {
  result_type: "person" | "post" | "jurisdiction";
  id: number;
  label: string;
  subtitle: string | null;
  jurisdiction_id: number | null;
}

export interface GeoLookup {
  pincode: string;
  district_name: string;
  state_name: string;
  jurisdiction: Jurisdiction;
  officials: PostSummary[];
}

export type TreeType = "administrative" | "political";

export interface DistrictFeatureProperties {
  jurisdiction_id: number;
  name: string;
  state_name: string;
  administrative_post_count: number;
  political_post_count: number;
  centroid_lat: number | null;
  centroid_lon: number | null;
}

export type DistrictFeature = GeoJSON.Feature<GeoJSON.Geometry, DistrictFeatureProperties>;

export type DistrictsGeoJSON = GeoJSON.FeatureCollection<GeoJSON.Geometry, DistrictFeatureProperties>;
