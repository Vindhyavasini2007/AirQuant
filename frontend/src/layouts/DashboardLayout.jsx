import { useEffect, useRef, useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  Check,
  ChevronDown,
  Clock,
  Compass,
  Info,
  LayoutDashboard,
  MapPin,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  Sun,
  Target,
  TrendingUp,
  Wind,
  X,
} from 'lucide-react';
import { GHAZIABAD_AREAS, useLocationContext } from '../context/LocationContext';
import { useTheme } from '../context/ThemeContext';
import { formatUtcTimestamp } from '../utils/aqiHelpers';

const NAV_ITEMS = [
  {
    to: '/',
    label: 'Dashboard',
    icon: LayoutDashboard,
    iconColor: 'text-blue-400',
    inactiveBg: 'bg-blue-500/5 hover:bg-blue-500/15',
    activeBg: 'bg-blue-500/20 text-white ring-1 ring-blue-400/40',
    dotColor: 'bg-blue-400',
  },
  {
    to: '/live-aqi',
    label: 'Live AQI',
    icon: Activity,
    iconColor: 'text-cyan-400',
    inactiveBg: 'bg-cyan-500/5 hover:bg-cyan-500/15',
    activeBg: 'bg-cyan-500/20 text-white ring-1 ring-cyan-400/40',
    dotColor: 'bg-cyan-400',
  },
  {
    to: '/forecast',
    label: 'Forecast',
    icon: TrendingUp,
    iconColor: 'text-purple-400',
    inactiveBg: 'bg-purple-500/5 hover:bg-purple-500/15',
    activeBg: 'bg-purple-500/20 text-white ring-1 ring-purple-400/40',
    dotColor: 'bg-purple-400',
  },
  {
    to: '/accuracy',
    label: 'Accuracy',
    icon: Target,
    iconColor: 'text-emerald-400',
    inactiveBg: 'bg-emerald-500/5 hover:bg-emerald-500/15',
    activeBg: 'bg-emerald-500/20 text-white ring-1 ring-emerald-400/40',
    dotColor: 'bg-emerald-400',
  },
  {
    to: '/history',
    label: 'History',
    icon: Clock,
    iconColor: 'text-teal-400',
    inactiveBg: 'bg-teal-500/5 hover:bg-teal-500/15',
    activeBg: 'bg-teal-500/20 text-white ring-1 ring-teal-400/40',
    dotColor: 'bg-teal-400',
  },
  {
    to: '/map',
    label: 'Map',
    icon: Compass,
    iconColor: 'text-orange-400',
    inactiveBg: 'bg-orange-500/5 hover:bg-orange-500/15',
    activeBg: 'bg-orange-500/20 text-white ring-1 ring-orange-400/40',
    dotColor: 'bg-orange-400',
  },
  {
    to: '/about',
    label: 'About',
    icon: Info,
    iconColor: 'text-pink-400',
    inactiveBg: 'bg-pink-500/5 hover:bg-pink-500/15',
    activeBg: 'bg-pink-500/20 text-white ring-1 ring-pink-400/40',
    dotColor: 'bg-pink-400',
  },
];

export default function DashboardLayout({
  title,
  lastUpdated,
  onRefresh,
  loading,
  children,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [locationOpen, setLocationOpen] = useState(false);
  const locationMenuRef = useRef(null);
  const { isDark, toggleTheme } = useTheme();
  const { selectedArea, setSelectedArea } = useLocationContext();

  useEffect(() => {
    if (!locationOpen) return;
    const handlePointerDown = (e) => {
      if (locationMenuRef.current && !locationMenuRef.current.contains(e.target)) {
        setLocationOpen(false);
      }
    };
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setLocationOpen(false);
      }
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [locationOpen]);

  const renderSidebarContent = (isMobile = false) => {
    const isCollapsed = !isMobile && collapsed;
    return (
      <div className="flex h-full flex-col justify-between p-4">
        <div>
          <div
            className={`mb-8 flex items-center ${
              isCollapsed ? 'flex-col gap-3' : 'justify-between px-2'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-500 text-white shadow-sm">
                <Wind className="h-5 w-5" />
              </div>
              {!isCollapsed && (
                <div>
                  <p className="text-base font-bold tracking-tight text-white">AirQuant</p>
                  <p className="text-[11px] font-medium text-slate-400">Ghaziabad Analytics</p>
                </div>
              )}
            </div>

            {!isMobile && (
              <button
                type="button"
                onClick={() => setCollapsed((prev) => !prev)}
                className="hidden rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-slate-800 hover:text-white lg:inline-flex"
                aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              >
                {isCollapsed ? (
                  <PanelLeftOpen className="h-5 w-5" />
                ) : (
                  <PanelLeftClose className="h-5 w-5" />
                )}
              </button>
            )}

            {isMobile && (
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 lg:hidden"
                aria-label="Close navigation"
              >
                <X className="h-5 w-5" />
              </button>
            )}
          </div>

          <nav className="space-y-2 px-1">
            {NAV_ITEMS.map(({ to, label, icon: Icon, iconColor, inactiveBg, activeBg, dotColor }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                title={isCollapsed ? label : undefined}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex min-h-[50px] items-center rounded-xl text-[15px] font-semibold transition-all duration-150 ${
                    isCollapsed ? 'justify-center px-0 py-3' : 'justify-between px-4 py-3 hover:translate-x-0.5'
                  } ${
                    isActive
                      ? `${activeBg} shadow-sm`
                      : `${inactiveBg} text-slate-300 hover:text-white`
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <span className={`flex items-center ${isCollapsed ? '' : 'gap-3.5'}`}>
                      <Icon className={`h-5 w-5 shrink-0 ${iconColor}`} />
                      {!isCollapsed && <span>{label}</span>}
                    </span>
                    {!isCollapsed && isActive && (
                      <span className={`h-2 w-2 rounded-full ${dotColor}`} />
                    )}
                  </>
                )}
              </NavLink>
            ))}
          </nav>
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-[#f4f7fb] text-slate-900 transition-colors duration-200 dark:bg-slate-950 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 hidden border-r border-slate-800 bg-slate-900 transition-all duration-200 dark:bg-slate-950 lg:block ${
          collapsed ? 'w-20' : 'w-72'
        }`}
      >
        {renderSidebarContent(false)}
      </aside>

      {/* Mobile Sidebar Overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-50 w-72 bg-slate-900 shadow-xl">
            {renderSidebarContent(true)}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className={`transition-all duration-200 ${collapsed ? 'lg:pl-20' : 'lg:pl-72'}`}>
        <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/90 backdrop-blur transition-colors duration-200 dark:border-slate-800 dark:bg-slate-900/90">
          <div className="mx-auto flex w-full max-w-[1680px] flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
                aria-label="Open navigation"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <h1 className="text-lg font-bold tracking-tight text-slate-900 dark:text-white sm:text-xl">
                  {title}
                </h1>
                <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                    Live
                  </span>
                  <MapPin className="h-3.5 w-3.5 text-slate-400" />
                  <span>Ghaziabad, Uttar Pradesh</span>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div ref={locationMenuRef} className="relative">
                <button
                  type="button"
                  onClick={() => setLocationOpen((prev) => !prev)}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
                  aria-label="Select Location"
                >
                  <MapPin className="h-3.5 w-3.5 text-sky-500" />
                  <span>{selectedArea}</span>
                  <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
                </button>
                {locationOpen && (
                  <div className="absolute right-0 z-30 mt-2 w-48 rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg dark:border-slate-700 dark:bg-slate-800">
                    <p className="px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                      Select Location
                    </p>
                    {GHAZIABAD_AREAS.map((area) => {
                      const active = selectedArea === area;
                      return (
                        <button
                          key={area}
                          type="button"
                          onClick={() => {
                            setSelectedArea(area);
                            setLocationOpen(false);
                          }}
                          className={`flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-xs font-medium transition ${
                            active
                              ? 'bg-sky-50 text-sky-700 dark:bg-sky-500/20 dark:text-sky-300'
                              : 'text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-700'
                          }`}
                        >
                          <span>{area}</span>
                          {active && <Check className="h-3.5 w-3.5 text-sky-600 dark:text-sky-300" />}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
              <div className="hidden text-right sm:block">
                <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
                  Last Updated
                </p>
                <p className="text-xs font-medium text-slate-700 dark:text-slate-200">
                  {lastUpdated ? formatUtcTimestamp(lastUpdated) : '—'}
                </p>
              </div>
              <button
                type="button"
                onClick={toggleTheme}
                aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
                title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
                className="inline-flex items-center justify-center rounded-xl border border-slate-200 bg-white p-2 text-slate-700 shadow-xs transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-amber-300 dark:hover:bg-slate-700"
              >
                {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>
              {onRefresh && (
                <button
                  type="button"
                  onClick={onRefresh}
                  disabled={loading}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
                  <span>Refresh</span>
                </button>
              )}
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1680px] px-4 py-7 sm:px-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
