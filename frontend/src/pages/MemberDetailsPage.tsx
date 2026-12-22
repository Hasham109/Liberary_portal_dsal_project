import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/Toast";
import type { MemberCirculation } from "../types/library";

export function MemberDetailsPage() {
  const { memberId = "" } = useParams();
  const { showToast } = useToast();
  const [data, setData] = useState<MemberCirculation | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [returningIsbn, setReturningIsbn] = useState<string | null>(null);

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.memberCirculation(memberId);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load member.");
    } finally {
      setLoading(false);
    }
  }, [memberId]);

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  async function handleReturn(isbn: string) {
    if (!data) return;
    setReturningIsbn(isbn);
    try {
      const res = await api.returnBook(data.member.member_id, isbn);
      showToast("success", res.message);
      await loadProfile();
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Return failed.");
    } finally {
      setReturningIsbn(null);
    }
  }

  if (loading) return <div className="card">Loading member profile...</div>;
  if (error || !data) {
    return (
      <div className="card">
        <p style={{ color: "var(--danger-text)" }}>{error ?? "Member not found."}</p>
        <Link to="/members" className="btn btn-secondary">
          <ArrowLeft size={15} /> Back to Members
        </Link>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <Link
            to="/members"
            style={{
              fontSize: 13,
              color: "var(--accent)",
              display: "inline-flex",
              alignItems: "center",
              gap: 4,
              marginBottom: 6,
            }}
          >
            <ArrowLeft size={14} /> Back to Members
          </Link>
          <h1 className="page-title">{data.member.name}</h1>
          <p className="page-subtitle">
            ID: {data.member.member_id} · Type: {data.member.member_type}
          </p>
        </div>
        <Link to="/circulation" className="btn btn-primary">
          Go to Circulation
        </Link>
      </div>

      <div className="stats-grid">
        <div className="card">
          <div className="stat-label">Borrowed Books</div>
          <div className="stat-value">
            {data.member.borrowed_count} / {data.max_borrowed}
          </div>
          <div className="stat-hint">
            {data.max_borrowed - data.member.borrowed_count} slot(s) remaining
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Total Loan History</div>
          <div className="stat-value">{data.loan_history.length}</div>
          <div className="stat-hint">Recorded in SQLite loan history</div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <h2 style={{ fontSize: 16, margin: "0 0 12px" }}>Currently Borrowed Books</h2>
        {data.borrowed_books.length === 0 ? (
          <p style={{ margin: 0, color: "var(--muted)", fontSize: 14 }}>
            This member currently has no borrowed books.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ISBN</th>
                  <th>Title</th>
                  <th>Author</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {data.borrowed_books.map((book) => (
                  <tr key={book.isbn}>
                    <td style={{ fontFamily: "monospace" }}>{book.isbn}</td>
                    <td>
                      <Link
                        to={`/books/${book.isbn}`}
                        style={{ color: "var(--accent)", fontWeight: 600 }}
                      >
                        {book.title}
                      </Link>
                    </td>
                    <td>{book.author}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={returningIsbn === book.isbn}
                        onClick={() => void handleReturn(book.isbn)}
                      >
                        {returningIsbn === book.isbn ? "Returning..." : "Return"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card">
        <h2 style={{ fontSize: 16, margin: "0 0 12px" }}>Loan History</h2>
        {data.loan_history.length === 0 ? (
          <p style={{ margin: 0, color: "var(--muted)", fontSize: 14 }}>
            No loan history recorded yet.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Title</th>
                  <th>ISBN</th>
                  <th>Borrowed</th>
                  <th>Due</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {data.loan_history.map((loan) => (
                  <tr key={loan.loan_id}>
                    <td>{loan.title ?? loan.isbn}</td>
                    <td style={{ fontFamily: "monospace" }}>{loan.isbn}</td>
                    <td>{loan.borrowed_at.slice(0, 10)}</td>
                    <td>{loan.due_at.slice(0, 10)}</td>
                    <td>
                      {loan.returned_at ? (
                        <span className="badge badge-neutral">
                          Returned {loan.returned_at.slice(0, 10)}
                        </span>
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
    </div>
  );
}
