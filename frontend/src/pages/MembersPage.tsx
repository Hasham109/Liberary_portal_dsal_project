import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Search } from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/Toast";
import type { Member } from "../types/library";

export function MembersPage() {
  const { showToast } = useToast();
  const [members, setMembers] = useState<Member[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [memberId, setMemberId] = useState("");
  const [name, setName] = useState("");
  const [memberType, setMemberType] = useState("student");
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  const loadMembers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listMembers(search.trim() || undefined);
      setMembers(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load members.");
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    void loadMembers();
  }, [loadMembers]);

  async function handleAddMember(e: React.FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    if (!memberId.trim()) errs.memberId = "Member ID is required.";
    if (!name.trim()) errs.name = "Full name is required.";
    setFormErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setSubmitting(true);
    try {
      await api.createMember({
        member_id: memberId.trim(),
        name: name.trim(),
        member_type: memberType.trim() || "student",
      });
      showToast("success", "Member registered in Member Hash Table.");
      setModalOpen(false);
      setMemberId("");
      setName("");
      await loadMembers();
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Members Directory</h1>
          <p className="page-subtitle">
            Backed by the custom Member Hash Table (capacity: 50 members, max 5 borrowed books)
          </p>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => {
            setFormErrors({});
            setModalOpen(true);
          }}
        >
          <Plus size={16} /> Add Member
        </button>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void loadMembers();
          }}
          style={{ display: "flex", gap: 10 }}
        >
          <input
            className="input"
            placeholder="Search by exact Member ID (Hash lookup) or name..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button type="submit" className="btn btn-primary">
            <Search size={15} /> Search
          </button>
        </form>
      </div>

      <div className="card">
        {loading ? (
          <p style={{ margin: 0, color: "var(--muted)" }}>Loading members...</p>
        ) : error ? (
          <p style={{ margin: 0, color: "var(--danger-text)" }}>{error}</p>
        ) : members.length === 0 ? (
          <p style={{ margin: 0, color: "var(--muted)" }}>
            No members found. Register a member or seed sample data on the Dashboard.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Member ID</th>
                  <th>Name</th>
                  <th>Type</th>
                  <th>Borrowed</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {members.map((m) => (
                  <tr key={m.member_id}>
                    <td style={{ fontFamily: "monospace", fontWeight: 600 }}>
                      <Link
                        to={`/members/${encodeURIComponent(m.member_id)}`}
                        style={{ color: "var(--accent)" }}
                      >
                        {m.member_id}
                      </Link>
                    </td>
                    <td>{m.name}</td>
                    <td style={{ textTransform: "capitalize" }}>{m.member_type}</td>
                    <td>{m.borrowed_count} / 5</td>
                    <td>
                      {m.borrowed_count >= 5 ? (
                        <span className="badge badge-warn">Limit reached</span>
                      ) : (
                        <span className="badge badge-success">Active</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modalOpen && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal">
            <h2 style={{ margin: "0 0 14px", fontSize: 18 }}>Register Member</h2>
            <form onSubmit={(e) => void handleAddMember(e)} style={{ display: "grid", gap: 12 }}>
              <div>
                <label className="field-label">Member ID</label>
                <input
                  className="input"
                  value={memberId}
                  onChange={(e) => setMemberId(e.target.value)}
                  placeholder="2025-EE-064"
                />
                {formErrors.memberId && <div className="field-error">{formErrors.memberId}</div>}
              </div>
              <div>
                <label className="field-label">Full Name</label>
                <input
                  className="input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
                {formErrors.name && <div className="field-error">{formErrors.name}</div>}
              </div>
              <div>
                <label className="field-label">Member Type</label>
                <select
                  className="select"
                  value={memberType}
                  onChange={(e) => setMemberType(e.target.value)}
                >
                  <option value="student">Student</option>
                  <option value="faculty">Faculty</option>
                </select>
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 6 }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setModalOpen(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? "Registering..." : "Register"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
