import { NextResponse } from "next/server";
import { createClient } from "@supabase/supabase-js";

export const runtime = "nodejs";

export async function POST(request: Request) {
  const expectedKey = process.env.INITIAL_SUPER_ADMIN_SETUP_KEY;
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const serviceRoleKey = process.env.SUPABASE_SERVICE_ROLE_KEY;

  if (!expectedKey || !supabaseUrl || !serviceRoleKey) {
    return NextResponse.json({ error: "Initial setup is not configured on the server." }, { status: 503 });
  }

  let body: { email?: string; password?: string; setupKey?: string; fullName?: string; organizationName?: string };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  if (body.setupKey !== expectedKey) {
    return NextResponse.json({ error: "Invalid setup key." }, { status: 403 });
  }
  if (!body.email || !/^\S+@\S+\.\S+$/.test(body.email) || !body.password || body.password.length < 12) {
    return NextResponse.json({ error: "Enter a valid email and a password of at least 12 characters." }, { status: 400 });
  }

  const admin = createClient(supabaseUrl, serviceRoleKey, {
    auth: { autoRefreshToken: false, persistSession: false },
  });

  const { data: existingAdmin, error: lookupError } = await admin
    .from("profiles")
    .select("id")
    .eq("platform_role", "platform_super_admin")
    .limit(1);

  if (lookupError) {
    return NextResponse.json({ error: "Could not verify setup state. Apply the development database migration first." }, { status: 503 });
  }
  if (existingAdmin?.length) {
    return NextResponse.json({ error: "Initial administrator setup has already been completed." }, { status: 409 });
  }

  const { data, error } = await admin.auth.admin.createUser({
    email: body.email,
    password: body.password,
    email_confirm: true,
    user_metadata: {
      full_name: body.fullName?.slice(0, 120) ?? "",
      organization_name: body.organizationName?.slice(0, 120) ?? "My Organization",
    },
  });

  if (error || !data.user) {
    return NextResponse.json({ error: error?.message ?? "Unable to create the initial administrator." }, { status: 400 });
  }

  const { data: profile, error: profileError } = await admin
    .from("profiles")
    .select("platform_role")
    .eq("id", data.user.id)
    .maybeSingle();

  if (profileError || profile?.platform_role !== "platform_super_admin") {
    await admin.auth.admin.deleteUser(data.user.id);
    return NextResponse.json({ error: "Initial administrator could not be safely provisioned. No account was retained." }, { status: 409 });
  }

  return NextResponse.json({ success: true, message: "Super Admin created. You can now sign in.", email: data.user.email });
}
