import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeftRight,
  BookOpen,
  Database,
  Plus,
  Users,
} from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../components/Toast";
import type { ActivityItem, DashboardSummary } from "../types/library";

export function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [activity, setActivity] = useState<ActivityItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [seeding, setSeeding] = useState(false);
  const { showToast } = useToast();

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, act] = await Promise.all([
        api.dashboardSummary(),
        api.recentActivity(8),
      ]);
      setSummary(s);
      setActivity(act);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleSeed() {
    setSeeding(true);
    try {
      const res = await api.seedDemo();
      showToast(
        "success",
        `Seeded ${res.books_added} books and ${res.members_added} members.`
      );
      await loadData();
    } catch (err) {
      showToast(
        "error",
        err instanceof Error ? err.message : "Failed to seed sample data."
      );
    } finally {
      setSeeding(false);
    }
  }

  if (loading) {
    return <div className="card">Loading dashboard metrics...</div>;
  }

  if (error || !summary) {
    return (
      <div className="card">
        <p style={{ color: "var(--danger-text)", margin: "0 0 12px" }}>
          {error ?? "Unable to load summary."}
        </p>
        <button type="button" className="btn btn-primary" onClick={() => void loadData()}>
          Retry
        </button>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Library Overview</h1>
          <p className="page-subtitle">
            Live metrics computed from the AVL Tree catalogue and Member Hash Table
          </p>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <Link to="/books" className="btn btn-secondary">
            <Plus size={15} /> Books
          </Link>
          <Link to="/members" className="btn btn-secondary">
            <Users size={15} /> Members
          </Link>
          <Link to="/circulation" className="btn btn-primary">
            <ArrowLeftRight size={15} /> Borrow / Return
          </Link>
          <button
            type="button"
            className="btn btn-secondary"
            disabled={seeding}
            onClick={() => void handleSeed()}
          >
            <Database size={15} /> {seeding ? "Seeding..." : "Seed 50 Books / 20 Members"}
          </button>
        </div>
      </div>

      <div className="stats-grid">
        <div className="card">
          <div className="stat-label">Unique Titles (AVL)</div>
          <div className="stat-value">
            {summary.unique_books} <span style={{ fontSize: 14, color: "var(--muted)" }}>/ {summary.max_books}</span>
          </div>
          <div className="stat-hint">{summary.total_copies} total physical copies</div>
        </div>
        <div className="card">
          <div className="stat-label">Available Copies</div>
          <div className="stat-value">{summary.available_copies}</div>
          <div className="stat-hint">{summary.borrowed_copies} currently borrowed</div>
        </div>
        <div className="card">
          <div className="stat-label">Registered Members</div>
          <div className="stat-value">
            {summary.registered_members} <span style={{ fontSize: 14, color: "var(--muted)" }}>/ {summary.max_members}</span>
          </div>
          <div className="stat-hint">{summary.active_loans_count} active loan(s)</div>
        </div>
        <div className="card">
          <div className="stat-label">Stock Alerts</div>
          <div className="stat-value">{summary.low_stock_count + summary.out_of_stock_count}</div>
          <div className="stat-hint">
            {summary.out_of_stock_count} out of stock · {summary.low_stock_count} low stock (&le;{summary.low_stock_threshold})
          </div>
        </div>
      </div>

      <div className="two-col-grid">
        <div className="card">
          <h2 style={{ fontSize: 15, margin: "0 0 12px", display: "flex", alignItems: "center", gap: 8 }}>
            <AlertTriangle size={16} color="#b45309" /> Low &amp; Out-of-Stock Attention
          </h2>
          {summary.out_of_stock_books.length === 0 && summary.low_stock_books.length === 0 ? (
            <p style={{ fontSize: 13, color: "var(--muted)", margin: 0 }}>
              All titles currently have healthy stock levels.
            </p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Title</th>
                    <th>Available</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.out_of_stock_books.slice(0, 5).map((b) => (
                    <tr key={b.isbn}>
                      <td>
                        <Link to={`/books/${b.isbn}`} style={{ fontWeight: 600, color: "var(--accent)" }}>
                          {b.title}
                        </Link>
                      </td>
                      <td>
                        {b.available_copies}/{b.total_copies}
                      </td>
                      <td>
                        <span className="badge badge-danger">Out of stock</span>
                      </td>
                    </tr>
                  ))}
                  {summary.low_stock_books.slice(0, 5).map((b) => (
                    <tr key={b.isbn}>
                      <td>
                        <Link to={`/books/${b.isbn}`} style={{ fontWeight: 600, color: "var(--accent)" }}>
                          {b.title}
                        </Link>
                      </td>
                      <td>
                        {b.available_copies}/{b.total_copies}
                      </td>
                      <td>
                        <span className="badge badge-warn">Low stock</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <h2 style={{ fontSize: 15, margin: "0 0 12px", display: "flex", alignItems: "center", gap: 8 }}>
            <BookOpen size={16} color="var(--accent)" /> Recent Activity
          </h2>
          {activity.length === 0 ? (
            <p style={{ fontSize: 13, color: "var(--muted)", margin: 0 }}>
              No recorded activity yet. Add a book or seed sample data to begin.
            </p>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: 10 }}>
              {activity.map((item) => (
                <li
                  key={item.activity_id}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    gap: 12,
                    fontSize: 13,
                    paddingBottom: 8,
                    borderBottom: "1px solid var(--border)",
                  }}
                >
                  <span>{item.description}</span>
                  <span className="badge badge-neutral">{item.action_type}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
