# Data Schema

All models live in `backend/app/models/`. This is the authoritative
reference; the Pydantic response models in `backend/app/schemas/schemas.py`
are the public-facing projection of the same data.

## Entities

### `Jurisdiction` (`app/models/jurisdiction.py`)
A geographic/administrative unit: national, state, district, block, ward,
municipality, panchayat, or an electoral constituency
(`constituency_ls` / `constituency_rs` / `constituency_assembly`). Self-
referencing via `parent_id` to form the geographic tree the UI drills
through. A constituency is its own jurisdiction row, distinct from the
revenue district it geographically overlaps, since their boundaries are not
the same thing in reality.

| field | notes |
|---|---|
| `level` | one of `JurisdictionLevel` (app/models/enums.py) |
| `lgd_code` | Local Government Directory code (data.gov.in's standard geo identifier) -- populate this to join cleanly against other OGD datasets |
| `centroid_lat/lon` | optional; a real deployment should instead store boundary polygons in PostGIS rather than a point |

### `Person` (`app/models/person.py`)
A unique individual, after entity resolution. Deliberately holds **only
public-facing professional attributes** -- no home address, personal phone
number, or family details (see `docs/GUARDRAILS.md`). `name_variants` holds
alternate spellings/transliterations discovered by
`app/services/entity_resolution.py`.

### `Post` (`app/models/post.py`)
A structural office (e.g. "District Collector, Pune"). **Posts, not
people, form the reporting-chain skeleton** -- the chain of command exists
independently of who currently holds the seat, and this is what lets
"prior postings" and "current tenure" both make sense.

| field | notes |
|---|---|
| `tree_type` | `administrative` or `political` -- a post only ever reports to another post of the *same* tree_type |
| `cadre` | `IAS` / `IPS` / `IFS` / `state_civil_service` / `state_police_service` / `elected` / `not_applicable` |
| `reports_to_post_id` | self-reference; null for a tree root |
| `edge_label` | honest description of the edge above -- e.g. `administrative_superior`, `cabinet_head`, `represents_within`, `coordinates_with`. Not every political-tree edge is a real chain-of-command link (an MLA does not "report to" the CM the way a Collector reports to the Chief Secretary); this field lets the UI say so instead of implying a uniform hierarchy. |

### `Tenure` (`app/models/tenure.py`)
A `Person`'s occupancy of a `Post` over a date range; `is_current` flags the
present holder. Kept distinct from `Post` so posting history is preserved
rather than overwritten when someone new takes the post.

### `PoliticalAffiliation` (`app/models/tenure.py`)
Party for one `Tenure`. Only ever attached to political-tree tenures. For an
administrative-tree tenure (a civil servant), there is no
`PoliticalAffiliation` row at all -- the API surfaces this as
`political_affiliation_note`, explaining the service-neutrality rule, rather
than a silently empty field.

### `CareerEvent` (`app/models/tenure.py`)
A free-text prior-posting entry, independent of `Tenure`/`Post` so it can
describe postings that predate this tool's jurisdiction/post catalogue.

### `ElectedDeclaration` (`app/models/elected.py`)
ECI Form 26 affidavit data: declared education, assets, liabilities, and
criminal cases. **Every field here is self-declared by the candidate** --
the API always returns these with `confidence: self_declared` and the
frontend always labels them as such, never as verified fact.

### `ProvenanceRecord` (`app/models/provenance.py`)
Generic source citation, keyed by `(entity_type, entity_id[, field_name])`.
This is the backbone of "every displayed fact must be traceable to a cited
public source": `source_name`, `source_url`, `license`, `fetched_at`, and a
`confidence` flag (`official_primary` / `official_secondary` /
`self_declared` / `seed_demo` / `unverified`). The API joins against this
table for every entity it returns.

### `PincodeMapping` (`app/models/geo.py`)
Maps an Indian PIN code to a `Jurisdiction`, sourced from the India Post PIN
code directory (data.gov.in). A citizen searches their PIN code; the API
walks up the jurisdiction tree from there collecting every post at every
level, both trees -- "who governs me."

### `CorrectionRequest` (`app/models/correction.py`)
A user-submitted correction/removal request against any entity/field.
Required guardrail mechanism; contact info is optional and used only for
follow-up, never displayed.

### `IngestionRun` (`app/models/ingestion.py`)
Audit-log row per connector run: status, counts, and any error, for the
"scheduled refresh with change tracking" requirement.

## Entity relationship summary

```
Jurisdiction (self-referencing tree)
   ▲
   │ jurisdiction_id
Post (self-referencing tree per tree_type: administrative | political)
   ▲
   │ post_id
Tenure ── person_id ──▶ Person
   │
   ├─▶ PoliticalAffiliation (political tree only)
   └─▶ ProvenanceRecord (entity_type="tenure")

Person ──▶ CareerEvent
Person ──▶ ElectedDeclaration (elected officials only)
(any entity) ──▶ ProvenanceRecord (entity_type/entity_id[/field_name])

PincodeMapping ──▶ Jurisdiction
CorrectionRequest (freestanding, references entity_type/entity_id)
IngestionRun (freestanding, one row per connector run)
```
