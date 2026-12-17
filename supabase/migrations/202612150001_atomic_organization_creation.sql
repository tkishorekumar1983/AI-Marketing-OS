-- AI Marketing OS: Atomic organization creation and audit.
-- Apply only to AI-Marketing-OS-Dev.

begin;

create or replace function public.admin_create_organization(
  p_actor_user_id uuid,
  p_name text,
  p_slug text
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_organization_id uuid;
  v_name text;
  v_slug text;
  v_status text;
  v_created_at timestamptz;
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

  v_name := btrim(p_name);
  v_slug := btrim(p_slug);

  if v_name is null or char_length(v_name) < 2
     or char_length(v_name) > 120 then
    raise exception 'Organization name must contain 2-120 characters.';
  end if;

  if v_slug is null
     or v_slug !~ '^[a-z0-9]+(-[a-z0-9]+)*$'
     or char_length(v_slug) > 120 then
    raise exception 'Invalid organization slug.';
  end if;

  insert into public.organizations (
    name,
    slug,
    created_by
  )
  values (
    v_name,
    v_slug,
    p_actor_user_id
  )
  returning
    id,
    name,
    slug,
    status,
    created_at
  into
    v_organization_id,
    v_name,
    v_slug,
    v_status,
    v_created_at;

  insert into public.admin_audit_logs (
    actor_user_id,
    action,
    organization_id,
    details
  )
  values (
    p_actor_user_id,
    'organization.created',
    v_organization_id,
    jsonb_build_object('organization_name', v_name)
  );

  return jsonb_build_object(
    'id', v_organization_id,
    'name', v_name,
    'slug', v_slug,
    'status', v_status,
    'created_at', v_created_at
  );
end;
$function$;

revoke all on function public.admin_create_organization(uuid, text, text)
  from public, anon, authenticated;

grant execute on function public.admin_create_organization(uuid, text, text)
  to service_role;

commit;
