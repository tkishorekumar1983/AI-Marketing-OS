-- AI Marketing OS: organization suspension and access enforcement.
-- Apply ONLY to AI-Marketing-OS-Dev.

begin;

-- Membership access requires both an active membership and active organization.
create or replace function private.is_org_member(target_org uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.organization_memberships m
    join public.organizations o on o.id = m.organization_id
    where m.organization_id = target_org
      and m.user_id = (select auth.uid())
      and m.status = 'active'
      and o.status = 'active'
  );
$$;

create or replace function private.has_org_role(
  target_org uuid,
  allowed_roles text[]
)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.organization_memberships m
    join public.organizations o on o.id = m.organization_id
    where m.organization_id = target_org
      and m.user_id = (select auth.uid())
      and m.status = 'active'
      and o.status = 'active'
      and m.role = any(allowed_roles)
  );
$$;

revoke all on function private.is_org_member(uuid) from public, anon;
revoke all on function private.has_org_role(uuid, text[]) from public, anon;

grant usage on schema private to authenticated;
grant execute on function private.is_org_member(uuid) to authenticated;
grant execute on function private.has_org_role(uuid, text[]) to authenticated;

-- Change organization status and write its audit event atomically.
create or replace function public.admin_update_organization_status(
  p_actor_user_id uuid,
  p_organization_id uuid,
  p_status text
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_organization public.organizations%rowtype;
  v_action text;
begin
  if p_actor_user_id is null then
    raise exception 'Actor user ID is required.';
  end if;

  if not exists (
    select 1
    from public.profiles
    where id = p_actor_user_id
      and platform_role = 'platform_super_admin'
  ) then
    raise exception 'Platform Super Admin access required.';
  end if;

  if p_status not in ('active', 'suspended') then
    raise exception 'Invalid organization status.';
  end if;

  select *
  into v_organization
  from public.organizations
  where id = p_organization_id
  for update;

  if not found then
    raise exception 'Organization not found.';
  end if;

  if v_organization.status = p_status then
    return jsonb_build_object(
      'id', v_organization.id,
      'name', v_organization.name,
      'slug', v_organization.slug,
      'status', v_organization.status,
      'changed', false
    );
  end if;

  v_action := case
    when p_status = 'suspended' then 'organization.suspended'
    else 'organization.reactivated'
  end;

  update public.organizations
  set status = p_status,
      updated_at = now()
  where id = p_organization_id
  returning * into v_organization;

  insert into public.admin_audit_logs (
    actor_user_id,
    action,
    organization_id,
    details
  )
  values (
    p_actor_user_id,
    v_action,
    p_organization_id,
    jsonb_build_object(
      'previous_status',
      case when p_status = 'suspended' then 'active' else 'suspended' end,
      'new_status',
      p_status,
      'organization_name',
      v_organization.name
    )
  );

  return jsonb_build_object(
    'id', v_organization.id,
    'name', v_organization.name,
    'slug', v_organization.slug,
    'status', v_organization.status,
    'changed', true
  );
end;
$function$;

revoke all on function public.admin_update_organization_status(uuid, uuid, text)
  from public, anon, authenticated;

grant execute on function public.admin_update_organization_status(uuid, uuid, text)
  to service_role;

commit;
