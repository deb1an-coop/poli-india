# Guardrails, Privacy, and Legal Compliance

## Non-negotiable guardrails (from the project spec) and how they're enforced

### Only public, official data; no private personal information
- The `Person` model (`app/models/person.py`) has no field for home
  address, personal phone number, or family details -- these were never
  added to the schema, so there is no way to store them by accident.
- Every field that *is* modeled is something that appears in a public
  government directory, ministry site, Civil List, or ECI affidavit by
  design (name, official post, cadre, tenure dates, declared education,
  declared assets, declared criminal cases).

### Every displayed fact is traceable to a cited public source
- `ProvenanceRecord` (`app/models/provenance.py`) is attached to every
  entity a connector writes, with `source_name`, `source_url`, `license`,
  `fetched_at`, and a `confidence` flag.
- The API (`app/services/profile.py`, `app/schemas/schemas.py`) joins
  provenance into every response; the frontend (`ProvenanceBadge.tsx`)
  renders it as a clickable source link next to the fact, not just in a
  page footer.
- Records with `confidence: seed_demo` (this build's placeholder dataset,
  see the top-level README) are visually flagged as such in the UI --
  amber badge, explicit "SAMPLE / DEMO DATA -- not a live fetch" label --
  so they are never mistaken for verified fact.

### ECI-declared data is self-declared, not verified
- `ElectedDeclaration` records are always written with
  `confidence: self_declared` (hardcoded in `eci_affidavits.py`'s
  `upsert_record`, not left to per-record configuration).
- The frontend profile panel prints "Everything below is self-declared by
  the candidate on their election affidavit, not independently verified by
  this tool or by ECI" directly above the data, and labels each figure
  "(self-declared)" inline.

### Career civil servants have no political affiliation
- `PoliticalAffiliation` rows only ever attach to political-tree `Tenure`s;
  no connector ever writes one for an administrative-tree tenure.
- Rather than a silently blank field, `app/services/profile.py` computes an
  explicit `political_affiliation_note` for civil servants:
  *"Not applicable: career civil servants are politically neutral by
  service rule (All India Services Conduct Rules) and do not hold or
  declare party affiliation."* This is shown in place of the field so it
  reads as a documented rule, not missing data.

### Correction / removal request mechanism
- `POST /api/corrections` (`app/api/corrections.py`) accepts
  `entity_type`, `entity_id`, optional `field_name`, a free-text `message`,
  and an optional contact (used only for follow-up, never displayed).
- Every profile in the UI has a "Report incorrect / outdated information"
  button (`CorrectionForm.tsx`) wired to this endpoint.
- Requests land in `CorrectionRequest` with `status: open`; a real
  deployment should add an admin review queue/workflow on top (out of
  scope for this build, but the schema and endpoint are ready for one).

### Informational-only disclaimer
- `GET /api/about` returns the disclaimer, guardrail list, and (in this
  build) the sandbox note about placeholder data.
- The frontend shows a persistent banner (`DisclaimerBanner.tsx`) with an
  expandable "More about this tool" section listing the same guardrails,
  visible on every page, not buried in a settings page.

## DPDP Act 2023 notes

The Digital Personal Data Protection Act, 2023 principally governs
*personal data* -- data by which an individual is identifiable, when
processed for purposes connected to that individual, generally requiring
consent or a specified legal basis. Relevant considerations for this tool:

- **Public official capacity, not private life.** Everything modeled here
  (name, official post, official tenure, cadre, education as declared in a
  public directory/affidavit) is information the individual has already
  made public in their capacity as a government officeholder -- via
  official government publication (Civil List, ministry directory,
  Parliament/Assembly member directory) or via a legally mandated public
  disclosure (the ECI election affidavit, which Indian election law
  requires every candidate to file and which ECI itself publishes).
  Republishing already-public official-capacity data for civic-transparency
  purposes is a materially different act than collecting or processing
  private personal data.
- **No sensitive/private personal data is collected.** No home address,
  phone number, financial account details, biometric data, or family
  information is modeled or ingested, precisely to stay clear of DPDP's
  core concerns.
- **Correction/erasure mechanism.** DPDP contemplates a right to correction
  and erasure of personal data; the `POST /api/corrections` mechanism above
  serves this even though most of what this tool shows is not "personal
  data" in the Act's narrower sense (it's public-record official-capacity
  data), because getting facts right matters regardless of the precise
  legal category.
- **This is not legal advice.** A real deployment handling data at scale
  should have counsel review its data-processing register against DPDP's
  specific obligations (notice requirements, data fiduciary obligations,
  grievance-redressal timelines, cross-border transfer rules if hosting
  outside India) before launch.

## Source terms of use

Every connector's docstring (`app/connectors/*.py`) records its real
source, the license/terms under which its data is reproduced, and what a
live implementation would need to respect (data.gov.in's GODL and stated
API rate-limit guidance; sansad.in/state-assembly content ownership;
robots.txt). No connector in this codebase scrapes a site whose terms
prohibit it -- where a source has no bulk API (Civil List, sansad.in
member pages, ECI affidavit PDFs), the connector is a documented stub
pending a real implementation against sampled live pages, not a scraper
built blind. See `docs/CONNECTORS.md` for the source-by-source detail.
