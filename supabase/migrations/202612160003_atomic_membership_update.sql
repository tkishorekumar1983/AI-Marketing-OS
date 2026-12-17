-- AI Marketing OS: serialize membership updates per organization.
-- Apply ONLY to AI-Marketing-OS-Dev after reviewing this migration.
-- Prevent concurrent updates from removing the last active Organization Admin.

begin;

create or replace function public.admin_update_membership(
  p_actor_user_id uuid,
  p_membership_id uuid,
  p_role text default null,
  p_status text default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_organization_id uuid;
  v_current record;
  v_role text;
  v_status text;
  v_result jsonb;
begin
  if p_actor_user_id is null or p_membership_id is null then
    raise exception 'Actor user ID and membership ID are required.';
  end if;

  if not exists (
    select 1
    from public.profiles
    where id = p_actor_user_id
      and platform_role = 'platform_super_admin'
  ) then
    raise exception 'Platform Super Admin access required.';
  end if;

  if p_role is null and p_status is null then
    raise exception 'No membership changes supplied.';
  end if;

  if p_role is not null and p_role not in
    ('org_admin', 'manager', 'member', 'viewer') then
    raise exception 'Invalid organization role.';
  end if;

  if p_status is not null and p_status not in
    ('active', 'suspended') then
    raise exception 'Invalid membership status.';
  end if;

  -- First identify the organization. The organization lock below
  -- serializes all membership changes within this organization.
  select m.organization_id
  into v_organization_id
  from public.organization_memberships m
  where m.id = p_membership_id;

  if not found then
    raise exception 'Membership not found.';
  end if;

  -- Lock the organization before locking or changing its membership.
  perform 1
  from public.organizations o
  where o.id = v_organization_id
  for update;

  if not found then
  raise exception 'Membership not found.'
    using errcode = 'P0002';
end if;

  -- Re-read and lock the membership after acquiring the organization lock.
  select m.id, m.user_id, m.organization_id, m.role, m.status
  into v_current
  from public.organization_memberships m
  where m.id = p_membership_id
    and m.organization_id = v_organization_id
  for update;

  if not found then
  raise exception 'Membership not found or organization changed.'
    using errcode = 'P0002';
end if;

  v_role := coalesce(p_role, v_current.role);
  v_status := coalesce(p_status, v_current.status);

  if v_current.user_id = p_actor_user_id
     and v_status = 'suspended'
     and v_current.status <> 'suspended' then
    raise exception 'You cannot suspend your own membership.';
  end if;

  -- Organization-level locking prevents concurrent membership updates
  -- from both passing this last-active-admin check.
  if v_current.status = 'active'
     and v_current.role = 'org_admin'
     and (v_role <> 'org_admin' or v_status <> 'active')
     and not exists (
       select 1
       from public.organization_memberships m
       where m.organization_id = v_current.organization_id
         and m.user_id <> v_current.user_id
         and m.role = 'org_admin'
         and m.status = 'active'
     ) then
    raise exception 'Cannot remove the last active Organization Admin.';
  end if;

  update public.organization_memberships
  set role = v_role,
      status = v_status,
      updated_at = now()
  where id = p_membership_id;

  select jsonb_build_object(
    'id', m.id,
    'user_id', m.user_id,
    'organization_id', m.organization_id,
    'role', m.role,
    'status', m.status,
    'created_at', m.created_at
  )
  into v_result
  from public.organization_memberships m
  where m.id = p_membership_id;

  insert into public.admin_audit_logs (
    actor_user_id,
    action,
    organization_id,
    target_user_id,
    details
  )
  values (
    p_actor_user_id,
    'user.membership_updated',
    v_current.organization_id,
    v_current.user_id,
    jsonb_build_object(
      'previous_role', v_current.role,
      'previous_status', v_current.status,
      'new_role', v_role,
      'new_status', v_status
    )
  );

  return v_result;
end;
$function$;

revoke all on function public.admin_update_membership(uuid, uuid, text, text)
  from public, anon, authenticated;

grant execute on function public.admin_update_membership(uuid, uuid, text, text)
  to service_role;

commit;
