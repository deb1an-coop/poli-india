import { useState } from "react";
import { api } from "../api/client";

interface Props {
  entityType: string;
  entityId: number;
  onClose: () => void;
}

export default function CorrectionForm({ entityType, entityId, onClose }: Props) {
  const [message, setMessage] = useState("");
  const [contact, setContact] = useState("");
  const [status, setStatus] = useState<"idle" | "submitting" | "done" | "error">("idle");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setStatus("submitting");
    try {
      await api.submitCorrection({
        entity_type: entityType,
        entity_id: entityId,
        message,
        requester_contact: contact || null,
      });
      setStatus("done");
    } catch {
      setStatus("error");
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h3>Report incorrect or outdated information</h3>
        <p className="modal__hint">
          This tool aggregates public sources and may be outdated. Tell us what's wrong and we'll
          review it -- see the About panel for the correction/removal policy.
        </p>
        {status === "done" ? (
          <>
            <p>Thanks -- your correction request has been recorded.</p>
            <button onClick={onClose}>Close</button>
          </>
        ) : (
          <form onSubmit={handleSubmit}>
            <label>
              What's incorrect?
              <textarea
                required
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                rows={4}
                placeholder="e.g. this officer was transferred in June 2026; the current source cited is out of date"
              />
            </label>
            <label>
              Your contact (optional, for follow-up only, never shown publicly)
              <input value={contact} onChange={(e) => setContact(e.target.value)} type="email" />
            </label>
            {status === "error" && <p className="form-error">Submission failed, please try again.</p>}
            <div className="modal__actions">
              <button type="button" onClick={onClose}>
                Cancel
              </button>
              <button type="submit" disabled={status === "submitting"}>
                {status === "submitting" ? "Submitting..." : "Submit"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
