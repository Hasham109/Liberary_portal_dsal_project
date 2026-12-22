import { useCallback, useEffect, useState } from "react";
import { ArrowLeftRight, CheckCircle2 } from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/Toast";
import type { Book, Member, MemberCirculation } from "../types/library";

export function CirculationPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState<"borrow" | "return">("borrow");

  const [members, setMembers] = useState<Member[]>([]);
  const [selectedMemberId, setSelectedMemberId] = useState("");
  const [memberInfo, setMemberInfo] = useState<MemberCirculation | null>(null);

  const [isbnInput, setIsbnInput] = useState("");
  const [selectedBook, setSelectedBook] = useState<Book | null>(null);
  const [bookLookupError, setBookLookupError] = useState<string | null>(null);

  const [submitting, setSubmitting] = useState(false);

  const loadMembers = useCallback(async () => {
    try {
      const list = await api.listMembers();
      setMembers(list);
    } catch {
      // Handled gracefully in UI
    }
  }, []);

  useEffect(() => {
    void loadMembers();
  }, [loadMembers]);

  const loadMemberCirculation = useCallback(async (id: string) => {
    const trimmed = id.trim();
    if (!trimmed) {
      setMemberInfo(null);
      return;
    }
    try {
      const info = await api.memberCirculation(trimmed);
      setMemberInfo(info);
    } catch {
      setMemberInfo(null);
    }
  }, []);

  useEffect(() => {
    void loadMemberCirculation(selectedMemberId);
  }, [selectedMemberId, loadMemberCirculation]);

  async function lookupBookByIsbn() {
    const trimmed = isbnInput.trim();
    if (!trimmed) return;
    setBookLookupError(null);
    try {
      const b = await api.searchByIsbn(trimmed);
      setSelectedBook(b);
    } catch (err) {
      setSelectedBook(null);
      setBookLookupError(err instanceof Error ? err.message : "Book not found.");
    }
  }

  async function handleBorrow(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedMemberId.trim() || !isbnInput.trim()) {
      showToast("error", "Please enter both Member ID and 13-digit ISBN.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.borrowBook(selectedMemberId.trim(), isbnInput.trim());
      showToast("success", res.message);
      setSelectedBook(res.book);
      await loadMemberCirculation(selectedMemberId);
      await loadMembers();
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Borrow failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReturn(isbn: string) {
    if (!selectedMemberId.trim()) return;
    setSubmitting(true);
    try {
      const res = await api.returnBook(selectedMemberId.trim(), isbn);
      showToast("success", res.message);
      await loadMemberCirculation(selectedMemberId);
      await loadMembers();
      if (selectedBook?.isbn === isbn) {
        setSelectedBook(res.book);
      }
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Return failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Circulation Desk</h1>
          <p className="page-subtitle">
            Borrow and return books with live 5-book limit and stock validation in LibrarySystem
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            className={`btn ${tab === "borrow" ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setTab("borrow")}
          >
            Borrow Book
          </button>
          <button
            type="button"
            className={`btn ${tab === "return" ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setTab("return")}
          >
            Return Book
          </button>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card">
          <h2 style={{ fontSize: 16, margin: "0 0 12px" }}>1. Select Member</h2>
          <label className="field-label">Registered Member</label>
          <select
            className="select"
            value={selectedMemberId}
            onChange={(e) => setSelectedMemberId(e.target.value)}
            style={{ marginBottom: 10 }}
          >
            <option value="">-- Choose a member --</option>
            {members.map((m) => (
              <option key={m.member_id} value={m.member_id}>
                {m.member_id} — {m.name} ({m.borrowed_count}/5)
              </option>
            ))}
          </select>

          <label className="field-label">Or enter Member ID directly</label>
          <input
            className="input"
            placeholder="e.g., 2025-EE-001"
            value={selectedMemberId}
            onChange={(e) => setSelectedMemberId(e.target.value)}
          />

          {memberInfo && (
            <div
              style={{
                marginTop: 14,
                padding: 12,
                borderRadius: 8,
                background: "#f8fafc",
                border: "1px solid var(--border)",
                fontSize: 13,
              }}
            >
              <div>
                <strong>{memberInfo.member.name}</strong> ({memberInfo.member.member_id})
              </div>
              <div style={{ color: "var(--muted)", marginTop: 4 }}>
                Borrowed: <strong>{memberInfo.member.borrowed_count}</strong> /{" "}
                {memberInfo.max_borrowed} (
                {memberInfo.max_borrowed - memberInfo.member.borrowed_count} remaining)
              </div>
            </div>
          )}
        </div>

        <div className="card">
          {tab === "borrow" ? (
            <form onSubmit={(e) => void handleBorrow(e)}>
              <h2 style={{ fontSize: 16, margin: "0 0 12px", display: "flex", alignItems: "center", gap: 8 }}>
                <ArrowLeftRight size={16} color="var(--accent)" /> 2. Borrow Book by ISBN
              </h2>
              <label className="field-label">13-Digit ISBN</label>
              <div style={{ display: "flex", gap: 8, marginBottom: 10 }}>
                <input
                  className="input"
                  placeholder="9780132350884"
                  value={isbnInput}
                  onChange={(e) => setIsbnInput(e.target.value)}
                />
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => void lookupBookByIsbn()}
                >
                  Check
                </button>
              </div>

              {bookLookupError && (
                <div className="field-error" style={{ marginBottom: 10 }}>
                  {bookLookupError}
                </div>
              )}

              {selectedBook && (
                <div
                  style={{
                    marginBottom: 14,
                    padding: 12,
                    borderRadius: 8,
                    background: "#f8fafc",
                    border: "1px solid var(--border)",
                    fontSize: 13,
                  }}
                >
                  <div style={{ fontWeight: 600 }}>{selectedBook.title}</div>
                  <div style={{ color: "var(--muted)" }}>
                    {selectedBook.author} · Available: {selectedBook.available_copies}/
                    {selectedBook.total_copies}
                  </div>
                </div>
              )}

              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Processing..." : "Confirm Borrow"}
              </button>
            </form>
          ) : (
            <div>
              <h2 style={{ fontSize: 16, margin: "0 0 12px", display: "flex", alignItems: "center", gap: 8 }}>
                <CheckCircle2 size={16} color="#047857" /> 2. Select Book to Return
              </h2>
              {!memberInfo ? (
                <p style={{ margin: 0, color: "var(--muted)", fontSize: 13 }}>
                  Select a valid member on the left to view their borrowed books.
                </p>
              ) : memberInfo.borrowed_books.length === 0 ? (
                <p style={{ margin: 0, color: "var(--muted)", fontSize: 13 }}>
                  This member has no currently borrowed books.
                </p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {memberInfo.borrowed_books.map((book) => (
                    <div
                      key={book.isbn}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 10,
                        padding: 10,
                        border: "1px solid var(--border)",
                        borderRadius: 8,
                      }}
                    >
                      <div>
                        <div style={{ fontWeight: 600, fontSize: 14 }}>{book.title}</div>
                        <div style={{ fontSize: 12, color: "var(--muted)" }}>
                          ISBN: {book.isbn} · {book.author}
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn btn-primary"
                        disabled={submitting}
                        onClick={() => void handleReturn(book.isbn)}
                      >
                        {submitting ? "..." : "Return"}
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
