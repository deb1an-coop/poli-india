import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { PersonProfile } from "../api/types";
import ProvenanceBadge from "./ProvenanceBadge";
import CorrectionForm from "./CorrectionForm";

interface Props {
  personId: number;
  onClose: () => void;
  onNavigatePost: (postId: number) => void;
}

export default function ProfilePanel({ personId, onClose, onNavigatePost }: Props) {
  const [profile, setProfile] = useState<PersonProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [correctionField, setCorrectionField] = useState<string | null>(null);

  useEffect(() => {
    setProfile(null);
    setError(null);
    api
      .person(personId)
      .then(setProfile)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load profile"));
  }, [personId]);

  return (
    <aside className="profile-panel">
      <button className="profile-panel__close" onClick={onClose} aria-label="Close profile">
        ×
      </button>
      {error && <p className="form-error">{error}</p>}
      {!profile && !error && <p>Loading profile...</p>}
      {profile && (
        <>
          <h2>{profile.canonical_name}</h2>
          {profile.name_variants.length > 0 && (
            <p className="profile-panel__variants">Also seen as: {profile.name_variants.join(", ")}</p>
          )}

          <section>
            <h3>Current post(s)</h3>
            {profile.current_posts.map((t) => (
              <div key={t.id} className="profile-panel__post">
                <button className="link-button" onClick={() => onNavigatePost(t.post_id)}>
                  {t.post_title}
                </button>
                {t.start_date && <span className="profile-panel__dates"> since {t.start_date}</span>}
                {t.political_affiliation ? (
                  <div>
                    Party: {t.political_affiliation.party_name}
                    {t.political_affiliation.party_abbreviation
                      ? ` (${t.political_affiliation.party_abbreviation})`
                      : ""}
                  </div>
                ) : null}
                <ProvenanceBadge provenance={t.provenance} />
              </div>
            ))}
          </section>

          <section>
            <h3>Political affiliation</h3>
            {profile.political_affiliation_note ? (
              <p className="profile-panel__note">{profile.political_affiliation_note}</p>
            ) : (
              <p>
                {profile.current_posts.find((t) => t.political_affiliation)
                  ? "See party shown under current post above."
                  : "Not recorded."}
              </p>
            )}
          </section>

          {profile.education_summary && (
            <section>
              <h3>Education</h3>
              <p>{profile.education_summary}</p>
            </section>
          )}

          {profile.career_history.length > 0 && (
            <section>
              <h3>Prior postings</h3>
              <ul>
                {profile.career_history.map((c, i) => (
                  <li key={i}>
                    {c.title} {c.organization ? `-- ${c.organization}` : ""} (
                    {c.start_date ?? "?"} to {c.end_date ?? "present"})
                  </li>
                ))}
              </ul>
            </section>
          )}

          {profile.elected_declarations.length > 0 && (
            <section>
              <h3>ECI affidavit declarations</h3>
              <p className="profile-panel__note">
                Everything below is self-declared by the candidate on their election affidavit, not
                independently verified by this tool or by ECI.
              </p>
              {profile.elected_declarations.map((d, i) => (
                <div key={i} className="profile-panel__declaration">
                  <strong>
                    {d.election_type} ({d.election_year})
                  </strong>
                  {d.constituency_name && <div>Constituency: {d.constituency_name}</div>}
                  {d.education_declared && <div>Education (self-declared): {d.education_declared}</div>}
                  {d.total_assets_declared && <div>Assets (self-declared): {d.total_assets_declared}</div>}
                  {d.total_liabilities_declared && (
                    <div>Liabilities (self-declared): {d.total_liabilities_declared}</div>
                  )}
                  <div>
                    Criminal cases (self-declared):{" "}
                    {d.criminal_cases_declared.length === 0 ? "None declared" : d.criminal_cases_declared.length}
                  </div>
                  {d.affidavit_source_url && (
                    <a href={d.affidavit_source_url} target="_blank" rel="noreferrer">
                      View affidavit source
                    </a>
                  )}
                </div>
              ))}
            </section>
          )}

          {profile.chain_of_command.length > 1 && (
            <section>
              <h3>Chain of command</h3>
              <ol className="profile-panel__chain">
                {profile.chain_of_command.map((c) => (
                  <li key={c.post_id}>
                    <button className="link-button" onClick={() => onNavigatePost(c.post_id)}>
                      {c.title}
                    </button>
                    {c.current_person_name && ` -- ${c.current_person_name}`}
                    {c.edge_label && <span className="profile-panel__edge-label"> ({c.edge_label})</span>}
                  </li>
                ))}
              </ol>
            </section>
          )}

          <section>
            <h3>Record provenance</h3>
            <ProvenanceBadge provenance={profile.provenance} />
          </section>

          <button className="correction-trigger" onClick={() => setCorrectionField("general")}>
            Report incorrect / outdated information about this profile
          </button>
        </>
      )}

      {correctionField && profile && (
        <CorrectionForm
          entityType="person"
          entityId={profile.id}
          onClose={() => setCorrectionField(null)}
        />
      )}
    </aside>
  );
}
