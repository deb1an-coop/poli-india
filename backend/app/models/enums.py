import enum


class JurisdictionLevel(str, enum.Enum):
    NATIONAL = "national"
    STATE = "state"
    DISTRICT = "district"
    BLOCK = "block"
    WARD = "ward"
    CONSTITUENCY_LS = "constituency_ls"  # Lok Sabha parliamentary constituency
    CONSTITUENCY_RS = "constituency_rs"  # Rajya Sabha (state-level indirect)
    CONSTITUENCY_ASSEMBLY = "constituency_assembly"  # Vidhan Sabha
    MUNICIPALITY = "municipality"
    PANCHAYAT = "panchayat"


class TreeType(str, enum.Enum):
    ADMINISTRATIVE = "administrative"
    POLITICAL = "political"


class Cadre(str, enum.Enum):
    IAS = "IAS"
    IPS = "IPS"
    IFS = "IFS"  # Indian Forest Service (also used loosely for Indian Foreign Service; disambiguated in free-text field)
    STATE_CIVIL_SERVICE = "state_civil_service"
    STATE_POLICE_SERVICE = "state_police_service"
    ELECTED = "elected"
    OTHER_CENTRAL_SERVICE = "other_central_service"
    NOT_APPLICABLE = "not_applicable"


class ConfidenceFlag(str, enum.Enum):
    OFFICIAL_PRIMARY = "official_primary"  # direct from the authoritative government source
    OFFICIAL_SECONDARY = "official_secondary"  # from an official but non-primary govt source (e.g. cached OGD dataset)
    SELF_DECLARED = "self_declared"  # ECI affidavit style self-declaration by the individual
    SEED_DEMO = "seed_demo"  # bundled illustrative/demo record, not from a live pipeline run
    UNVERIFIED = "unverified"


class CorrectionStatus(str, enum.Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    REJECTED = "rejected"


class IngestionStatus(str, enum.Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
