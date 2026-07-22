import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { JurisdictionWithChildren } from "../api/types";

interface Props {
  jurisdictionId: number;
  onClose: () => void;
  onSelectPost: (postId: number) => void;
}

export default function JurisdictionPicker({ jurisdictionId, onClose, onSelectPost }: Props) {
  const [jurisdiction, setJurisdiction] = useState<JurisdictionWithChildren | null>(null);

  useEffect(() => {
    api.jurisdiction(jurisdictionId).then(setJurisdiction);
  }, [jurisdictionId]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        {!jurisdiction ? (
          <p>Loading...</p>
        ) : (
          <>
            <h3>
              {jurisdiction.name} <span className="modal__level">({jurisdiction.level.replace("_", " ")})</span>
            </h3>
            <h4>Administrative posts</h4>
            {jurisdiction.administrative_posts.length === 0 && <p>None recorded at this level.</p>}
            <ul>
              {jurisdiction.administrative_posts.map((p) => (
                <li key={p.id}>
                  <button
                    className="link-button"
                    onClick={() => {
                      onSelectPost(p.id);
                      onClose();
                    }}
                  >
                    {p.title} {p.current_person_name ? `-- ${p.current_person_name}` : ""}
                  </button>
                </li>
              ))}
            </ul>
            <h4>Political (elected) posts</h4>
            {jurisdiction.political_posts.length === 0 && <p>None recorded at this level.</p>}
            <ul>
              {jurisdiction.political_posts.map((p) => (
                <li key={p.id}>
                  <button
                    className="link-button"
                    onClick={() => {
                      onSelectPost(p.id);
                      onClose();
                    }}
                  >
                    {p.title} {p.current_person_name ? `-- ${p.current_person_name}` : ""}
                  </button>
                </li>
              ))}
            </ul>
            {jurisdiction.children.length > 0 && (
              <>
                <h4>Sub-areas</h4>
                <p className="modal__hint">
                  {jurisdiction.children.map((c) => c.name).join(", ")}
                </p>
              </>
            )}
            <div className="modal__actions">
              <button onClick={onClose}>Close</button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
