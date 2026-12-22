import { useState } from "react";
import { Download } from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/Toast";
import type { Book, LoanRecord } from "../types/library";

type ReportType = "sorted" | "available" | "author" | "member" | "overdue";

export function ReportsPage() {
  const { showToast } = useToast();
  const [reportType, setReportType] = useState<ReportType>("sorted");
  const [param, setParam] = useState("");
  const [books, setBooks] = useState<Book[]>([]);
  const [loans, setLoans] = useState<LoanRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [hasRun, setHasRun] = useState(false);

  async function runReport(e?: React.FormEvent) {
    if (e) e.preventDefault();
    setLoading(true);
    setHasRun(true);
    setBooks([]);
    setLoans([]);
    try {
      if (reportType === "sorted") {
        setBooks(await api.reportSortedByIsbn());
      } else if (reportType === "available") {
        setBooks(await api.reportAvailable());
      } else if (reportType === "author") {
        if (!param.trim()) {
          showToast("error", "Enter an author name.");
          setLoading(false);
          return;
        }
        setBooks(await api.reportByAuthor(param.trim()));
      } else if (reportType === "member") {
        if (!param.trim()) {
          showToast("error", "Enter a member ID.");
          setLoading(false);
          return;
        }
        setBooks(await api.reportMemberBorrowed(param.trim()));
      } else if (reportType === "overdue") {
        setLoans(await api.reportOverdue());
      }
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Report failed.");
    } finally {
      setLoading(false);
    }
  }

  function exportCsv() {
    if (books.length === 0) return;
    const header = "ISBN,Title,Author,Year,Category,Available,Total\n";
    const rows = books
      .map(
        (b) =>
          `"${b.isbn}","${b.title.replace(/"/g, '""')}","${b.author.replace(/"/g, '""')}",${b.year},"${b.category}",${b.available_copies},${b.total_copies}`
      )
      .join("\n");
    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `uet-library-report-${reportType}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Library Reports</h1>
          <p className="page-subtitle">
            Generated directly from AVL Inorder Traversal, Author Hash + Linked List, and Member Hash Table
          </p>
        </div>
        {books.length > 0 && (
          <button type="button" className="btn btn-secondary" onClick={exportCsv}>
            <Download size={15} /> Export CSV
          </button>
        )}
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <form
          onSubmit={(e) => void runReport(e)}
          style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}
        >
          <select
            className="select"
            style={{ width: 260 }}
            value={reportType}
            onChange={(e) => {
              setReportType(e.target.value as ReportType);
              setHasRun(false);
            }}
          >
            <option value="sorted">All Books Sorted by ISBN (AVL Inorder)</option>
            <option value="available">Available Books</option>
            <option value="author">Books by Author (Hash + Linked List)</option>
            <option value="member">Borrowed Books by Member (Member Hash)</option>
            <option value="overdue">Overdue Loans</option>
          </select>

          {(reportType === "author" || reportType === "member") && (
            <input
              className="input"
              style={{ flex: 1, minWidth: 200 }}
              placeholder={
                reportType === "author"
                  ? "Enter exact author name (e.g., Robert Martin)"
                  : "Enter member ID (e.g., 2025-EE-001)"
              }
              value={param}
              onChange={(e) => setParam(e.target.value)}
            />
          )}

          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Generating..." : "Generate Report"}
          </button>
        </form>
      </div>

      <div className="card">
        {!hasRun ? (
          <p style={{ margin: 0, color: "var(--muted)" }}>
            Select a report type and click Generate Report.
          </p>
        ) : loading ? (
          <p style={{ margin: 0, color: "var(--muted)" }}>Running report...</p>
        ) : reportType === "overdue" ? (
          loans.length === 0 ? (
            <p style={{ margin: 0, color: "var(--muted)" }}>No overdue loans.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Member</th>
                    <th>Book</th>
                    <th>ISBN</th>
                    <th>Due Date</th>
                  </tr>
                </thead>
                <tbody>
                  {loans.map((l) => (
                    <tr key={l.loan_id}>
                      <td>{l.member_name} ({l.member_id})</td>
                      <td>{l.book_title}</td>
                      <td style={{ fontFamily: "monospace" }}>{l.isbn}</td>
                      <td>{l.due_at.slice(0, 10)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        ) : books.length === 0 ? (
          <p style={{ margin: 0, color: "var(--muted)" }}>No matching records found.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ISBN</th>
                  <th>Title</th>
                  <th>Author</th>
                  <th>Category</th>
                  <th>Year</th>
                  <th>Available</th>
                </tr>
              </thead>
              <tbody>
                {books.map((b) => (
                  <tr key={b.isbn}>
                    <td style={{ fontFamily: "monospace" }}>{b.isbn}</td>
                    <td style={{ fontWeight: 600 }}>{b.title}</td>
                    <td>{b.author}</td>
                    <td>{b.category}</td>
                    <td>{b.year}</td>
                    <td>
                      {b.available_copies} / {b.total_copies}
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
