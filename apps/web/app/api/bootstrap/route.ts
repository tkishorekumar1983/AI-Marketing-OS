import { NextResponse } from "next/server";
import { timingSafeEqual } from "node:crypto";
import { createClient } from "@supabase/supabase-js";

export const runtime = "nodejs";

function safeKeyMatch(provided: string, expected: string): boolean {
  const providedBuffer = Buffer.from(provided);
  const expectedBuffer = Buffer.from(expected);
  return providedBuffer.length === expectedBuffer.length &&
    timingSafeEqual(providedBuffer, expectedBuffer);
}

export async function POST(request: Request) {
  const expectedKey = process.env.INITIAL_SUPER_ADMIN_SETUP_KEY;
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const serviceRoleKey = process.env.SUPABASE_SERVICE_ROLE_KEY;

  if (!expectedKey || !supabaseUrl || !serviceRoleKey) {
    return NextResponse.json({ error: "Initial setup is not configured on the server." }, { status: 503 });
  }

  let body: {
    email?: unknown;
    password?: unknown;
    setupKey?: unknown;
    fullName?: unknown;
    organizationName?: unknown;
  };

  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  if (typeof body.setupKey !== "string" || !safeKeyMatch(body.setupKey, expectedKey)) {
    return NextResponse.json({ error: "Invalid setup key." }, { status: 403 });
  }

  const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
  const password = typeof body.password === "string" ? body.password : "";
  const fullName = typeof body.fullName === "string" ? body.fullName.trim().slice(0, 120) : "";
  const organizationName = typeof body.organizationName === "string"
    ? body.organizationName.trim().slice(0, 120)
    : "My Organization";

  if (!email || email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return NextResponse.json({ error: "Enter a valid email address." }, { status: 400 });
  }
  if (password.length < 12 || password.length > 128) {
    return NextResponse.json({ error: "Password must contain between 12 and 128 characters." }, { status: 400 });
  }
  if (fullName.length < 2) {
    return NextResponse.json({ error: "Enter a valid full name." }, { status: 400 });
  }
  if (organizationName.length < 2 || organizationName.length > 120) {
    return NextResponse.json({ error: "Enter a valid organization name." }, { status: 400 });
  }

  const admin = createClient(supabaseUrl, serviceRoleKey, {
    auth: { autoRefreshToken: false, persistSession: false },
  });

  const { data, error } = await admin.auth.admin.createUser({
    email,
    password,
    email_confirm: true,
    user_metadata: { full_name: fullName, organization_name: organizationName },
  });

  if (error || !data.user) {
    return NextResponse.json({ error: "Unable to create the initial account." }, { status: 400 });
  }

  const { error: bootstrapError } = await admin.rpc("bootstrap_initial_super_admin", {
    p_user_id: data.user.id,
    p_email: email,
    p_full_name: fullName,
    p_organization_name: organizationName,
  });

  if (bootstrapError) {
    const { error: cleanupError } = await admin.auth.admin.deleteUser(data.user.id);
    if (cleanupError) {
      return NextResponse.json({
        error: "Setup was not completed. The temporary Auth account could not be automatically removed. Check development Auth users before retrying.",
      }, { status: 500 });
    }
    return NextResponse.json({
      error: "Initial administrator setup was not completed. The temporary account was removed. Check setup status before retrying.",
    }, { status: 409 });
  }

  const { data: profile, error: profileError } = await admin
    .from("profiles")
    .select("platform_role")
    .eq("id", data.user.id)
    .maybeSingle();

  if (profileError || profile?.platform_role !== "platform_super_admin") {
    return NextResponse.json({
      error: "Administrator provisioning completed, but verification failed. Do not retry setup. Contact the administrator for manual review.",
    }, { status: 500 });
  }

  return NextResponse.json({
    success: true,
    message: "Super Admin created. You can now sign in.",
    email: data.user.email,
  });
}
