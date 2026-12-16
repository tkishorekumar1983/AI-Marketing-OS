
-- AI Marketing OS: correct same-organization profile visibility.
-- Apply only to AI-Marketing-OS-Dev.

begin;

create or replace function private.shares_active_org(target_user uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.organization_memberships target_membership
    where target_membership.user_id = target_user
      and target_membership.status = 'active'
      and exists (
        select 1
        from public.organization_memberships current_membership
        where current_membership.user_id = (select auth.uid())
          and current_membership.status = 'active'
          and current_membership.organization_id =
              target_membership.organization_id
      )
  );
$$;

revoke all on function private.shares_active_org(uuid)
from public, anon;

grant usage on schema private to authenticated;

grant execute on function private.shares_active_org(uuid)
to authenticated;

drop policy if exists "profiles_read_self_or_same_org"
on public.profiles;

create policy "profiles_read_self_or_same_org"
on public.profiles
for select
to authenticated
using (
  id = (select auth.uid())
  or (select private.is_platform_super_admin())
  or (select private.shares_active_org(id))
);

commit;
