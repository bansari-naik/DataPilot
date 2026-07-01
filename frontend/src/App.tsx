import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import { Upload, Database, Circle } from "lucide-react";
import { motion } from "framer-motion";
import { UploadPage } from "@/pages/UploadPage";
import { DatasetsPage } from "@/pages/DatasetsPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { Logo } from "@/components/Logo";
import { cn } from "@/lib/utils";

function NavLink({ to, label, icon: Icon }: { to: string; label: string; icon: React.ComponentType<{ size?: number; className?: string }> }) {
  const location = useLocation();
  const isActive = location.pathname === to || (to !== "/" && location.pathname.startsWith(to));

  return (
    <Link
      to={to}
      className={cn(
        "relative flex items-center gap-2 px-4 py-2 text-[13px] font-medium rounded-lg transition-colors duration-200",
        isActive
          ? "text-zinc-900"
          : "text-zinc-500 hover:text-zinc-700",
      )}
      aria-current={isActive ? "page" : undefined}
    >
      {isActive && (
        <motion.span
          layoutId="nav-pill"
          className="absolute inset-0 rounded-lg bg-white shadow-[0_1px_3px_rgba(0,0,0,0.08),0_1px_2px_rgba(0,0,0,0.04)]"
          transition={{ type: "spring", stiffness: 380, damping: 30 }}
        />
      )}
      <Icon size={15} className="relative z-10" />
      <span className="relative z-10">{label}</span>
    </Link>
  );
}

function AppShell() {
  return (
    <div className="min-h-screen bg-zinc-50">
      {/* ─── Floating Glass Nav ────────────────────────── */}
      <div className="fixed top-4 left-0 right-0 z-50 flex justify-center px-4">
        <nav
          className="flex items-center justify-between w-full max-w-2xl px-2 py-1.5 rounded-2xl border border-white/60"
          style={{
            background: "rgba(255, 255, 255, 0.72)",
            backdropFilter: "blur(20px) saturate(180%)",
            WebkitBackdropFilter: "blur(20px) saturate(180%)",
            boxShadow: "0 4px 24px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
          }}
          aria-label="Main navigation"
        >
          {/* Left: Logo */}
          <Link
            to="/"
            className="flex items-center gap-2 pl-2 pr-4 no-underline"
            aria-label="DataPilot Home"
          >
            <Logo size="sm" showWordmark={true} />
          </Link>

          {/* Center: Nav Links */}
          <div className="flex items-center gap-0.5 p-0.5 rounded-xl bg-zinc-100/60">
            <NavLink to="/" label="Upload" icon={Upload} />
            <NavLink to="/datasets" label="Datasets" icon={Database} />
          </div>

          {/* Right: Status */}
          <div className="flex items-center gap-2 pr-2">
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 border border-emerald-200/60">
              <Circle size={6} className="fill-emerald-500 text-emerald-500" />
              <span className="text-[11px] font-medium text-emerald-700">Local</span>
            </div>
          </div>
        </nav>
      </div>

      {/* ─── Main Content ────────────────────────────── */}
      <main className="mx-auto px-4 pt-24 pb-12 max-w-6xl" role="main">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/datasets" element={<DatasetsPage />} />
          <Route path="/datasets/:id" element={<ProfilePage />} />
        </Routes>
      </main>
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  );
}

export default App;
