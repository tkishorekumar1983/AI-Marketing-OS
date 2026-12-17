-- Atomic assignment of an existing user to an active organization.
-- Apply ONLY to AI-Marketing-OS-Dev.

begin;

create or replace function public.admin_assign_existing_user(
  p_actor_user_id uuid,
  p_user_id uuid,
  p_organization_id uuid,
  p_role text
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_org public.organizations%rowtype;
  v_membership public.organization_memberships%rowtype;
begin
  if p_actor_user_id is null or p_user_id is null
     or p_organization_id is null then
    raise exception 'Actor, user and organization are required.';
  end if;

  if not exists (
    select 1
    from public.profiles
    where id = p_actor_user_id
      and platform_role = 'platform_super_admin'
  ) then
    raise exception 'Platform Super Admin access required.';
  end if;

  if p_role is null or p_role not in ('org_admin', 'manager', 'member', 'viewer') then
    raise exception 'Invalid organization role.';
  end if;

  -- Serialize assignments within this organization.
  select *
  into v_org
  from public.organizations
  where id = p_organization_id
  for update;

  if not found or v_org.status <> 'active' then
    raise exception 'Organization not found or is suspended.';
  end if;

  if not exists (
    select 1 from public.profiles where id = p_user_id
  ) then
    raise exception 'Existing user profile not found.';
  end if;

  if exists (
    select 1
    from public.organization_memberships
    where organization_id = p_organization_id
      and user_id = p_user_id
  ) then
    raise exception 'User already has a membership in this organization.';
  end if;

  insert into public.organization_memberships (
    organization_id,
    user_id,
    role,
    status,
    invited_by
  )
  values (
    p_organization_id,
    p_user_id,
    p_role,
    'active',
    p_actor_user_id
  )
  returning * into v_membership;

  insert into public.admin_audit_logs (
    actor_user_id,
    action,
    organization_id,
    target_user_id,
    details
  )
  values (
    p_actor_user_id,
    'user.assigned_to_organization',
    p_organization_id,
    p_user_id,
    jsonb_build_object(
      'role', p_role,
      'membership_status', 'active'
    )
  );

  return jsonb_build_object(
    'id', v_membership.id,
    'user_id', v_membership.user_id,
    'organization_id', v_membership.organization_id,
    'role', v_membership.role,
    'status', v_membership.status,
    'created_at', v_membership.created_at
  );
end;
$function$;

revoke all on function public.admin_assign_existing_user(uuid, uuid, uuid, text)
  from public, anon, authenticated;

grant execute on function public.admin_assign_existing_user(uuid, uuid, uuid, text)
  to service_role;

commit;
