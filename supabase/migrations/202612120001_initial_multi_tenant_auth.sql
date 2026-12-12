-- AI Marketing OS: initial multi-tenant identity and access foundation.
-- Apply ONLY to the dedicated development Supabase project.
-- This migration does not create or modify any production project.

create extension if not exists pgcrypto;

create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create table if not exists public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(trim(name)) between 2 and 120),
  slug text not null unique check (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  created_by uuid not null references auth.users(id) on delete restrict,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text,
  display_name text not null default '' check (char_length(display_name) <= 120),
  avatar_url text,
  platform_role text not null default 'user'
    check (platform_role in ('platform_super_admin', 'user')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.organization_memberships (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (role in ('org_admin', 'manager', 'member', 'viewer')),
  status text not null default 'active' check (status in ('invited', 'active', 'suspended')),
  invited_by uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now(),
  unique (organization_id, user_id)
);

create index if not exists organization_memberships_user_org_idx
  on public.organization_memberships(user_id, organization_id);
create index if not exists organization_memberships_org_status_idx
  on public.organization_memberships(organization_id, status);

-- Membership helpers live in a non-exposed schema and use a fixed search_path.
create or replace function private.is_platform_super_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from public.profiles p
    where p.id = (select auth.uid())
      and p.platform_role = 'platform_super_admin'
  );
$$;

create or replace function private.is_org_member(target_org uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from public.organization_memberships m
    where m.organization_id = target_org
      and m.user_id = (select auth.uid())
      and m.status = 'active'
  );
$$;

create or replace function private.has_org_role(target_org uuid, allowed_roles text[])
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from public.organization_memberships m
    where m.organization_id = target_org
      and m.user_id = (select auth.uid())
      and m.status = 'active'
      and m.role = any(allowed_roles)
  );
$$;

revoke all on function private.is_platform_super_admin() from public;
revoke all on function private.is_org_member(uuid) from public;
revoke all on function private.has_org_role(uuid, text[]) from public;
grant usage on schema private to authenticated;
grant execute on function private.is_platform_super_admin() to authenticated;
grant execute on function private.is_org_member(uuid) to authenticated;
grant execute on function private.has_org_role(uuid, text[]) to authenticated;

-- The first auth user is promoted atomically. Public self-signup must remain disabled;
-- the one-time server-side bootstrap endpoint creates the first user using the admin API.
create or replace function private.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  is_first_admin boolean;
  org_name text;
  org_slug text;
  new_org_id uuid;
begin
  perform pg_advisory_xact_lock(hashtext('ai_marketing_os_first_super_admin'));

  insert into public.profiles (id, email, display_name, platform_role)
  values (
    new.id,
    new.email,
    coalesce(new.raw_user_meta_data ->> 'full_name', ''),
    case when not exists (
      select 1 from public.profiles p where p.platform_role = 'platform_super_admin'
    ) then 'platform_super_admin' else 'user' end
  )
  on conflict (id) do nothing;

  select (p.platform_role = 'platform_super_admin')
    into is_first_admin
  from public.profiles p
  where p.id = new.id;

  if is_first_admin then
    org_name := coalesce(nullif(trim(new.raw_user_meta_data ->> 'organization_name'), ''), 'My Organization');
    org_slug := lower(regexp_replace(org_name, '[^a-zA-Z0-9]+', '-', 'g'));
    org_slug := trim(both '-' from org_slug);
    if org_slug = '' then org_slug := 'my-organization'; end if;
    org_slug := left(org_slug, 48) || '-' || left(replace(new.id::text, '-', ''), 8);

    insert into public.organizations (name, slug, created_by)
    values (org_name, org_slug, new.id)
    returning id into new_org_id;

    insert into public.organization_memberships (organization_id, user_id, role, status)
    values (new_org_id, new.id, 'org_admin', 'active');
  end if;

  return new;
end;
$$;

drop trigger if exists on_auth_user_created_ai_marketing_os on auth.users;
create trigger on_auth_user_created_ai_marketing_os
  after insert on auth.users
  for each row execute function private.handle_new_auth_user();

-- Users may update only their own non-privileged profile fields.
alter table public.organizations enable row level security;
alter table public.profiles enable row level security;
alter table public.organization_memberships enable row level security;

revoke all on public.organizations from anon, authenticated;
revoke all on public.profiles from anon, authenticated;
revoke all on public.organization_memberships from anon, authenticated;

grant select on public.organizations to authenticated;
grant select on public.profiles to authenticated;
grant update (display_name, avatar_url) on public.profiles to authenticated;
grant select on public.organization_memberships to authenticated;

drop policy if exists "organizations_read_by_members_or_super_admin" on public.organizations;
create policy "organizations_read_by_members_or_super_admin"
on public.organizations for select to authenticated
using (
  (select private.is_platform_super_admin())
  or (select private.is_org_member(id))
);

drop policy if exists "profiles_read_self_or_same_org" on public.profiles;
create policy "profiles_read_self_or_same_org"
on public.profiles for select to authenticated
using (
  id = (select auth.uid())
  or (select private.is_platform_super_admin())
  or exists (
    select 1
    from public.organization_memberships mine
    join public.organization_memberships theirs
      on theirs.organization_id = mine.organization_id
    where mine.user_id = (select auth.uid())
      and mine.status = 'active'
      and theirs.user_id = profiles.id
      and theirs.status = 'active'
  )
);

drop policy if exists "profiles_update_self" on public.profiles;
create policy "profiles_update_self"
on public.profiles for update to authenticated
using (id = (select auth.uid()))
with check (id = (select auth.uid()));

drop policy if exists "memberships_read_self_or_super_admin_or_org_admin" on public.organization_memberships;
create policy "memberships_read_self_or_super_admin_or_org_admin"
on public.organization_memberships for select to authenticated
using (
  user_id = (select auth.uid())
  or (select private.is_platform_super_admin())
  or (select private.has_org_role(organization_id, array['org_admin']))
);

-- No client-side inserts, deletes, role changes, or organization creation yet.
-- Those operations will be implemented through audited server-side invitation/admin flows.
