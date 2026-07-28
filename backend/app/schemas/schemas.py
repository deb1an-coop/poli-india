"""Pydantic response models -- the documented public data schema. Every
model that represents a displayable fact carries (or nests) a
ProvenanceOut so the frontend can render "source + last updated" next to
it, per the spec's field-level provenance requirement.
"""

from __future__ import annotations

import datetime
from pydantic import BaseModel, ConfigDict


class ProvenanceOut(BaseModel):
    source_name: str
    source_url: str
    license: str
    fetched_at: datetime.datetime
    confidence: str
    field_name: str | None = None
    notes: str | None = None

    model_config = ConfigDict(from_attributes=True)


class JurisdictionOut(BaseModel):
    id: int
    name: str
    level: str
    parent_id: int | None

    model_config = ConfigDict(from_attributes=True)


class JurisdictionWithChildren(JurisdictionOut):
    children: list[JurisdictionOut] = []
    administrative_posts: list["PostSummary"] = []
    political_posts: list["PostSummary"] = []


class PostSummary(BaseModel):
    id: int
    title: str
    tree_type: str
    cadre: str | None
    jurisdiction_id: int
    current_person_id: int | None = None
    current_person_name: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PoliticalAffiliationOut(BaseModel):
    party_name: str
    party_abbreviation: str | None
    as_of_date: datetime.date | None

    model_config = ConfigDict(from_attributes=True)


class TenureOut(BaseModel):
    id: int
    person_id: int
    post_id: int
    post_title: str
    start_date: datetime.date | None
    end_date: datetime.date | None
    is_current: bool
    political_affiliation: PoliticalAffiliationOut | None = None
    provenance: list[ProvenanceOut] = []


class CareerEventOut(BaseModel):
    title: str
    organization: str | None
    start_date: datetime.date | None
    end_date: datetime.date | None

    model_config = ConfigDict(from_attributes=True)


class ElectedDeclarationOut(BaseModel):
    election_year: int
    election_type: str
    constituency_name: str | None
    education_declared: str | None
    total_assets_declared: str | None
    total_liabilities_declared: str | None
    criminal_cases_declared: list[dict]
    affidavit_source_url: str | None
    self_declared: bool = True

    model_config = ConfigDict(from_attributes=True)


class ChainOfCommandEntry(BaseModel):
    post_id: int
    title: str
    edge_label: str | None
    current_person_id: int | None = None
    current_person_name: str | None = None


class PersonProfileOut(BaseModel):
    id: int
    canonical_name: str
    name_variants: list[str]
    photo_url: str | None
    photo_license: str | None
    date_of_birth: datetime.date | None
    gender: str | None
    education_summary: str | None

    current_posts: list[TenureOut] = []
    career_history: list[CareerEventOut] = []
    elected_declarations: list[ElectedDeclarationOut] = []
    political_affiliation_note: str | None = None  # explains why null for civil servants
    chain_of_command: list[ChainOfCommandEntry] = []
    provenance: list[ProvenanceOut] = []


class SubtreeNode(BaseModel):
    post_id: int
    title: str
    tree_type: str
    cadre: str | None
    jurisdiction_id: int
    edge_label: str | None
    current_person_id: int | None = None
    current_person_name: str | None = None
    children: list["SubtreeNode"] = []
    has_more_children: bool = False


class SearchResultItem(BaseModel):
    result_type: str  # "person" | "post" | "jurisdiction"
    id: int
    label: str
    subtitle: str | None = None
    jurisdiction_id: int | None = None


class DistrictFeatureProperties(BaseModel):
    jurisdiction_id: int
    name: str
    state_name: str
    administrative_post_count: int
    political_post_count: int
    centroid_lat: float | None = None
    centroid_lon: float | None = None


class DistrictFeature(BaseModel):
    type: str = "Feature"
    properties: DistrictFeatureProperties
    geometry: dict


class DistrictsGeoJSON(BaseModel):
    type: str = "FeatureCollection"
    features: list[DistrictFeature]


class GeoLookupOut(BaseModel):
    pincode: str
    district_name: str
    state_name: str
    jurisdiction: JurisdictionOut
    officials: list[PostSummary]


class CorrectionRequestIn(BaseModel):
    entity_type: str
    entity_id: int
    field_name: str | None = None
    message: str
    requester_contact: str | None = None


class CorrectionRequestOut(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    field_name: str | None
    message: str
    status: str
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class IngestionRunOut(BaseModel):
    id: int
    connector_name: str
    started_at: datetime.datetime
    finished_at: datetime.datetime | None
    status: str
    records_fetched: int
    records_upserted: int
    records_changed: int
    error_message: str | None

    model_config = ConfigDict(from_attributes=True)


JurisdictionWithChildren.model_rebuild()
SubtreeNode.model_rebuild()
