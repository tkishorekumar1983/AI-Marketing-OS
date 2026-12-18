
import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type MembershipRow = {
  organization_id: string;
  role: string;
  status: string;
  organizations:
    | { id: string; name: string; status: string }
    | { id: string; name: string; status: string }[]
    | null;
};

export async function GET() {
  try {
    const supabase = await createClient();

    // Verify the signed-in user using Supabase Auth.
    const {
      data: { user },
      error: authError,
    } = await supabase.auth.getUser();

    if (authError || !user) {
      return NextResponse.json(
        { error: "Authentication required." },
        { status: 401 },
      );
    }

    // Read only this user's memberships using their session and RLS.
    const { data, error } = await supabase
      .from("organization_memberships")
      .select(
        "organization_id, role, status, organizations!inner(id, name, status)",
      )
      .eq("user_id", user.id)
      .eq("status", "active")
      .eq("organizations.status", "active")
      .order("created_at", { ascending: true });

    if (error) {
      console.error("Organization lookup failed:", error.message);

      return NextResponse.json(
        { error: "Unable to load your organizations." },
        { status: 500 },
      );
    }

    const memberships = (data ?? []) as unknown as MembershipRow[];

    const organizations = memberships.flatMap((membership) => {
      const related = membership.organizations;
      const organization = Array.isArray(related) ? related[0] : related;

      if (
        !organization ||
        organization.status !== "active" ||
        membership.status !== "active"
      ) {
        return [];
      }

      return [
        {
          id: organization.id,
          name: organization.name,
          role: membership.role,
        },
      ];
    });

    return NextResponse.json(
      { organizations },
      {
        headers: {
          "Cache-Control": "private, no-store, max-age=0",
        },
      },
    );
  } catch (error) {
    console.error(
      "Organization API error:",
      error instanceof Error ? error.message : "Unknown error",
    );

    return NextResponse.json(
      { error: "Unable to load organizations." },
      { status: 500 },
    );
  }
}
