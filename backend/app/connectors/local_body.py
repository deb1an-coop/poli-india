"""Connector for local body (municipal corporation, municipal council,
panchayat) elected-office directories, e.g. https://pmc.gov.in (Pune
Municipal Corporation) or a district's Zilla Parishad site. Coverage and
data quality vary widely across India's tens of thousands of local bodies;
this connector's `fixture_file` demonstrates the shape for one municipal
corporation and one gram panchayat. A real deployment onboards local bodies
incrementally, one site parser at a time, prioritized by population served.
"""

from __future__ import annotations

from app.connectors.elected_office import ElectedOfficeConnector


class LocalBodyConnector(ElectedOfficeConnector):
    name = "local_body_directory"
    source_name = "Local Body (Municipal Corporation / Panchayat) Directories"
    default_license = "Reproduced for public-interest civic reference; ownership rests with the respective local body"
    fixture_file = "local_body_members.json"
