import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  FileSearch,
  GitCompare,
  Globe,
  LayoutDashboard,
  LogOut,
  Menu,
  X,
  Clock,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import NotificationBell from '../notifications/NotificationBell';
import Button from '../common/Button';

export default function Navbar() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { to: '/', label: 'Explore', icon: Globe },
    { to: '/content', label: 'Content Intelligence', icon: FileSearch },
    { to: '/compare', label: 'Compare', icon: GitCompare },
    { to: '/monitoring', label: 'Monitoring', icon: Activity },
    ...(user ? [{ to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard }] : []),
  ];

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <header className="sticky top-0 z-40 border-b border-[#1E1E22] bg-[#09090B]/90 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <Link to="/" className="flex items-center gap-2.5 group shrink-0">
          <div className="w-8 h-8 rounded-[8px] bg-[#FF5500] flex items-center justify-center shadow-[0_2px_12px_rgba(255,85,0,0.25)]">
            <Clock className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold text-base tracking-tight text-white">
            Web<span className="text-[#FF5500]">Trace</span>
          </span>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active =
              item.to === '/'
                ? location.pathname === '/'
                : location.pathname.startsWith(item.to);
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-[8px] text-sm font-medium transition-colors ${active
                  ? 'bg-[rgba(255,85,0,0.12)] text-white border border-[rgba(255,85,0,0.3)]'
                  : 'text-[#A1A1AA] hover:text-white hover:bg-[#1A1A1E] border border-transparent'
                  }`}
              >
                <Icon className={`w-4 h-4 ${active ? 'text-[#FF5500]' : ''}`} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="hidden md:flex items-center gap-3">
          {user ? (
            <>
              <NotificationBell />
              <Link
                to="/dashboard/settings"
                className="flex items-center gap-2 px-3 py-1.5 rounded-[8px] bg-[#121215] border border-[#242429] hover:border-[#FF5500] text-xs text-white transition-colors"
              >
                <span className="w-2 h-2 rounded-full bg-[#FF5500]" />
                <span>{user.username}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                title="Sign out"
                className="p-2 rounded-[8px] text-[#A1A1AA] hover:text-white hover:bg-[#1A1A1E]"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </>
          ) : (
            <>
              <Link to="/login">
                <Button variant="ghost" size="sm">
                  Sign in
                </Button>
              </Link>
              <Link to="/register">
                <Button variant="primary" size="sm">
                  Get Started
                </Button>
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="md:hidden p-2 rounded-[8px] text-[#A1A1AA] hover:text-white hover:bg-[#1A1A1E]"
          onClick={() => setMobileOpen((v) => !v)}
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="md:hidden border-t border-[#1E1E22] bg-[#121215] px-4 py-3 space-y-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className="flex items-center gap-2 px-3 py-2 rounded-[8px] text-sm text-[#E4E4E7] hover:bg-[#1A1A1E]"
              >
                <Icon className="w-4 h-4 text-[#FF5500]" />
                {item.label}
              </Link>
            );
          })}
          <div className="pt-2 border-t border-[#242429] flex items-center gap-2">
            {user ? (
              <Button variant="secondary" size="sm" className="w-full" onClick={handleLogout}>
                Sign out ({user.username})
              </Button>
            ) : (
              <>
                <Link to="/login" className="flex-1" onClick={() => setMobileOpen(false)}>
                  <Button variant="secondary" size="sm" className="w-full">
                    Sign in
                  </Button>
                </Link>
                <Link to="/register" className="flex-1" onClick={() => setMobileOpen(false)}>
                  <Button variant="primary" size="sm" className="w-full">
                    Get Started
                  </Button>
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
