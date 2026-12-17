
-- AI Marketing OS: Super Admin user-management foundation.
-- Apply only to AI-Marketing-OS-Dev.
-- No production database changes.

begin;

-- Organization lifecycle.
alter table public.organizations
  add column if not exists status text not null default 'active'
  check (status in ('active', 'suspended'));

create index if not exists organizations_status_idx
  on public.organizations(status);

-- Track membership changes.
alter table public.organization_memberships
  add column if not exists updated_at timestamptz not null default now();

create index if not exists organization_memberships_status_idx
  on public.organization_memberships(status);

-- Administrative audit trail.
create table if not exists public.admin_audit_logs (
  id uuid primary key default gen_random_uuid(),
  actor_user_id uuid not null references auth.users(id) on delete restrict,
  action text not null,
  organization_id uuid references public.organizations(id) on delete set null,
  target_user_id uuid references auth.users(id) on delete set null,
  details jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists admin_audit_logs_created_at_idx
  on public.admin_audit_logs(created_at desc);

create index if not exists admin_audit_logs_actor_idx
  on public.admin_audit_logs(actor_user_id);

create index if not exists admin_audit_logs_org_idx
  on public.admin_audit_logs(organization_id);

alter table public.admin_audit_logs enable row level security;

-- Audit records cannot be read or modified directly by browser users.
revoke all on public.admin_audit_logs from public, anon, authenticated;
grant all on public.admin_audit_logs to service_role;

comment on table public.admin_audit_logs is
  'Server-written audit trail for Super Admin and organization administration actions.';

commit;
