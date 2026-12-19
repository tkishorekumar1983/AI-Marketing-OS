"use client";

import ProfileMenu from "../../components/profile-menu";
import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";

type Organization = {
  id: string;
  name: string;
  role: string;
};

type Agent = {
  id: string;
  department: string;
  name: string;
  version: string;
  status: string;
  execution_enabled: boolean;
  approval_required: boolean;
  implementation_status: string;
  autonomy: string;
  external_publishing: boolean;
  activation_allowed: boolean;
};

type AgentConfiguration = {
  description?: string;
  configuration?: {
    objectives?: string[];
    inputs?: string[];
    outputs?: string[];
    role?: string;
  };
  tenant_scope?: {
    required?: boolean;
    organization_isolation?: boolean;
  };
  human_approval?: {
    required_for?: string[];
  };
};

type AgentConfigurationResponse = {
  organization_id: string;
  agent: {
    id: string;
    name: string;
    department: string;
    version: string;
  };
  configuration: AgentConfiguration;
  governance: {
    status: string;
    implementation_status: string;
    autonomy: string;
    execution_enabled: boolean;
    activation_allowed: boolean;
    approval_required: boolean;
    external_publishing: boolean;
    tools_enabled: string[];
  };
  execution_allowed: boolean;
};


function displayValue(value?: string) {
  if (!value) return "Not specified";
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function AgentsPage() {

const [organizations, setOrganizations] = useState<Organization[]>([]);
const [selectedOrganization, setSelectedOrganization] = useState("");
const [agents, setAgents] = useState<Agent[]>([]);
const [loadingOrganizations, setLoadingOrganizations] = useState(true);
const [loadingAgents, setLoadingAgents] = useState(false);
const [error, setError] = useState("");
const departments = [...new Set(agents.map((agent) => agent.department))];
const [search, setSearch] = useState("");
const [department, setDepartment] = useState("All departments");
const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);
const detailsRef = useRef<HTMLElement | null>(null);
const [agentConfiguration, setAgentConfiguration] =
  useState<AgentConfigurationResponse | null>(null);
const [loadingConfiguration, setLoadingConfiguration] = useState(false);
const [configurationError, setConfigurationError] = useState("");



useEffect(() => {
  let active = true;

  async function loadOrganizations() {
    try {
      const response = await fetch("/api/organizations", {
        cache: "no-store",
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Unable to load organizations.");
      }

      if (!active) return;

      const available = (result.organizations ?? []) as Organization[];
      setOrganizations(available);

      // Automatically select only when there is exactly one organization.
      if (available.length === 1) {
        setSelectedOrganization(available[0].id);
      }

      if (available.length === 0) {
        setError("You do not have an active organization membership.");
      }
    } catch (err) {
      if (active) {
        setError(err instanceof Error ? err.message : "Unable to load organizations.");
      }
    } finally {
      if (active) setLoadingOrganizations(false);
    }
  }

  void loadOrganizations();

  return () => {
    active = false;
  };
}, []);

useEffect(() => {
  if (!selectedOrganization) {
    return;
  }

  const controller = new AbortController();

  async function loadAgents() {
    setLoadingAgents(true);
    setError("");

    try {
      const response = await fetch(
        `/api/agents?organization_id=${encodeURIComponent(selectedOrganization)}`,
        {
          cache: "no-store",
          signal: controller.signal,
        },
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Unable to load agents.");
      }

      if (result.organization_id !== selectedOrganization) {
        throw new Error("Organization context mismatch.");
      }

      if (!controller.signal.aborted) {
        setAgents(result.agents || []);
        setSelectedAgent(null);
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err instanceof Error ? err.message : "Unable to load agents.");
        setAgents([]);
        setSelectedAgent(null);
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoadingAgents(false);
      }
    }
  }

  void loadAgents();

  return () => {
    controller.abort();
  };
}, [selectedOrganization]);

useEffect(() => {
    if (selectedAgent) {
      detailsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [selectedAgent]);

const filteredAgents = useMemo(() => {
  return agents.filter((agent) => {
    const matchesDepartment =
      department === "All departments" || agent.department === department;

    const query = search.trim().toLowerCase();

    const matchesSearch =
      !query ||
      agent.name.toLowerCase().includes(query) ||
      agent.id.toLowerCase().includes(query) ||
      agent.department.toLowerCase().includes(query);

    return matchesDepartment && matchesSearch;
  });
}, [agents, search, department]);


useEffect(() => {
  if (!selectedAgent || !selectedOrganization) {
      return;
  }

  const controller = new AbortController();
  const agentId = selectedAgent.id;
  const organizationId = selectedOrganization;

  async function loadConfiguration() {
    setLoadingConfiguration(true);
    setAgentConfiguration(null);
    setConfigurationError("");

    try {
      const response = await fetch(
        `/api/agents/${encodeURIComponent(agentId)}/configuration?organization_id=${encodeURIComponent(organizationId)}`,
        {
          cache: "no-store",
          signal: controller.signal,
        },
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.error || "Unable to load agent configuration.",
        );
      }

      if (result.organization_id !== organizationId) {
        throw new Error("Organization context mismatch.");
      }

      if (!controller.signal.aborted) {
        setAgentConfiguration(result);
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        setConfigurationError(
          err instanceof Error
            ? err.message
            : "Unable to load agent configuration.",
        );
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoadingConfiguration(false);
      }
    }
  }

  void loadConfiguration();

  return () => controller.abort();
}, [selectedAgent, selectedOrganization]);

const activeCount = agents.filter((agent) => agent.execution_enabled).length;
const disabledCount = agents.length - activeCount;
const approvalCount = agents.filter((agent) => agent.approval_required).length;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">M</div>
          <div className="brand-copy">
            <div className="brand-name">MARKETING OS</div>
            <div className="brand-sub">INTELLIGENCE PLATFORM</div>
          </div>
        </div>

        <div>
          <div className="nav-label">WORKSPACE</div>
          <nav className="nav-list">
            <Link className="nav-item" href="/">
              <span className="nav-icon">â–¦</span>
              <span className="nav-text">Overview</span>
            </Link>
            <Link className="nav-item active" href="/agents">
              <span className="nav-icon">âœ³</span>
              <span className="nav-text">AI Agent Hub</span>
            </Link>
            <Link className="nav-item" href="/admin/organizations">
              <span className="nav-icon">â–¦</span>
              <span className="nav-text">Organizations & Users</span>
            </Link>
          </nav>
        </div>

        <div>
          <div className="nav-label">GOVERNANCE</div>
          <div className="sidebar-bottom">
            <strong>Governance is enabled</strong>
            <p>Agents remain disabled until individually implemented, validated, permissioned and approved.</p>
          </div>
        </div>
      </aside>

      <main className="main">
        <div className="content">
        <header className="topbar">
          <div className="crumb">
            Workspace / <span style={{ color: "#e7ebf5" }}>AI Agent Hub</span>
          </div>
          <div className="top-right">
  <span>Development workspace</span>
  <ProfileMenu />
  </div>
        </header>

        <div className="eyebrow">Agent management</div>

<div className="page-heading">
  <div>
    <h1>AI Agent Hub</h1>
    <p>
      Explore, organize and review your platform&apos;s {agents.length} registered marketing agents.
    </p>
  </div>

  <div className="status-pill">
    <span className="dot" />
    Safe mode Â· Execution disabled
  </div>
</div>

<section className="panel" style={{ marginTop: 16, padding: 18 }}>
  <label
    style={{
      display: "block",
      color: "#aab6c8",
      fontSize: 12,
      marginBottom: 8,
    }}
  >
    Active organization workspace
  </label>

  <select
    aria-label="Select organization"
    value={selectedOrganization}
    onChange={(event) => {
      setSelectedOrganization(event.target.value);
      setDepartment("All departments");
      setSearch("");
      setError("");
    }}
    disabled={loadingOrganizations || organizations.length === 0}
    style={selectStyle}
  >
    <option value="">
      {loadingOrganizations
        ? "Loading organizations..."
        : "Select an organization"}
    </option>

    {organizations.map((organization) => (
      <option key={organization.id} value={organization.id}>
        {organization.name} ({displayValue(organization.role)})
      </option>
    ))}
  </select>
</section>

{error && (
  <div
    role="alert"
    className="panel"
    style={{
      marginTop: 14,
      padding: 14,
      color: "#fda4af",
    }}
  >
    {error}
  </div>
)}

          <section className="stats">
            <div className="panel stat">
              <div className="stat-top">Registered agents</div>
              <div className="stat-value">{agents.length}</div>
              <div className="stat-foot">Across {departments.length} departments</div>
            </div>
            <div className="panel stat">
              <div className="stat-top">Active agents</div>
              <div className="stat-value">{activeCount}</div>
              <div className="stat-foot">Execution enabled</div>
            </div>
            <div className="panel stat">
              <div className="stat-top">Disabled agents</div>
              <div className="stat-value">{disabledCount}</div>
              <div className="stat-foot">Registered, not executable</div>
            </div>
            <div className="panel stat">
              <div className="stat-top">Approval required</div>
              <div className="stat-value">{approvalCount}</div>
              <div className="stat-foot">Governance requirement</div>
            </div>
          </section>

          <section className="panel" style={{ marginTop: 18, padding: 18 }}>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "center" }}>
              <input
                aria-label="Search agents"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search by agent name, ID or department..."
                style={inputStyle}
              />
              <select
                aria-label="Filter by department"
                value={department}
                onChange={(event) => setDepartment(event.target.value)}
                style={selectStyle}
              >
                <option>All departments</option>
                {departments.map((item) => <option key={item}>{item}</option>)}
              </select>
            </div>

            <div className="panel-head" style={{ paddingLeft: 0, paddingRight: 0 }}>
              <h2>Registered agents</h2>
              <span>Showing {filteredAgents.length} of {agents.length}</span>
            </div>

            {departments
              .filter((item) => department === "All departments" || department === item)
              .map((item) => {
                const group = filteredAgents.filter((agent) => agent.department === item);
                if (group.length === 0) return null;
                return (
                  <div key={item} style={{ marginBottom: 20 }}>
                    <div style={{ color: "#aab6ff", fontSize: 12, fontWeight: 700, margin: "15px 0 8px" }}>
                      {item}
                      <span style={{ color: "#8994a8", marginLeft: 8 }}>{group.length} agents</span>
                    </div>
                    <div className="agent-list">
                      {group.map((agent) => (
                        <button
                          type="button"
                          key={agent.id}
                          onClick={() => setSelectedAgent(selectedAgent?.id === agent.id ? null : agent)}
                          aria-expanded={selectedAgent?.id === agent.id}
                          style={{
                            ...agentButtonStyle,
                            outline: selectedAgent?.id === agent.id ? "1px solid #8585ff" : "none",
                            borderRadius: 8,
                            paddingLeft: 10,
                            paddingRight: 10,
                          }}
                        >
                          <div className="agent-left">
                            <div className="agent-symbol">âœ³</div>
                            <div style={{ textAlign: "left" }}>
                              <div className="agent-name">{agent.name}</div>
                              <div className="agent-dept">{agent.id} Â· Version {agent.version}</div>
                            </div>
                          </div>
                          <span className="agent-state">Registered Â· Disabled</span>
                        </button>
                      ))}
                    </div>
                  </div>
                );
              })}

            {loadingAgents ? (
  <p style={{ color: "#8994a8", padding: 20 }}>
    Loading agents...
  </p>
) : filteredAgents.length === 0 ? (
  <p style={{ color: "#8994a8", padding: 20 }}>
    No agents match your search.
  </p>
) : null}
          </section>

          {selectedAgent && (
            <section
              ref={detailsRef}
              className="panel"
              style={{ marginTop: 16, padding: 20, scrollMarginTop: 24 }}
            >
              <div className="panel-head" style={{ paddingLeft: 0, paddingRight: 0 }}>
                <h2>Agent details</h2>
                <button type="button" onClick={() => setSelectedAgent(null)} style={closeButtonStyle}>
                  Close
                </button>
              </div>

              <h3 style={{ marginTop: 20 }}>{selectedAgent.name}</h3>
              <p style={{ color: "#8994a8", fontSize: 12 }}>
                {selectedAgent.id} Â· {selectedAgent.department}
              </p>

              <div className="agent-row">
                <span>Registration status</span>
                <span className="agent-state">{displayValue(selectedAgent.status)}</span>
              </div>
              <div className="agent-row">
                <span>Implementation status</span>
                <span>{displayValue(selectedAgent.implementation_status)}</span>
              </div>
              <div className="agent-row">
                <span>Autonomy mode</span>
                <span>{displayValue(selectedAgent.autonomy)}</span>
              </div>
              <div className="agent-row">
                <span>Execution enabled</span>
                <strong style={{ color: selectedAgent.execution_enabled ? "#78d9b2" : "#e5b978" }}>
                  {selectedAgent.execution_enabled ? "Yes" : "No"}
                </strong>
              </div>
              <div className="agent-row">
                <span>Human approval required</span>
                <strong style={{ color: "#78d9b2" }}>{selectedAgent.approval_required ? "Yes" : "No"}</strong>
              </div>
              <div className="agent-row">
                <span>External publishing</span>
                <strong style={{ color: "#e5b978" }}>{selectedAgent.external_publishing ? "Enabled" : "Disabled"}</strong>
              </div>
              <div className="agent-row">
                <span>Version</span>
                <span>{selectedAgent.version}</span>
              </div>

<div style={{ marginTop: 24, borderTop: "1px solid rgba(148,163,184,.15)", paddingTop: 20 }}>
  <h3>Agent Configuration</h3>

  {loadingConfiguration && (
    <p style={{ color: "#aab6c8", padding: "14px 0" }}>
      Loading agent configuration...
    </p>
  )}

  {configurationError && (
    <p role="alert" style={{ color: "#fda4af", padding: "14px 0" }}>
      {configurationError}
    </p>
  )}

  {agentConfiguration && (
    <>
      <p style={{ color: "#aab6c8", margin: "12px 0 20px" }}>
        {agentConfiguration.configuration.description || "No description available."}
      </p>

      <div className="agent-row">
        <span>Execution permission</span>
        <strong style={{ color: "#e5b978" }}>
          {agentConfiguration.execution_allowed ? "Allowed" : "Disabled"}
        </strong>
      </div>

      <div className="agent-row">
        <span>Organization isolation</span>
        <strong>
          {agentConfiguration.configuration.tenant_scope?.organization_isolation
            ? "Enabled"
            : "Not specified"}
        </strong>
      </div>

      {[
        {
          title: "Objectives",
          items: agentConfiguration.configuration.configuration?.objectives,
        },
        {
          title: "Required Inputs",
          items: agentConfiguration.configuration.configuration?.inputs,
        },
        {
          title: "Expected Outputs",
          items: agentConfiguration.configuration.configuration?.outputs,
        },
        {
          title: "Human Approval Required For",
          items: agentConfiguration.configuration.human_approval?.required_for,
        },
      ].map((group) => (
        <div key={group.title} style={{ marginTop: 20 }}>
          <h4 style={{ color: "#aab6ff", marginBottom: 10 }}>
            {group.title}
          </h4>

          {group.items?.length ? (
            <ul style={{ paddingLeft: 22, color: "#cbd5e1", lineHeight: 1.9 }}>
              {group.items.map((item) => (
                <li key={item}>{displayValue(item)}</li>
              ))}
            </ul>
          ) : (
            <p style={{ color: "#8994a8" }}>Not configured</p>
          )}
        </div>
      ))}
    </>
  )}
</div>

            </section>
          )}

          <div className="panel notice">
            <div className="notice-icon">âš‘</div>
            <div>
              <strong>Safe mode â€” agent execution is not available</strong>
              <p>
                This page is a registry and review interface only. It does not activate agents, run workflows,
                publish campaigns, change advertising budgets or contact customers. Sensitive actions will require
                implemented permissions, validation and human approval.
              </p>
            </div>
          </div>

          <div className="footer-note">AI MARKETING OS Â· AGENT REGISTRY Â· DEVELOPMENT ONLY</div>
          </div>
      </main>
    </div>
  );
}

const inputStyle = {
  flex: "1 1 280px",
  minWidth: 0,
  background: "#090f1e",
  border: "1px solid rgba(148,163,184,.2)",
  borderRadius: 9,
  color: "#edf2ff",
  padding: "12px 14px",
  outline: "none",
};

const selectStyle = {
  flex: "0 1 250px",
  minWidth: 0,
  background: "#090f1e",
  border: "1px solid rgba(148,163,184,.2)",
  borderRadius: 9,
  color: "#edf2ff",
  padding: "12px 14px",
};

const agentButtonStyle = {
  width: "100%",
  display: "flex",
  alignItems: "center",
  justifyContent: "space-between",
  gap: 12,
  padding: "13px 0",
  background: "transparent",
  color: "inherit",
  border: 0,
  borderBottom: "1px solid rgba(148,163,184,.09)",
  cursor: "pointer",
  textAlign: "left" as const,
};

const closeButtonStyle = {
  background: "#182238",
  color: "#dce2ff",
  border: "1px solid rgba(148,163,184,.2)",
  borderRadius: 8,
  padding: "7px 12px",
  cursor: "pointer",
};
