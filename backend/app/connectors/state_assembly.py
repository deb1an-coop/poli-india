"""Connector for state legislative assembly (Vidhan Sabha) member
directories, e.g. https://mahavidhansabha.gov.in (Maharashtra) or
https://kla.kar.nic.in (Karnataka). Each state assembly runs its own site
with its own markup, so a live deployment needs one small per-state
directory parser feeding the same raw-record shape consumed by
ElectedOfficeConnector.upsert_record. Only the OFFLINE_MODE fixture path is
exercised in this sandbox.
"""

from __future__ import annotations

from app.connectors.elected_office import ElectedOfficeConnector


class StateAssemblyConnector(ElectedOfficeConnector):
    name = "state_assembly_directory"
    source_name = "State Legislative Assembly Member Directories"
    default_license = "Reproduced for public-interest civic reference; ownership rests with the respective state legislature"
    fixture_file = "state_assembly_members.json"
