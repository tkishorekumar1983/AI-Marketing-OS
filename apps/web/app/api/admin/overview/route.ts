import { NextResponse } from "next/server";
import { requirePlatformSuperAdmin } from "@/lib/supabase/admin";

export const runtime = "nodejs";

export async function GET() {
  const access = await requirePlatformSuperAdmin();
  if ("response" in access) return access.response;

  const { data: organizations, error: organizationsError } = await access.admin
    .from("organizations")
    .select("id, name, status, created_at")
    .order("created_at", { ascending: true });

  if (organizationsError) {
    return NextResponse.json({ error: "Unable to load organizations." }, { status: 500 });
  }

  const { data: memberships, error: membershipsError } = await access.admin
    .from("organization_memberships")
    .select("id, user_id, organization_id, role, status, created_at")
    .order("created_at", { ascending: false });

  if (membershipsError) {
    return NextResponse.json({ error: "Unable to load organization memberships." }, { status: 500 });
  }

  const { data: profiles, error: profilesError } = await access.admin
    .from("profiles")
    .select("id, email, display_name")
    .order("email", { ascending: true });

  if (profilesError) {
    return NextResponse.json({ error: "Unable to load registered users." }, { status: 500 });
  }

  return NextResponse.json({
    organizations: organizations ?? [],
    memberships: memberships ?? [],
    profiles: profiles ?? [],
  });
}
