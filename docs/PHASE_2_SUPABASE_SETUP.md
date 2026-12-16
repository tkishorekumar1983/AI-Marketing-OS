# Phase 2 — Supabase development authentication

## Scope and environment boundary
Apply this phase only to the dedicated development Supabase project:
- Project ref: `lrfqziekydbrxaresrdg`
- Project URL: `https://lrfqziekydbrxaresrdg.supabase.co`

Do not use the production project or production credentials. The migration is committed but has NOT been run.

## What this migration creates
- `organizations`: tenant/workspace records.
- `profiles`: user profile and platform role.
- `organization_memberships`: organization-scoped roles.
- Private authorization helpers and row-level security policies.
- A database trigger that atomically grants the first Auth user the `platform_super_admin` role and creates their first organization with `org_admin` membership. Later Auth users do not become Super Admin and receive no organization membership automatically.

## Important first-account protection
Keep public sign-ups disabled in Supabase Authentication settings. The initial administrator is created only through the server-side one-time setup endpoint, which requires:
- `SUPABASE_SERVICE_ROLE_KEY` (server-only; never prefix with `NEXT_PUBLIC_`).
- `INITIAL_SUPER_ADMIN_SETUP_KEY` (a long, random one-time secret; never commit it).
- Development Supabase URL and publishable key.

The API checks that no Super Admin exists, creates the user through the Auth Admin API, verifies that the database trigger assigned the Super Admin role, and deletes the account if that verification fails. The database trigger uses an advisory transaction lock so concurrent Auth user creation cannot promote multiple users.

## Apply the migration
1. Open the development Supabase project only.
2. Open SQL Editor.
3. Open `supabase/migrations/202612120001_initial_multi_tenant_auth.sql` in GitHub.
4. Copy the complete SQL and run it once in the development project.
5. Do not run it in the production project.

## Configure Vercel (Development Preview scope)
Add these environment variables to Preview only while testing:
- `NEXT_PUBLIC_SUPABASE_URL` = development project URL.
- `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` = development project's publishable key.
- `SUPABASE_SERVICE_ROLE_KEY` = development project's service_role key; server-only.
- `INITIAL_SUPER_ADMIN_SETUP_KEY` = a long random one-time secret.

Do not add these development values to Production environment variables. Keep Production variables empty until a separately approved production setup.

## Initialize the first administrator
1. Deploy a Preview build with the Preview environment variables.
2. Open `/setup` on the Preview URL.
3. Enter the administrator's name, first organization name, email, a strong password (12+ characters), and the one-time setup key.
4. After successful initialization, sign in at `/login`.
5. Remove `INITIAL_SUPER_ADMIN_SETUP_KEY` from Vercel Preview variables immediately after successful setup and redeploy Preview.
6. Keep public sign-ups disabled. Future users must be provisioned through audited invitations.

## Current limitations
- Organization invitations and member management UI are not implemented yet.
- The dashboard remains a static overview until the next integration step.
- RLS is enabled on the initial identity tables; this is a foundation, not a completed security audit. Add automated allow/deny RLS tests before production use.
- No SQL has been executed and no Supabase project has been changed by this commit.

## Super Admin organization management API (development Preview only)

The development branch now includes an initial Organization & User Management screen at `/admin/organizations`.
Its server-side API requires `SUPABASE_SERVICE_ROLE_KEY` in the Vercel Preview environment only. The key must remain server-only and must never use a `NEXT_PUBLIC_` prefix.

The API authenticates the request using the Supabase SSR session, verifies that the signed-in profile has `platform_super_admin`, and only then uses the server-side service client to read organization data or call the existing `admin_assign_existing_user` and `admin_update_membership` RPCs. Duplicate memberships remain rejected; existing memberships must be updated through the protected update operation.

Do not deploy this module against Production or add the development service-role key to Vercel Production variables. Before enabling the screen in a shared database environment, verify the RPC definitions, execute grants, audit-log table, and actual schema against a dedicated development database. The current production database must not be used for untested changes.

Membership mutations are additionally disabled by default. Set `ADMIN_MEMBERSHIP_WRITES_ENABLED=true` only after the target database is confirmed to be a safe development environment and write testing is explicitly approved. Keep it `false` for shared/production databases. Duplicate-membership checks remain read-only and can still return a specific conflict message while writes are disabled.
