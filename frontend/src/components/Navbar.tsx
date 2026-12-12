import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { CalendarDays, LogOut, Menu, Shield, Ticket, User } from "lucide-react";

import { apiRequest } from "../lib/api";
import { Button } from "../components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "../components/ui/sheet";

type Profile = {
  id: number;
  name: string;
  email: string;
  role: string;
};

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  [
    "rounded-lg px-3 py-2 text-sm font-medium transition-colors",
    isActive
      ? "bg-primary/10 text-primary"
      : "text-muted-foreground hover:bg-muted hover:text-foreground",
  ].join(" ");

// Sentence case for display text: first letter capital, rest lowercase.
const sentence = (value: string) =>
  value.charAt(0).toUpperCase() + value.slice(1).toLowerCase();

export default function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();

  const [user, setUser] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    let active = true;
    setMobileOpen(false);

    const token = sessionStorage.getItem("access_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }

    setLoading(true);
    apiRequest<Profile>("/api/auth/me")
      .then((data) => {
        if (active) setUser(data);
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [location.pathname]);

  const isAdmin = user?.role?.toLowerCase() === "admin";

  const links = [
    { to: "/events", label: "Events" },
    ...(user ? [{ to: "/my-bookings", label: "My bookings" }] : []),
    ...(isAdmin ? [{ to: "/admin", label: "Admin dashboard" }] : []),
  ];

  function logout() {
    sessionStorage.removeItem("access_token");
    setUser(null);
    setMobileOpen(false);
    navigate("/login", { replace: true });
  }

  // Role badge: admin gets primary colour and shield, customer gets success colour and user icon.
  const RoleBadge = user ? (
    <span
      className={
        isAdmin
          ? "inline-flex items-center gap-1.5 rounded-full border border-primary/30 bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary"
          : "inline-flex items-center gap-1.5 rounded-full border border-success/30 bg-success/10 px-2.5 py-1 text-xs font-medium text-success"
      }
    >
      {isAdmin ? (
        <Shield className="size-3" aria-hidden="true" />
      ) : (
        <User className="size-3" aria-hidden="true" />
      )}
      {sentence(isAdmin ? "admin" : "customer")}
    </span>
  ) : null;

  return (
    <header className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur supports-backdrop-filter:bg-background/80">
      <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link
          to="/events"
          className="flex items-center gap-2 font-bold tracking-tight text-foreground"
        >
          <span className="flex size-9 items-center justify-center rounded-xl bg-primary text-primary-foreground">
            <Ticket className="size-5" aria-hidden="true" />
          </span>
          <span>EventHub</span>
        </Link>

        <nav aria-label="Main navigation" className="hidden items-center gap-1 md:flex">
          {links.map((item) => (
            <NavLink key={item.to} to={item.to} className={navLinkClass}>
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          {loading ? (
            <span className="text-xs text-muted-foreground">Checking account…</span>
          ) : user ? (
            <>
              <div className="mr-1 flex items-center gap-2">
                <span className="max-w-32 truncate text-sm font-medium text-foreground">
                  {user.name}
                </span>
                {RoleBadge}
              </div>
              <Button variant="outline" size="sm" onClick={logout}>
                <LogOut className="mr-2 size-4" aria-hidden="true" />
                Logout
              </Button>
            </>
          ) : (
            <>
              <Button asChild variant="ghost" size="sm">
                <Link to="/login">Login</Link>
              </Button>
              <Button asChild size="sm">
                <Link to="/register">Sign up</Link>
              </Button>
            </>
          )}
        </div>

        <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
          <SheetTrigger asChild>
            <Button
              variant="outline"
              size="icon"
              className="md:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="size-5" aria-hidden="true" />
            </Button>
          </SheetTrigger>

          <SheetContent side="right" className="w-[min(85vw,320px)] px-5">
            <SheetHeader>
              <SheetTitle className="flex items-center gap-2">
                <CalendarDays className="size-5 text-primary" aria-hidden="true" />
                EventHub
              </SheetTitle>
            </SheetHeader>

            <nav aria-label="Mobile navigation" className="mt-8 flex flex-col gap-2">
              {links.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={navLinkClass}
                  onClick={() => setMobileOpen(false)}
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>

            <div className="mt-6 border-t pt-5">
              {loading ? null : user ? (
                <>
                  <div className="mb-4 flex flex-wrap items-center gap-2">
                    <span className="flex items-center gap-1.5 text-sm font-medium text-foreground">
                      <User className="size-4 text-muted-foreground" aria-hidden="true" />
                      {user.name}
                    </span>
                    {RoleBadge}
                  </div>
                  <Button onClick={logout} variant="outline" className="w-full">
                    <LogOut className="mr-2 size-4" aria-hidden="true" />
                    Logout
                  </Button>
                </>
              ) : (
                <div className="flex flex-col gap-2">
                  <Button asChild variant="outline">
                    <Link to="/login" onClick={() => setMobileOpen(false)}>
                      Login
                    </Link>
                  </Button>
                  <Button asChild>
                    <Link to="/register" onClick={() => setMobileOpen(false)}>
                      Sign up
                    </Link>
                  </Button>
                </div>
              )}
            </div>
          </SheetContent>
        </Sheet>
      </div>
    </header>
  );
}