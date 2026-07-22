"""Connector for Parliament member directories: Lok Sabha
(https://sansad.in/ls, member directory) and Rajya Sabha
(https://sansad.in/rs). Both publish member lists as browsable HTML pages
rather than a JSON API, so a live deployment parses the directory HTML
per-member (BeautifulSoup) respecting robots.txt and the site's rate limits.
That HTML parsing step is necessarily page-structure-specific and is stubbed
here (`parse_member_directory_html`) since this sandbox cannot reach
sansad.in to develop against the live markup. The OFFLINE_MODE fixture path
(inherited from ElectedOfficeConnector) is fully implemented and exercised
by the demo pipeline.
"""

from __future__ import annotations

from app.connectors.elected_office import ElectedOfficeConnector


class SansadMemberDirectoryConnector(ElectedOfficeConnector):
    name = "sansad_member_directory"
    source_name = "Sansad (Parliament of India) Member Directory"
    default_license = "Reproduced for public-interest civic reference; sansad.in content ownership rests with Parliament of India / PRIDE"
    fixture_file = "sansad_members.json"


def parse_member_directory_html(html: str) -> list[dict]:
    raise NotImplementedError(
        "sansad.in member directory HTML structure needs to be inspected live to write a "
        "correct parser; not available from this sandbox. Use OFFLINE_MODE fixtures for now."
    )
