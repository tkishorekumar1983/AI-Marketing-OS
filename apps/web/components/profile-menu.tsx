
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";

type Profile = {
  display_name: string;
  platform_role: string;
};

export default function ProfileMenu() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [name, setName] = useState("Loading...");
  const [role, setRole] = useState("Loading...");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let mounted = true;

    async function loadProfile() {
      try {
        const supabase = createClient();
        const { data, error } = await supabase.auth.getUser();

        if (error || !data.user) {
          router.replace("/login");
          return;
        }

        const user = data.user;

        const { data: profile } = await supabase
          .from("profiles")
          .select("display_name, platform_role")
          .eq("id", user.id)
          .maybeSingle<Profile>();

        if (!mounted) return;

        setEmail(user.email ?? "");
        setName(
          profile?.display_name ||
          user.user_metadata?.full_name ||
          user.email?.split("@")[0] ||
          "User"
        );
        setRole(profile?.platform_role || "Role unavailable");
      } catch {
        if (mounted) {
          setName("Account");
          setRole("Profile unavailable");
          setMessage("Unable to load account details.");
        }
      }
    }

    loadProfile();

    return () => {
      mounted = false;
    };
  }, [router]);

  async function handleSignOut() {
    setBusy(true);
    setMessage("");

    try {
      const supabase = createClient();
      const { error } = await supabase.auth.signOut();

      if (error) throw error;

      window.location.assign("/login");
    } catch {
      setMessage("Sign out failed. Please try again.");
      setBusy(false);
    }
  }

  const formattedRole = role
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

  const initials = name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase() || "AI";

  return (
    <div style={{ position: "relative" }}>
      <button
        type="button"
        className="avatar"
        aria-label="Open account menu"
        aria-haspopup="true"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
        style={{ cursor: "pointer" }}
      >
        {initials}
      </button>

      {open && (
        <div
          role="menu"
          style={{
            position: "absolute",
            top: "calc(100% + 12px)",
            right: 0,
            width: 270,
            zIndex: 1000,
            padding: 16,
            borderRadius: 12,
            background: "#111a2d",
            border: "1px solid rgba(148,163,184,.22)",
            boxShadow: "0 16px 40px rgba(0,0,0,.4)",
            color: "#edf2ff",
          }}
        >
          <div style={{ fontSize: 11, color: "#8994a8", marginBottom: 8 }}>
            SIGNED-IN ACCOUNT
          </div>

          <div style={{ fontSize: 14, fontWeight: 700, overflowWrap: "anywhere" }}>
            {name}
          </div>

          <div style={{ fontSize: 12, color: "#aab6c8", marginTop: 5, overflowWrap: "anywhere" }}>
            {email || "Email unavailable"}
          </div>

          <div
            style={{
              marginTop: 12,
              padding: "8px 10px",
              borderRadius: 7,
              background: "rgba(99,102,241,.12)",
              color: "#b9baff",
              fontSize: 12,
            }}
          >
            Role: {formattedRole}
          </div>

          {message && (
            <p role="alert" style={{ color: "#fda4af", fontSize: 12, marginTop: 10 }}>
              {message}
            </p>
          )}

          <button
            type="button"
            role="menuitem"
            onClick={handleSignOut}
            disabled={busy}
            style={{
              width: "100%",
              marginTop: 14,
              padding: "10px 12px",
              borderRadius: 8,
              border: "1px solid rgba(248,113,113,.3)",
              background: "rgba(248,113,113,.1)",
              color: "#fda4af",
              fontSize: 13,
              fontWeight: 600,
              cursor: busy ? "not-allowed" : "pointer",
              opacity: busy ? 0.6 : 1,
            }}
          >
            {busy ? "Signing out..." : "Sign out"}
          </button>
        </div>
      )}
    </div>
  );
}
