-- Secure one-time Super Admin bootstrap.
-- Apply only to the dedicated AI-Marketing-OS-Dev Supabase project.
-- Existing Auth users are not promoted automatically.

create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create table if not exists private.platform_setup_state (
  id boolean primary key default true check (id = true),
  completed_at timestamptz,
  admin_user_id uuid references auth.users(id) on delete restrict
);

insert into private.platform_setup_state (id)
values (true)
on conflict (id) do nothing;

revoke all on private.platform_setup_state from public, anon, authenticated;

-- Enforce one platform Super Admin even if concurrent requests occur.
create unique index if not exists profiles_single_platform_super_admin_idx
  on public.profiles ((platform_role))
  where platform_role = 'platform_super_admin';

-- Auth creation never grants elevated privileges. All newly-created users start
-- as ordinary users; only the service-role-only bootstrap function can promote one.
create or replace function private.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, email, display_name, platform_role)
  values (
    new.id,
    lower(new.email),
    left(coalesce(new.raw_user_meta_data ->> 'full_name', ''), 120),
    'user'
  )
  on conflict (id) do nothing;

  return new;
end;
$$;

revoke all on function private.handle_new_auth_user() from public, anon, authenticated;

drop trigger if exists on_auth_user_created_ai_marketing_os on auth.users;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created_ai_marketing_os
  after insert on auth.users
  for each row execute function private.handle_new_auth_user();

create or replace function public.bootstrap_initial_super_admin(
  p_user_id uuid,
  p_email text,
  p_full_name text,
  p_organization_name text
)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  setup_completed timestamptz;
  org_name text;
  org_slug text;
  new_org_id uuid;
begin
  perform pg_advisory_xact_lock(hashtext('ai_marketing_os_initial_super_admin'));

  select s.completed_at
    into setup_completed
  from private.platform_setup_state s
  where s.id = true
  for update;

  if setup_completed is not null then
    raise exception 'Initial platform setup has already been completed.';
  end if;

  if exists (
    select 1 from public.profiles p
    where p.platform_role = 'platform_super_admin'
  ) then
    raise exception 'A platform Super Admin already exists.';
  end if;

  if not exists (select 1 from auth.users u where u.id = p_user_id) then
    raise exception 'The Auth user does not exist.';
  end if;

  insert into public.profiles (id, email, display_name, platform_role)
  values (
    p_user_id,
    lower(trim(p_email)),
    left(trim(coalesce(p_full_name, '')), 120),
    'platform_super_admin'
  )
  on conflict (id) do update
  set email = excluded.email,
      display_name = excluded.display_name,
      platform_role = 'platform_super_admin',
      updated_at = now();

  org_name := left(coalesce(nullif(trim(p_organization_name), ''), 'My Organization'), 120);
  if char_length(org_name) < 2 then
    org_name := 'My Organization';
  end if;

  org_slug := regexp_replace(lower(org_name), '[^a-z0-9]+', '-', 'g');
  org_slug := trim(both '-' from org_slug);
  if org_slug = '' then
    org_slug := 'my-organization';
  end if;
  org_slug := left(org_slug, 48) || '-' || left(replace(p_user_id::text, '-', ''), 8);

  insert into public.organizations (name, slug, created_by)
  values (org_name, org_slug, p_user_id)
  returning id into new_org_id;

  insert into public.organization_memberships (organization_id, user_id, role, status)
  values (new_org_id, p_user_id, 'org_admin', 'active');

  update private.platform_setup_state
  set completed_at = now(), admin_user_id = p_user_id
  where id = true;
end;
$$;

revoke all on function public.bootstrap_initial_super_admin(uuid, text, text, text)
  from public, anon, authenticated;
grant execute on function public.bootstrap_initial_super_admin(uuid, text, text, text)
  to service_role;

GRANT USAGE ON SCHEMA private TO authenticated;
