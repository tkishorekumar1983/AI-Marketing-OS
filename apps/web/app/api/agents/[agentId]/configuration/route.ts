
import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const UUID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

const AGENT_ID_PATTERN = /^AG\d{3}$/i;

type RouteContext = {
  params: Promise<{ agentId: string }>;
};

export async function GET(
  request: NextRequest,
  context: RouteContext,
) {
  try {
    const { agentId } = await context.params;

    if (!AGENT_ID_PATTERN.test(agentId)) {
      return NextResponse.json(
        { error: "Invalid agent ID." },
        { status: 400 },
      );
    }

    const organizationId =
      request.nextUrl.searchParams.get("organization_id");

    if (!organizationId || !UUID_PATTERN.test(organizationId)) {
      return NextResponse.json(
        { error: "A valid organization_id is required." },
        { status: 400 },
      );
    }

    const backendUrl = process.env.FASTAPI_BACKEND_URL;

    if (!backendUrl) {
      return NextResponse.json(
        { error: "Backend service is not configured." },
        { status: 503 },
      );
    }

    const supabase = await createClient();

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

    const {
      data: { session },
      error: sessionError,
    } = await supabase.auth.getSession();

    if (sessionError || !session?.access_token) {
      return NextResponse.json(
        { error: "A valid user session is required." },
        { status: 401 },
      );
    }

    const url =
      `${backendUrl.replace(/\/+$/, "")}` +
      `/api/v1/agents/${encodeURIComponent(agentId)}/configuration` +
      `?organization_id=${encodeURIComponent(organizationId)}`;

    const response = await fetch(url, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${session.access_token}`,
        Accept: "application/json",
      },
      cache: "no-store",
      signal: AbortSignal.timeout(15000),
    });

    const result = await response.json().catch(() => null);

    if (!response.ok) {
      const status = [401, 403, 404, 422].includes(response.status)
        ? response.status
        : response.status === 503
          ? 503
          : 502;

      return NextResponse.json(
        {
          error:
            status === 401
              ? "Authentication failed."
              : status === 403
                ? "You do not have active access to this organization."
                : status === 404
                  ? "Agent not found."
                  : status === 422
                    ? "Agent configuration is invalid or unavailable."
                    : "Unable to retrieve agent configuration.",
        },
        { status },
      );
    }

    return NextResponse.json(result, {
      headers: {
        "Cache-Control": "private, no-store, max-age=0",
      },
    });
  } catch (error) {
    console.error(
      "Agent configuration proxy error:",
      error instanceof Error ? error.message : "Unknown error",
    );

    return NextResponse.json(
      { error: "Agent configuration service is temporarily unavailable." },
      { status: 503 },
    );
  }
}
