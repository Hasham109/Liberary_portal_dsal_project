import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Plus, Search, Trash2, Edit3 } from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/Toast";
import type { Book } from "../types/library";

type SearchMode = "all" | "isbn" | "title" | "author";

export function BooksPage() {
  const [searchParams] = useSearchParams();
  const { showToast } = useToast();

  const [books, setBooks] = useState<Book[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 15;

  const [mode, setMode] = useState<SearchMode>(
    (searchParams.get("mode") as SearchMode) || "all"
  );
  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [availability, setAvailability] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingBook, setEditingBook] = useState<Book | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Book | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [formIsbn, setFormIsbn] = useState("");
  const [formTitle, setFormTitle] = useState("");
  const [formAuthor, setFormAuthor] = useState("");
  const [formYear, setFormYear] = useState("2024");
  const [formCategory, setFormCategory] = useState("");
  const [formCopies, setFormCopies] = useState("1");
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});

  const loadBooks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const trimmed = query.trim();
      if (mode !== "all" && trimmed) {
        if (mode === "isbn") {
          const b = await api.searchByIsbn(trimmed);
          setBooks([b]);
          setTotal(1);
        } else if (mode === "title") {
          const b = await api.searchByTitle(trimmed);
          setBooks([b]);
          setTotal(1);
        } else if (mode === "author") {
          const list = await api.searchByAuthor(trimmed);
          setBooks(list);
          setTotal(list.length);
        }
      } else {
        const res = await api.listBooks({
          availability: availability || undefined,
          page,
          page_size: pageSize,
        });
        setBooks(res.items);
        setTotal(res.total);
      }
    } catch (err) {
      if (err instanceof Error && "status" in err && (err as { status: number }).status === 404) {
        setBooks([]);
        setTotal(0);
      } else {
        setError(err instanceof Error ? err.message : "Failed to load books.");
      }
    } finally {
      setLoading(false);
    }
  }, [availability, mode, page, query]);

  useEffect(() => {
    void loadBooks();
  }, [loadBooks]);

  function openAddModal() {
    setEditingBook(null);
    setFormIsbn("");
    setFormTitle("");
    setFormAuthor("");
    setFormYear("2024");
    setFormCategory("");
    setFormCopies("1");
    setFormErrors({});
    setModalOpen(true);
  }

  function openEditModal(book: Book) {
    setEditingBook(book);
    setFormIsbn(book.isbn);
    setFormTitle(book.title);
    setFormAuthor(book.author);
    setFormYear(String(book.year));
    setFormCategory(book.category);
    setFormCopies(String(book.total_copies));
    setFormErrors({});
    setModalOpen(true);
  }

  function validateForm(): boolean {
    const errs: Record<string, string> = {};
    if (!editingBook && !/^\d{13}$/.test(formIsbn.trim())) {
      errs.isbn = "ISBN must be exactly 13 digits.";
    }
    if (!formTitle.trim()) errs.title = "Title is required.";
    if (!formAuthor.trim()) errs.author = "Author is required.";
    if (!formCategory.trim()) errs.category = "Category is required.";
    const yr = Number(formYear);
    if (!Number.isInteger(yr)) errs.year = "Year must be a whole number.";
    const cp = Number(formCopies);
    if (!Number.isInteger(cp) || cp <= 0) {
      errs.copies = "Total copies must be a positive integer.";
    }
    setFormErrors(errs);
    return Object.keys(errs).length === 0;
  }

  async function handleSaveBook(e: React.FormEvent) {
    e.preventDefault();
    if (!validateForm()) return;
    setSubmitting(true);
    try {
      if (editingBook) {
        await api.updateBook(editingBook.isbn, {
          title: formTitle.trim(),
          author: formAuthor.trim(),
          year: Number(formYear),
          category: formCategory.trim(),
          total_copies: Number(formCopies),
        });
        showToast("success", "Book updated and indexes synchronized.");
      } else {
        await api.createBook({
          isbn: formIsbn.trim(),
          title: formTitle.trim(),
          author: formAuthor.trim(),
          year: Number(formYear),
          category: formCategory.trim(),
          total_copies: Number(formCopies),
        });
        showToast("success", "Book added to AVL Tree and indexes.");
      }
      setModalOpen(false);
      await loadBooks();
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Save failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    try {
      const res = await api.deleteBook(deleteTarget.isbn);
      showToast("success", res.message);
      setDeleteTarget(null);
      await loadBooks();
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Delete failed.");
    } finally {
      setSubmitting(false);
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Books Catalogue</h1>
          <p className="page-subtitle">
            Search by ISBN (AVL Tree), Exact Title (Title Hash &rarr; AVL), or Author (Author Hash &rarr; ISBN List &rarr; AVL)
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openAddModal}>
          <Plus size={16} /> Add Book
        </button>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPage(1);
            void loadBooks();
          }}
          style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}
        >
          <select
            className="select"
            style={{ width: 170 }}
            value={mode}
            onChange={(e) => {
              setMode(e.target.value as SearchMode);
              setPage(1);
            }}
            aria-label="Search mode"
          >
            <option value="all">Browse All (AVL)</option>
            <option value="isbn">ISBN (AVL Tree)</option>
            <option value="title">Exact Title (Hash)</option>
            <option value="author">Author (Hash + List)</option>
          </select>

          {mode !== "all" ? (
            <input
              className="input"
              style={{ flex: 1, minWidth: 220 }}
              placeholder={
                mode === "isbn"
                  ? "Enter 13-digit ISBN..."
                  : mode === "title"
                  ? "Enter exact book title..."
                  : "Enter exact author name..."
              }
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          ) : (
            <select
              className="select"
              style={{ width: 190 }}
              value={availability}
              onChange={(e) => {
                setAvailability(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by availability"
            >
              <option value="">All availability</option>
              <option value="available">Available only</option>
              <option value="out_of_stock">Out of stock</option>
            </select>
          )}

          <button type="submit" className="btn btn-primary">
            <Search size={15} /> Search
          </button>

          {(mode !== "all" || query || availability) && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setMode("all");
                setQuery("");
                setAvailability("");
                setPage(1);
              }}
            >
              Reset
            </button>
          )}
        </form>
      </div>

      <div className="card">
        {loading ? (
          <p style={{ margin: 0, color: "var(--muted)" }}>Loading catalogue...</p>
        ) : error ? (
          <p style={{ margin: 0, color: "var(--danger-text)" }}>{error}</p>
        ) : books.length === 0 ? (
          <p style={{ margin: 0, color: "var(--muted)" }}>
            No matching books found. Try another search or add a new book.
          </p>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ISBN</th>
                    <th>Title</th>
                    <th>Author</th>
                    <th>Category</th>
                    <th>Year</th>
                    <th>Copies</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {books.map((book) => (
                    <tr key={book.isbn}>
                      <td style={{ fontFamily: "monospace" }}>{book.isbn}</td>
                      <td>
                        <Link
                          to={`/books/${book.isbn}`}
                          style={{ fontWeight: 600, color: "var(--accent)" }}
                        >
                          {book.title}
                        </Link>
                      </td>
                      <td>{book.author}</td>
                      <td>{book.category}</td>
                      <td>{book.year}</td>
                      <td>
                        {book.available_copies} / {book.total_copies}
                      </td>
                      <td>
                        {book.available_copies === 0 ? (
                          <span className="badge badge-danger">Out of stock</span>
                        ) : book.available_copies <= 2 ? (
                          <span className="badge badge-warn">Low stock</span>
                        ) : (
                          <span className="badge badge-success">Available</span>
                        )}
                      </td>
                      <td>
                        <div style={{ display: "flex", gap: 6 }}>
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ padding: "5px 8px" }}
                            onClick={() => openEditModal(book)}
                            aria-label={`Edit ${book.title}`}
                          >
                            <Edit3 size={14} />
                          </button>
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ padding: "5px 8px", color: "var(--danger-text)" }}
                            onClick={() => setDeleteTarget(book)}
                            aria-label={`Remove ${book.title}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {mode === "all" && total > pageSize && (
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  marginTop: 14,
                  fontSize: 13,
                }}
              >
                <span style={{ color: "var(--muted)" }}>
                  Page {page} of {totalPages} ({total} books)
                </span>
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => p - 1)}
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    disabled={page >= totalPages}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {modalOpen && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal">
            <h2 style={{ margin: "0 0 14px", fontSize: 18 }}>
              {editingBook ? "Edit Book" : "Add New Book"}
            </h2>
            <form onSubmit={(e) => void handleSaveBook(e)} style={{ display: "grid", gap: 12 }}>
              <div>
                <label className="field-label">13-Digit ISBN</label>
                <input
                  className="input"
                  value={formIsbn}
                  disabled={Boolean(editingBook)}
                  onChange={(e) => setFormIsbn(e.target.value)}
                  placeholder="9780132350884"
                />
                {formErrors.isbn && <div className="field-error">{formErrors.isbn}</div>}
              </div>
              <div>
                <label className="field-label">Title</label>
                <input
                  className="input"
                  value={formTitle}
                  onChange={(e) => setFormTitle(e.target.value)}
                />
                {formErrors.title && <div className="field-error">{formErrors.title}</div>}
              </div>
              <div>
                <label className="field-label">Author</label>
                <input
                  className="input"
                  value={formAuthor}
                  onChange={(e) => setFormAuthor(e.target.value)}
                />
                {formErrors.author && <div className="field-error">{formErrors.author}</div>}
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                <div>
                  <label className="field-label">Year</label>
                  <input
                    className="input"
                    type="number"
                    value={formYear}
                    onChange={(e) => setFormYear(e.target.value)}
                  />
                  {formErrors.year && <div className="field-error">{formErrors.year}</div>}
                </div>
                <div>
                  <label className="field-label">Total Copies</label>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    value={formCopies}
                    onChange={(e) => setFormCopies(e.target.value)}
                  />
                  {formErrors.copies && <div className="field-error">{formErrors.copies}</div>}
                </div>
              </div>
              <div>
                <label className="field-label">Category</label>
                <input
                  className="input"
                  value={formCategory}
                  onChange={(e) => setFormCategory(e.target.value)}
                />
                {formErrors.category && <div className="field-error">{formErrors.category}</div>}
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
                  {submitting ? "Saving..." : editingBook ? "Save Changes" : "Add Book"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {deleteTarget && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal">
            <h2 style={{ margin: "0 0 8px", fontSize: 18 }}>Remove Book</h2>
            <p style={{ margin: "0 0 16px", fontSize: 14, color: "var(--muted)" }}>
              Remove <strong>{deleteTarget.title}</strong> (ISBN {deleteTarget.isbn}) from the AVL tree and all indexes? Deletion is blocked if any copy is currently borrowed.
            </p>
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setDeleteTarget(null)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger"
                disabled={submitting}
                onClick={() => void handleDelete()}
              >
                {submitting ? "Removing..." : "Confirm Remove"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
