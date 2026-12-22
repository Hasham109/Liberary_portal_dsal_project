import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/Toast";
import type { Book } from "../types/library";

export function BookDetailsPage() {
  const { isbn = "" } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [book, setBook] = useState<Book | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [removing, setRemoving] = useState(false);

  useEffect(() => {
    setLoading(true);
    api
      .getBook(isbn)
      .then(setBook)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [isbn]);

  async function handleRemove() {
    if (!book) return;
    setRemoving(true);
    try {
      const res = await api.deleteBook(book.isbn);
      showToast("success", res.message);
      navigate("/books");
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Remove failed.");
    } finally {
      setRemoving(false);
    }
  }

  if (loading) return <div className="card">Loading book details...</div>;
  if (error || !book) {
    return (
      <div className="card">
        <p style={{ color: "var(--danger-text)" }}>{error ?? "Book not found."}</p>
        <Link to="/books" className="btn btn-secondary">
          <ArrowLeft size={15} /> Back to Books
        </Link>
      </div>
    );
  }

  const borrowedCount = book.total_copies - book.available_copies;

  return (
    <div>
      <div className="page-header">
        <div>
          <Link to="/books" style={{ fontSize: 13, color: "var(--accent)", display: "inline-flex", alignItems: "center", gap: 4, marginBottom: 6 }}>
            <ArrowLeft size={14} /> Back to Books
          </Link>
          <h1 className="page-title">{book.title}</h1>
          <p className="page-subtitle">ISBN: {book.isbn}</p>
        </div>
        <button
          type="button"
          className="btn btn-danger"
          disabled={removing}
          onClick={() => void handleRemove()}
        >
          <Trash2 size={15} /> {removing ? "Removing..." : "Remove Book"}
        </button>
      </div>

      <div className="stats-grid">
        <div className="card">
          <div className="stat-label">Author</div>
          <div style={{ fontSize: 17, fontWeight: 600, marginTop: 6 }}>{book.author}</div>
        </div>
        <div className="card">
          <div className="stat-label">Category &amp; Year</div>
          <div style={{ fontSize: 17, fontWeight: 600, marginTop: 6 }}>
            {book.category} ({book.year})
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Available / Total</div>
          <div className="stat-value">
            {book.available_copies} / {book.total_copies}
          </div>
          <div className="stat-hint">{borrowedCount} currently borrowed</div>
        </div>
      </div>
    </div>
  );
}
