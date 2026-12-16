import { NextResponse } from "next/server";
import { requirePlatformSuperAdmin, safeDatabaseMessage } from "@/lib/supabase/admin";

export const runtime = "nodejs";

const allowedRoles = new Set(["org_admin", "manager", "member", "viewer"]);
const allowedStatuses = new Set(["active", "suspended"]);

export async function POST(request: Request) {
  const access = await requirePlatformSuperAdmin();
  if ("response" in access) return access.response;

  let body: { email?: unknown; organizationId?: unknown; role?: unknown };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
  const organizationId = typeof body.organizationId === "string" ? body.organizationId : "";
  const role = typeof body.role === "string" ? body.role : "";

  if (!email || email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return NextResponse.json({ error: "Enter a valid registered email address." }, { status: 400 });
  }
  if (!organizationId || !allowedRoles.has(role)) {
    return NextResponse.json({ error: "Choose an organization and a valid role." }, { status: 400 });
  }

  const { data: user, error: userError } = await access.admin
    .from("profiles")
    .select("id")
    .ilike("email", email)
    .maybeSingle();

  if (userError) {
    return NextResponse.json({ error: "Unable to look up the registered account." }, { status: 500 });
  }
  if (!user) {
    return NextResponse.json({ error: "No registered account was found for that email address. New-user invitations are not enabled." }, { status: 404 });
  }

  const { data: existing, error: existingError } = await access.admin
    .from("organization_memberships")
    .select("id, status, role")
    .eq("organization_id", organizationId)
    .eq("user_id", user.id)
    .maybeSingle();

  if (existingError) {
    return NextResponse.json({ error: "Unable to check existing organization membership." }, { status: 500 });
  }
  if (existing) {
    const detail = existing.status === "suspended"
      ? "This user already has a suspended membership. Use the existing membership controls to reactivate or update it."
      : "This user is already an active member of the selected organization. Use the existing membership controls to change their role.";
    return NextResponse.json({ error: detail, code: "MEMBERSHIP_EXISTS", membershipId: existing.id }, { status: 409 });
  }

  if (process.env.ADMIN_MEMBERSHIP_WRITES_ENABLED !== "true") {
    return NextResponse.json(
      { error: "Membership writes are disabled until the target database and environment are explicitly approved." },
      { status: 503 },
    );
  }

  const { data, error } = await access.admin.rpc("admin_assign_existing_user", {
    p_actor_user_id: access.actor.id,
    p_user_id: user.id,
    p_organization_id: organizationId,
    p_role: role,
  });

  if (error) {
    return NextResponse.json({ error: safeDatabaseMessage(error.message) }, { status: 400 });
  }

  return NextResponse.json({ success: true, membership: data });
}

export async function PATCH(request: Request) {
  const access = await requirePlatformSuperAdmin();
  if ("response" in access) return access.response;

  if (process.env.ADMIN_MEMBERSHIP_WRITES_ENABLED !== "true") {
    return NextResponse.json(
      { error: "Membership writes are disabled until the target database and environment are explicitly approved." },
      { status: 503 },
    );
  }

  let body: { membershipId?: unknown; role?: unknown; status?: unknown };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  const membershipId = typeof body.membershipId === "string" ? body.membershipId : "";
  const role = typeof body.role === "string" ? body.role : null;
  const status = typeof body.status === "string" ? body.status : null;

  if (!membershipId || (!role && !status)) {
    return NextResponse.json({ error: "A membership and at least one change are required." }, { status: 400 });
  }
  if (role !== null && !allowedRoles.has(role)) {
    return NextResponse.json({ error: "Choose a valid organization role." }, { status: 400 });
  }
  if (status !== null && !allowedStatuses.has(status)) {
    return NextResponse.json({ error: "Choose a valid membership status." }, { status: 400 });
  }

  const { data, error } = await access.admin.rpc("admin_update_membership", {
    p_actor_user_id: access.actor.id,
    p_membership_id: membershipId,
    p_role: role,
    p_status: status,
  });

  if (error) {
    return NextResponse.json({ error: safeDatabaseMessage(error.message) }, { status: 400 });
  }

  return NextResponse.json({ success: true, membership: data });
}
