import { useState } from "react";

export default function DisclaimerBanner() {
  const [expanded, setExpanded] = useState(false);
  return (
    <div className="disclaimer-banner">
      <span>
        <strong>Informational only, not authoritative.</strong> Data is aggregated from public
        government sources and may be outdated or incomplete. Every fact shown links to its
        original source and fetch date.
      </span>
      <button className="link-button" onClick={() => setExpanded((v) => !v)}>
        {expanded ? "Hide details" : "More about this tool"}
      </button>
      {expanded && (
        <div className="disclaimer-banner__details">
          <ul>
            <li>Only public, official data is used -- no home addresses, phone numbers, or family details.</li>
            <li>
              Elected officials' education, assets, and criminal-case data come from ECI election
              affidavits and are self-declared by the candidate, not independently verified.
            </li>
            <li>
              Career civil servants (IAS/IPS/IFS etc.) are politically neutral by service rule; they
              have no political affiliation field.
            </li>
            <li>Found an error? Use the "Report incorrect / outdated information" button on any profile.</li>
            <li>
              This build runs against a bundled sample dataset ([SAMPLE]-prefixed names) rather than a
              live government feed -- see the README for how to connect real data sources.
            </li>
          </ul>
        </div>
      )}
    </div>
  );
}
