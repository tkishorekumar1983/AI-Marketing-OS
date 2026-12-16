import ProfileMenu from "../components/profile-menu";
const metrics = [
  { label: "Registered AI agents", value: "44", foot: "Across 8 operating teams", icon: "✳" },
  { label: "Active workflows", value: "00", foot: "Execution is disabled by default", icon: "⌘" },
  { label: "Pending approvals", value: "00", foot: "No external actions authorized", icon: "◷" },
  { label: "Connected workspaces", value: "00", foot: "Tenant setup not started", icon: "▦" },
];

const teams = [
  ["✧", "Management & Strategy", "4 registered agents"],
  ["⌕", "Research & Intelligence", "5 registered agents"],
  ["▧", "Content & Creative", "10 registered agents"],
  ["↗", "Advertising", "7 registered agents"],
  ["◎", "Social Operations", "5 registered agents"],
  ["◈", "Lead & CRM", "6 registered agents"],
  ["◉", "Voice & Sales", "4 registered agents"],
  ["▤", "Analytics & Reporting", "3 registered agents"],
];

export default function Home() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">M</div><div className="brand-copy"><div className="brand-name">MARKETING OS</div><div className="brand-sub">INTELLIGENCE PLATFORM</div></div></div>
        <div>
          <div className="nav-label">WORKSPACE</div>
          <nav className="nav-list">
            <a className="nav-item active" href="#"><span className="nav-icon">▦</span><span className="nav-text">Overview</span></a>
            <a className="nav-item" href="/agents"><span className="nav-icon">✳</span><span className="nav-text">AI Agent Hub</span></a>
            <a className="nav-item" href="/admin/organizations"><span className="nav-icon">▦</span><span className="nav-text">Organizations & Users</span></a>
            <a className="nav-item" href="#"><span className="nav-icon">◫</span><span className="nav-text">Campaigns</span></a>
            <a className="nav-item" href="#"><span className="nav-icon">▤</span><span className="nav-text">Content Studio</span></a>
            <a className="nav-item" href="#"><span className="nav-icon">◈</span><span className="nav-text">Leads & CRM</span></a>
            <a className="nav-item" href="#"><span className="nav-icon">⌁</span><span className="nav-text">Automation</span></a>
          </nav>
        </div>
        <div>
          <div className="nav-label">GOVERNANCE</div>
          <nav className="nav-list">
            <a className="nav-item" href="#"><span className="nav-icon">◷</span><span className="nav-text">Approvals</span></a>
            <a className="nav-item" href="#"><span className="nav-icon">⛨</span><span className="nav-text">Audit & Activity</span></a>
            <a className="nav-item" href="#"><span className="nav-icon">⚙</span><span className="nav-text">Settings</span></a>
          </nav>
        </div>
        <div className="sidebar-bottom"><strong>Governance is enabled</strong><p>Agents are registered but cannot execute external actions until individually configured and approved.</p></div>
      </aside>
      <main className="main">
        <header className="topbar">
  <div className="crumb">
    Workspace&nbsp; / &nbsp;
    <span style={{ color: "#e7ebf5" }}>Overview</span>
  </div>
  <div className="top-right">
    <span>Development workspace</span>
    <ProfileMenu />
  </div>
</header>
        <div className="content">
          <div className="eyebrow">Command center</div>
          <div className="page-heading"><div><h1>Marketing intelligence, unified.</h1><p>Your AI operations overview. Connect a workspace to begin configuring your marketing teams.</p></div><div className="status-pill"><span className="dot"/> Governance controls on</div></div>
          <section className="stats">
            {metrics.map((item) => <div className="panel stat" key={item.label}><div className="stat-top"><span>{item.label}</span><span>{item.icon}</span></div><div className="stat-value">{item.value}</div><div className="stat-foot">{item.foot}</div></div>)}
          </section>
          <section className="section-grid">
            <div className="panel">
              <div className="panel-head"><h2>AI agent departments</h2><span>44 agents · 8 departments</span></div>
              <div className="agent-list">{teams.map(([icon,name,count]) => <div className="agent-row" key={name}><div className="agent-left"><div className="agent-symbol">{icon}</div><div><div className="agent-name">{name}</div><div className="agent-dept">{count}</div></div></div><span className="agent-state">Registered · Disabled</span></div>)}</div>
            </div>
            <div className="panel">
              <div className="panel-head"><h2>System activity</h2><span>Initial setup</span></div>
              <div className="activity">
                <div className="activity-item"><span className="activity-mark"/><div><strong>44-agent registry prepared</strong><p>All agents are registered in a disabled state.</p></div></div>
                <div className="activity-item"><span className="activity-mark"/><div><strong>Governance model defined</strong><p>Human approval is required for sensitive external actions.</p></div></div>
                <div className="activity-item"><span className="activity-mark"/><div><strong>Application foundation started</strong><p>Web workspace scaffold is being established.</p></div></div>
                <div className="activity-item"><span className="activity-mark"/><div><strong>Development environment pending</strong><p>Supabase development credentials have not been connected.</p></div></div>
              </div>
            </div>
          </section>
          <div className="panel notice"><div className="notice-icon">⚑</div><div><strong>Safe mode — no external execution</strong><p>Campaign publishing, advertising spend changes, bulk messaging, outbound voice, and other sensitive actions remain blocked until tenant permissions, provider integrations, validations, and payload-bound human approvals are implemented.</p></div></div>
          <div className="footer-note">AI MARKETING OS · FOUNDATION BUILD · DEVELOPMENT ONLY</div>
        </div>
      </main>
    </div>
  );
}
