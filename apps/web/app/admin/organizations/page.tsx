"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState, type CSSProperties, type FormEvent } from "react";
import ProfileMenu from "@/components/profile-menu";

type Organization = { id: string; name: string; status?: string; created_at?: string };
type Profile = { id: string; email: string | null; display_name: string | null };
type Membership = {
  id: string; user_id: string; organization_id: string; role: string; status: string; created_at?: string;
};
type Overview = { organizations: Organization[]; memberships: Membership[]; profiles: Profile[] };

const roles = [
  { value: "org_admin", label: "Organization Admin" },
  { value: "manager", label: "Manager" },
  { value: "member", label: "Member" },
  { value: "viewer", label: "Viewer" },
];

const fieldStyle: CSSProperties = {
  width: "100%", minWidth: 0, padding: "11px 12px", borderRadius: 8,
  border: "1px solid rgba(148,163,184,.2)", background: "#0b1322",
  color: "#edf2ff", fontSize: 12, outline: "none",
};
const buttonStyle: CSSProperties = {
  padding: "10px 14px", borderRadius: 8, border: "1px solid rgba(148,163,184,.2)",
  background: "#8b9cff", color: "#090d16", fontSize: 12, fontWeight: 700, cursor: "pointer",
};
const subtleButtonStyle: CSSProperties = {
  ...buttonStyle, background: "#182238", color: "#dce2ff",
};
const cellStyle: CSSProperties = {
  padding: "13px 14px", borderBottom: "1px solid rgba(148,163,184,.09)",
  textAlign: "left", verticalAlign: "middle", fontSize: 12,
};

export default function OrganizationManagementPage() {
  const [data, setData] = useState<Overview>({ organizations: [], memberships: [], profiles: [] });
  const [selectedOrganization, setSelectedOrganization] = useState("");
  const [filterOrganization, setFilterOrganization] = useState("");
  const [email, setEmail] = useState("");
  const [newRole, setNewRole] = useState("manager");
  const [search, setSearch] = useState("");
  const [message, setMessage] = useState("");
  const [messageKind, setMessageKind] = useState<"success" | "error">("success");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [pending, setPending] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const response = await fetch("/api/admin/overview", { cache: "no-store" });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Unable to load organization data.");
      const next = result as Overview;
      setData(next);
      setSelectedOrganization((current) => current || next.organizations[0]?.id || "");
      setMessage("");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to load organization data.");
      setMessageKind("error");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
  let active = true;

  fetch("/api/admin/overview", { cache: "no-store" })
    .then(async (response) => {
      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Unable to load organization data.");
      }

      return result as Overview;
    })
    .then((next) => {
      if (!active) return;

      setData(next);
      setSelectedOrganization((current) => current || next.organizations[0]?.id || "");
      setMessage("");
    })
    .catch((error) => {
      if (!active) return;

      setMessage(error instanceof Error ? error.message : "Unable to load organization data.");
      setMessageKind("error");
    })
    .finally(() => {
      if (active) setLoading(false);
    });

  return () => {
    active = false;
  };
}, []);

  const profileById = useMemo(() => new Map(data.profiles.map((profile) => [profile.id, profile])), [data.profiles]);
  const organizationById = useMemo(() => new Map(data.organizations.map((org) => [org.id, org])), [data.organizations]);
  const visibleMemberships = useMemo(() => {
    const query = search.trim().toLowerCase();
    return data.memberships
      .filter((membership) => !filterOrganization || membership.organization_id === filterOrganization)
      .filter((membership) => {
        if (!query) return true;
        const profile = profileById.get(membership.user_id);
        return (profile?.email || "").toLowerCase().includes(query) ||
          (profile?.display_name || "").toLowerCase().includes(query);
      });
  }, [data.memberships, profileById, search, filterOrganization]);

  async function assignExistingUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedOrganization) return;
    setSaving(true);
    setMessage("");
    try {
      const response = await fetch("/api/admin/memberships", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, organizationId: selectedOrganization, role: newRole }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Unable to assign user.");
      setEmail("");
      setMessage("Existing user added to the organization.");
      setMessageKind("success");
      await load();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to assign user.");
      setMessageKind("error");
    } finally {
      setSaving(false);
    }
  }

  async function updateMembership(membershipId: string, changes: { role?: string; status?: string }) {
    setPending(membershipId);
    setMessage("");
    try {
      const response = await fetch("/api/admin/memberships", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ membershipId, ...changes }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Membership update failed.");
      setMessage("Membership updated successfully.");
      setMessageKind("success");
      await load();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Membership update failed.");
      setMessageKind("error");
    } finally {
      setPending(null);
    }
  }

  const activeCount = data.memberships.filter((item) => item.status === "active").length;
  const suspendedCount = data.memberships.filter((item) => item.status === "suspended").length;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">M</div><div className="brand-copy"><div className="brand-name">MARKETING OS</div><div className="brand-sub">INTELLIGENCE PLATFORM</div></div></div>
        <div>
          <div className="nav-label">WORKSPACE</div>
          <nav className="nav-list">
            <Link className="nav-item" href="/"><span className="nav-icon">▦</span><span className="nav-text">Overview</span></Link>
            <Link className="nav-item" href="/agents"><span className="nav-icon">✳</span><span className="nav-text">AI Agent Hub</span></Link>
          </nav>
        </div>
        <div>
          <div className="nav-label">ADMINISTRATION</div>
          <nav className="nav-list">
            <Link className="nav-item active" href="/admin/organizations"><span className="nav-icon">▦</span><span className="nav-text">Organizations & Users</span></Link>
          </nav>
        </div>
        <div className="sidebar-bottom"><strong>Super Admin controls</strong><p>Membership changes are routed through server-side authorization and audited database functions.</p></div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="crumb">Administration / <span style={{ color: "#e7ebf5" }}>Organizations & Users</span></div>
          <div className="top-right"><span>Development workspace</span><ProfileMenu /></div>
        </header>

        <div className="content">
          <div className="eyebrow">Platform administration</div>
          <div className="page-heading">
            <div><h1>Organizations & users</h1><p>Manage registered accounts and organization-scoped memberships.</p></div>
            <div className="status-pill"><span className="dot" /> Super Admin controls</div>
          </div>

          <section className="stats">
            <div className="panel stat"><div className="stat-top">Organizations</div><div className="stat-value">{data.organizations.length}</div><div className="stat-foot">Registered workspaces</div></div>
            <div className="panel stat"><div className="stat-top">Memberships</div><div className="stat-value">{data.memberships.length}</div><div className="stat-foot">Across all organizations</div></div>
            <div className="panel stat"><div className="stat-top">Active memberships</div><div className="stat-value">{activeCount}</div><div className="stat-foot">Currently enabled</div></div>
            <div className="panel stat"><div className="stat-top">Suspended memberships</div><div className="stat-value">{suspendedCount}</div><div className="stat-foot">Access disabled</div></div>
          </section>

          <section className="panel" style={{ marginTop: 16 }}>
            <div className="panel-head"><h2>Add existing user</h2><span>Organization access</span></div>
            <form onSubmit={assignExistingUser} style={{ padding: 18, display: "grid", gridTemplateColumns: "minmax(220px,1.2fr) minmax(190px,.9fr) minmax(170px,.75fr) auto", gap: 12, alignItems: "end" }}>
              <label style={{ color: "#aab6c8", fontSize: 11 }}>User email address
                <input style={{ ...fieldStyle, marginTop: 8 }} type="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="name@company.com" />
              </label>
              <label style={{ color: "#aab6c8", fontSize: 11 }}>Organization
                <select style={{ ...fieldStyle, marginTop: 8 }} required value={selectedOrganization} onChange={(event) => setSelectedOrganization(event.target.value)}>
                  {data.organizations.map((organization) => <option key={organization.id} value={organization.id}>{organization.name}</option>)}
                </select>
              </label>
              <label style={{ color: "#aab6c8", fontSize: 11 }}>Organization role
                <select style={{ ...fieldStyle, marginTop: 8 }} value={newRole} onChange={(event) => setNewRole(event.target.value)}>
                  {roles.map((role) => <option key={role.value} value={role.value}>{role.label}</option>)}
                </select>
              </label>
              <button type="submit" disabled={saving || loading || !selectedOrganization} style={{ ...buttonStyle, opacity: saving || loading || !selectedOrganization ? .55 : 1 }}>
                {saving ? "Adding…" : "Add existing user"}
              </button>
              <p style={{ gridColumn: "1 / -1", margin: 0, color: "#75829a", fontSize: 10 }}>Only existing registered accounts can be assigned. New-user email invitations are not enabled.</p>
            </form>
          </section>

          {message && <div role="status" style={{ marginTop: 14, padding: "12px 15px", borderRadius: 9, border: `1px solid ${messageKind === "error" ? "rgba(248,113,113,.25)" : "rgba(91,209,164,.22)"}`, background: messageKind === "error" ? "rgba(127,29,29,.13)" : "rgba(16,185,129,.08)", color: messageKind === "error" ? "#fda4af" : "#78d9b2", fontSize: 12 }}>{message}</div>}

          <section className="panel" style={{ marginTop: 16 }}>
            <div className="panel-head">
              <h2>Organization memberships</h2>
              <button type="button" onClick={() => void load()} disabled={loading} style={subtleButtonStyle}>{loading ? "Refreshing…" : "Refresh"}</button>
            </div>
            <div style={{ padding: 16, display: "flex", gap: 12, flexWrap: "wrap" }}>
              <select aria-label="Filter organization" style={{ ...fieldStyle, maxWidth: 300 }} value={filterOrganization} onChange={(event) => setFilterOrganization(event.target.value)}>
                <option value="">All organizations</option>
                {data.organizations.map((organization) => <option key={organization.id} value={organization.id}>{organization.name}</option>)}
              </select>
              <input aria-label="Search members" style={{ ...fieldStyle, maxWidth: 360 }} value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search by name or email…" />
              <span style={{ alignSelf: "center", color: "#8994a8", fontSize: 11 }}>{visibleMemberships.length} memberships</span>
            </div>
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", minWidth: 850 }}>
                <thead><tr style={{ color: "#8994a8", background: "rgba(7,12,22,.28)" }}>
                  <th style={cellStyle}>User</th><th style={cellStyle}>Organization</th><th style={cellStyle}>Role</th><th style={cellStyle}>Status</th><th style={cellStyle}>Actions</th>
                </tr></thead>
                <tbody>
                  {visibleMemberships.map((membership) => {
                    const profile = profileById.get(membership.user_id);
                    const organization = organizationById.get(membership.organization_id);
                    const busy = pending === membership.id;
                    return <tr key={membership.id}>
                      <td style={cellStyle}><strong>{profile?.display_name || profile?.email || "Unknown user"}</strong><div style={{ color: "#8994a8", fontSize: 10, marginTop: 4 }}>{profile?.email || membership.user_id}</div></td>
                      <td style={cellStyle}>{organization?.name || "Unknown organization"}</td>
                      <td style={cellStyle}><select aria-label={`Role for ${profile?.email || membership.user_id}`} style={{ ...fieldStyle, minWidth: 155 }} value={membership.role} disabled={busy} onChange={(event) => void updateMembership(membership.id, { role: event.target.value })}>{roles.map((role) => <option key={role.value} value={role.value}>{role.label}</option>)}</select></td>
                      <td style={cellStyle}><span style={{ color: membership.status === "active" ? "#78d9b2" : "#e5b978", background: membership.status === "active" ? "rgba(91,209,164,.08)" : "rgba(217,185,121,.08)", borderRadius: 99, padding: "5px 9px", fontSize: 10 }}>{membership.status}</span></td>
                      <td style={cellStyle}><button type="button" disabled={busy} onClick={() => void updateMembership(membership.id, { status: membership.status === "active" ? "suspended" : "active" })} style={{ ...subtleButtonStyle, color: membership.status === "active" ? "#fda4af" : "#78d9b2", borderColor: membership.status === "active" ? "rgba(248,113,113,.25)" : "rgba(91,209,164,.25)", opacity: busy ? .55 : 1 }}>{busy ? "Saving…" : membership.status === "active" ? "Suspend" : "Reactivate"}</button></td>
                    </tr>;
                  })}
                  {!loading && visibleMemberships.length === 0 && <tr><td style={{ ...cellStyle, color: "#8994a8", textAlign: "center" }} colSpan={5}>No memberships found for this filter.</td></tr>}
                  {loading && <tr><td style={{ ...cellStyle, color: "#8994a8", textAlign: "center" }} colSpan={5}>Loading organization data…</td></tr>}
                </tbody>
              </table>
            </div>
          </section>

          <div className="panel notice"><div className="notice-icon">⚑</div><div><strong>Protected administrative actions</strong><p>Only authenticated Platform Super Admins can use these endpoints. Membership assignment and updates execute through the existing database RPCs; duplicate memberships remain blocked, and database audit logging is preserved.</p></div></div>
          <div className="footer-note">AI MARKETING OS · ORGANIZATION MANAGEMENT · DEVELOPMENT</div>
        </div>
      </main>
    </div>
  );
}
