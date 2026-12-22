import { useState } from "react";
import type { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  ArrowLeftRight,
  BarChart3,
  BookOpen,
  LayoutDashboard,
  Menu,
  Search,
  Users,
  X,
} from "lucide-react";

const navItems = [
  { to: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { to: "/books", label: "Books", icon: BookOpen },
  { to: "/members", label: "Members", icon: Users },
  { to: "/circulation", label: "Circulation", icon: ArrowLeftRight },
  { to: "/reports", label: "Reports", icon: BarChart3 },
];

export function AppShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [quickIsbn, setQuickIsbn] = useState("");
  const navigate = useNavigate();

  function handleQuickSearch(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = quickIsbn.trim();
    if (!trimmed) return;
    navigate(`/books?mode=isbn&q=${encodeURIComponent(trimmed)}`);
    setQuickIsbn("");
  }

  return (
    <div className="app-layout">
      <aside className={`sidebar ${mobileOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <BookOpen size={22} color="#38bdf8" />
          <div>
            <div className="sidebar-brand-title">UET Library</div>
            <div className="sidebar-brand-sub">DSA Management System</div>
          </div>
          <button
            type="button"
            className="btn btn-secondary mobile-menu-btn"
            style={{ marginLeft: "auto", padding: "4px 6px" }}
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X size={16} />
          </button>
        </div>

        <nav aria-label="Primary navigation">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `nav-link ${isActive ? "active" : ""}`
                }
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div
          style={{
            marginTop: "auto",
            padding: "12px 10px 4px",
            borderTop: "1px solid rgba(255,255,255,0.08)",
            fontSize: 12,
            color: "#94a3b8",
          }}
        >
          AVL Tree + 3 Hash Tables
          <br />
          Capacity: 200 Books · 50 Members
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <button
              type="button"
              className="btn btn-secondary mobile-menu-btn"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <span style={{ fontSize: 13, color: "var(--muted)", fontWeight: 600 }}>
              EE234L · Librarian Portal
            </span>
          </div>

          <form
            onSubmit={handleQuickSearch}
            style={{ display: "flex", alignItems: "center", gap: 8, maxWidth: 320, width: "100%" }}
          >
            <div style={{ position: "relative", flex: 1 }}>
              <Search
                size={15}
                style={{
                  position: "absolute",
                  left: 10,
                  top: "50%",
                  transform: "translateY(-50%)",
                  color: "var(--muted)",
                }}
              />
              <input
                className="input"
                style={{ paddingLeft: 32, fontSize: 13 }}
                placeholder="Quick ISBN lookup..."
                value={quickIsbn}
                onChange={(e) => setQuickIsbn(e.target.value)}
                aria-label="Quick ISBN lookup"
              />
            </div>
          </form>
        </header>

        <main className="content">{children}</main>
      </div>
    </div>
  );
}
