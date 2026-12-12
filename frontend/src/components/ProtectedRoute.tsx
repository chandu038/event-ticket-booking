import { useEffect, useState, type ReactNode } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { ShieldAlert } from "lucide-react";

import { apiRequest } from "../lib/api";
import { Button } from "../components/ui/button";

type UserProfile = {
  id: number;
  name: string;
  email: string;
  role: string;
};

type Props = {
  children: ReactNode;
  adminOnly?: boolean;
};

export default function ProtectedRoute({ children, adminOnly = false }: Props) {
  const location = useLocation();

  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function verifyAccess() {
      setLoading(true);

      if (!sessionStorage.getItem("access_token")) {
        if (active) {
          setUser(null);
          setLoading(false);
        }
        return;
      }

      try {
        const profile = await apiRequest<UserProfile>("/api/auth/me");
        if (active) setUser(profile);
      } catch {
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }

    verifyAccess();

    return () => {
      active = false;
    };
  }, [location.pathname]);

  if (loading) {
    return (
      <div
        role="status"
        className="flex items-center justify-center rounded-xl border bg-card p-10 text-sm text-muted-foreground"
      >
        Verifying access…
      </div>
    );
  }

  if (!user) {
    return (
      <Navigate to="/login" replace state={{ from: location.pathname }} />
    );
  }

  if (adminOnly && user.role?.toLowerCase() !== "admin") {
    return (
      <div className="mx-auto max-w-md rounded-2xl border bg-card p-8 text-center shadow-sm">
        <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-destructive/10 text-destructive">
          <ShieldAlert className="size-6" aria-hidden="true" />
        </div>
        <h1 className="mt-4 text-2xl font-semibold tracking-tight text-foreground">
          Access denied
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          This page is available only to administrators.
        </p>
        <Button asChild className="mt-6">
          <Link to="/events">Back to events</Link>
        </Button>
      </div>
    );
  }

  return <>{children}</>;
}