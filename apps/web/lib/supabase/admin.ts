import "server-only";

import { createClient as createSupabaseClient } from "@supabase/supabase-js";
import { NextResponse } from "next/server";
import { createClient as createSessionClient } from "@/lib/supabase/server";

export async function requirePlatformSuperAdmin() {
  const sessionClient = await createSessionClient();
  const { data: authData, error: authError } = await sessionClient.auth.getUser();

  if (authError || !authData.user) {
    return { response: NextResponse.json({ error: "Sign in is required." }, { status: 401 }) } as const;
  }

  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const serviceKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !serviceKey) {
    return { response: NextResponse.json({ error: "Server-side administration is not configured." }, { status: 503 }) } as const;
  }

  const admin = createSupabaseClient(url, serviceKey, {
    auth: { autoRefreshToken: false, persistSession: false },
  });

  const { data: profile, error: profileError } = await admin
    .from("profiles")
    .select("id, email, display_name, platform_role")
    .eq("id", authData.user.id)
    .maybeSingle();

  if (profileError) {
    return { response: NextResponse.json({ error: "Unable to verify administrator permissions." }, { status: 500 }) } as const;
  }
  if (profile?.platform_role !== "platform_super_admin") {
    return { response: NextResponse.json({ error: "Platform Super Admin access required." }, { status: 403 }) } as const;
  }

  return { admin, actor: authData.user, profile } as const;
}

export function safeDatabaseMessage(message: string) {
  if (/already has a membership|duplicate key|organization_memberships.*unique/i.test(message)) {
    return "This user already has a membership in the selected organization. Change the existing membership instead.";
  }
  if (/cannot remove the last active organization admin/i.test(message)) {
    return "This change would remove the organization's last active administrator.";
  }
  if (/you cannot suspend your own membership/i.test(message)) {
    return "You cannot suspend your own membership.";
  }
  if (/platform super admin access required/i.test(message)) {
    return "Platform Super Admin access required.";
  }
  if (/organization not found or is suspended/i.test(message)) {
    return "The selected organization is unavailable or suspended.";
  }
  if (/existing user profile not found/i.test(message)) {
    return "No registered account was found for that email address.";
  }
  if (/invalid organization role|invalid membership status/i.test(message)) {
    return "The selected role or membership status is not valid.";
  }
  return "The membership change was rejected. No changes were applied.";
}
