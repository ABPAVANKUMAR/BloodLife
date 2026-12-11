import { useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import {
  Activity,
  Award,
  Ban,
  BarChart3,
  Bell,
  Building2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  ClipboardList,
  Clock3,
  Droplets,
  FileCheck2,
  FileText,
  HeartPulse,
  History,
  Home,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  UserRound,
  Users,
  X,
} from 'lucide-react'
import type { User } from '../../services/auth'

type NavAction = 'notifications' | 'settings' | 'logout' | 'analytics'

interface NavigationItem {
  label: string
  icon: LucideIcon
  anchor?: string
  action?: NavAction
}

interface NavigationGroup {
  label: string
  items: NavigationItem[]
}

interface DashboardLayoutProps {
  user: User
  unreadCount: number
  onNotifications: () => void
  onSettings: () => void
  onLogout: () => void
  onAnalytics: () => void
  children: ReactNode
}

const donorNavigation: NavigationGroup[] = [
  {
    label: 'Donor workspace',
    items: [
      { label: 'Dashboard', icon: Home, anchor: 'dashboard' },
      { label: 'My Profile', icon: UserRound, anchor: 'profile' },
      { label: 'Find Blood Requests', icon: Droplets, anchor: 'donor-requests' },
      { label: 'My Donations', icon: HeartPulse, anchor: 'my-donations' },
      { label: 'Donation History', icon: History, anchor: 'donation-history' },
      { label: 'Eligibility Status', icon: ShieldCheck, anchor: 'eligibility' },
      { label: 'My Certificates', icon: Award, anchor: 'certificates' },
      { label: 'Notifications', icon: Bell, action: 'notifications' },
    ],
  },
  {
    label: 'Account',
    items: [
      { label: 'Settings', icon: Settings, action: 'settings' },
      { label: 'Logout', icon: LogOut, action: 'logout' },
    ],
  },
]

const requesterNavigation: NavigationGroup[] = [
  {
    label: 'Requester workspace',
    items: [
      { label: 'Dashboard', icon: Home, anchor: 'dashboard' },
      { label: 'Request Blood', icon: Droplets, anchor: 'request-blood' },
      { label: 'My Requests', icon: ClipboardList, anchor: 'my-requests' },
      { label: 'Find Donors', icon: Users, anchor: 'nearby-donors' },
      { label: 'Nearby Blood Banks', icon: Building2, anchor: 'nearby-blood-banks' },
      { label: 'Request Tracking', icon: Activity, anchor: 'request-tracking' },
      { label: 'Notifications', icon: Bell, action: 'notifications' },
      { label: 'My Profile', icon: UserRound, action: 'settings' },
    ],
  },
  {
    label: 'Account',
    items: [
      { label: 'Settings', icon: Settings, action: 'settings' },
      { label: 'Logout', icon: LogOut, action: 'logout' },
    ],
  },
]

const adminNavigation: NavigationGroup[] = [
  {
    label: 'Overview',
    items: [
      { label: 'Admin Dashboard', icon: Home, anchor: 'admin-dashboard' },
      { label: 'Analytics', icon: BarChart3, anchor: 'admin-statistics', action: 'analytics' },
    ],
  },
  {
    label: 'User Management',
    items: [
      { label: 'Manage Donors', icon: Users, anchor: 'admin-donors' },
      { label: 'Manage Requesters', icon: UserRound, anchor: 'admin-requesters' },
    ],
  },
  {
    label: 'Blood Management',
    items: [
      { label: 'All Blood Requests', icon: Droplets, anchor: 'admin-blood-requests' },
      { label: 'Donation Records', icon: History, anchor: 'admin-donation-records' },
      { label: 'Donation Verification', icon: ClipboardCheck, anchor: 'admin-verification-queue' },
      { label: 'Donor Eligibility', icon: Clock3, anchor: 'admin-statistics' },
      { label: 'Restricted Donors', icon: Ban, anchor: 'admin-restricted-donors' },
    ],
  },
  {
    label: 'Certificates',
    items: [
      { label: 'Pending Approvals', icon: Clock3, anchor: 'admin-pending-approvals' },
      { label: 'Approved Certificates', icon: FileCheck2, anchor: 'admin-approved-certificates' },
      { label: 'Rejected Certificates', icon: FileText, anchor: 'admin-rejected-certificates' },
      { label: 'Certificate Verification', icon: ShieldCheck, anchor: 'admin-certificate-verification' },
    ],
  },
  {
    label: 'Monitoring',
    items: [
      { label: 'Activity Logs', icon: ClipboardList, anchor: 'admin-activity-logs' },
      { label: 'Reports', icon: FileText, anchor: 'admin-statistics', action: 'analytics' },
      { label: 'Platform Statistics', icon: BarChart3, anchor: 'admin-statistics', action: 'analytics' },
    ],
  },
  {
    label: 'System',
    items: [
      { label: 'Settings', icon: Settings, action: 'settings' },
      { label: 'Profile', icon: UserRound, anchor: 'admin-profile', action: 'settings' },
      { label: 'Logout', icon: LogOut, action: 'logout' },
    ],
  },
]

function getNavigation(role: string, accountApproved: boolean, accountActive: boolean): NavigationGroup[] {
  if (role === 'admin') return adminNavigation
  const groups = role === 'donor' ? donorNavigation : requesterNavigation
  if (accountApproved && accountActive) return groups

  return [
    {
      label: 'Account',
      items: [
        { label: 'Dashboard', icon: Home, anchor: 'dashboard' },
        { label: 'My Profile', icon: UserRound, action: 'settings' },
        { label: 'Settings', icon: Settings, action: 'settings' },
        { label: 'Logout', icon: LogOut, action: 'logout' },
      ],
    },
  ]
}

function getActionHandler(
  action: NavAction | undefined,
  handlers: Pick<DashboardLayoutProps, 'onNotifications' | 'onSettings' | 'onLogout' | 'onAnalytics'>,
) {
  if (action === 'notifications') return handlers.onNotifications
  if (action === 'settings') return handlers.onSettings
  if (action === 'logout') return handlers.onLogout
  if (action === 'analytics') return handlers.onAnalytics
  return undefined
}

function SidebarItems({
  groups,
  role,
  collapsed,
  mobile,
  unreadCount,
  onClose,
  handlers,
}: {
  groups: NavigationGroup[]
  role: string
  collapsed: boolean
  mobile: boolean
  unreadCount: number
  onClose: () => void
  handlers: Pick<DashboardLayoutProps, 'onNotifications' | 'onSettings' | 'onLogout' | 'onAnalytics'>
}) {
  const location = useLocation()
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({})
  const basePath = role === 'admin' ? '/admin' : role === 'donor' ? '/donor' : '/dashboard'

  return (
    <nav aria-label={`${role} dashboard navigation`} className="space-y-5 px-3 py-4">
      {groups.map((group) => {
        const isExpanded = expandedGroups[group.label] ?? true
        return (
          <section key={group.label}>
            <button
              type="button"
              onClick={() => setExpandedGroups((current) => ({
                ...current,
                [group.label]: !(current[group.label] ?? true),
              }))}
              className={`mb-1 flex min-h-9 w-full items-center rounded-lg px-2 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400 hover:bg-white/5 hover:text-slate-200 ${collapsed ? 'justify-center' : 'justify-between'}`}
              aria-expanded={isExpanded}
              title={collapsed ? group.label : undefined}
            >
              {!collapsed && <span>{group.label}</span>}
              <ChevronDown
                size={14}
                className={`transition-transform ${isExpanded ? '' : '-rotate-90'}`}
              />
            </button>
            {isExpanded && (
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon
                  const isActive = item.anchor
                    ? location.hash === `#${item.anchor}` ||
                      (!location.hash && item.anchor === (role === 'admin' ? 'admin-dashboard' : 'dashboard'))
                    : false
                  const action = getActionHandler(item.action, handlers)
                  const itemClass = `flex min-h-11 w-full items-center gap-3 rounded-xl px-3 text-left text-[13px] font-medium transition ${
                    isActive
                      ? 'bg-red-600 text-white shadow-sm shadow-red-950/20'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  } ${collapsed ? 'justify-center px-2' : ''}`
                  const label = (
                    <>
                      <Icon size={18} className="shrink-0" />
                      {!collapsed && <span className="min-w-0 flex-1 truncate">{item.label}</span>}
                      {!collapsed && item.action === 'notifications' && unreadCount > 0 && (
                        <span className="flex min-w-5 items-center justify-center rounded-full bg-red-500 px-1.5 py-0.5 text-[10px] font-bold text-white">
                          {unreadCount > 99 ? '99+' : unreadCount}
                        </span>
                      )}
                    </>
                  )

                  if (action) {
                    if (item.anchor) {
                      return (
                        <Link
                          key={item.label}
                          to={`${basePath}#${item.anchor}`}
                          onClick={() => {
                            action()
                            onClose()
                          }}
                          className={itemClass}
                          aria-current={isActive ? 'page' : undefined}
                          title={collapsed ? item.label : undefined}
                        >
                          {label}
                        </Link>
                      )
                    }
                    return (
                      <button
                        key={item.label}
                        type="button"
                        onClick={() => {
                          action()
                          onClose()
                        }}
                        className={itemClass}
                        title={collapsed ? item.label : undefined}
                      >
                        {label}
                      </button>
                    )
                  }

                  return (
                    <Link
                      key={item.label}
                      to={`${basePath}#${item.anchor}`}
                      onClick={onClose}
                      className={itemClass}
                      aria-current={isActive ? 'page' : undefined}
                      title={collapsed ? item.label : undefined}
                    >
                      {label}
                    </Link>
                  )
                })}
              </div>
            )}
          </section>
        )
      })}
      {mobile && (
        <p className="border-t border-slate-800 px-3 pt-4 text-[10px] text-slate-500">
          BloodLife - Every drop matters
        </p>
      )}
    </nav>
  )
}

export function Breadcrumbs({ role }: { role: string }) {
  const location = useLocation()
  const groups = getNavigation(role, true, true)
  const activeItem = groups.flatMap((group) => group.items).find(
    (item) => item.anchor && `#${item.anchor}` === location.hash,
  )
  const homeLabel = role === 'admin' ? 'Admin Dashboard' : 'Dashboard'
  const currentLabel = activeItem?.label ?? homeLabel

  return (
    <nav aria-label="Breadcrumb" className="mb-5 flex items-center gap-2 text-xs text-slate-500">
      <span className="font-semibold text-slate-500">Workspace</span>
      <ChevronRight size={13} aria-hidden="true" />
      <span aria-current="page" className="font-semibold text-slate-800">{currentLabel}</span>
    </nav>
  )
}

export default function DashboardLayout({
  user,
  unreadCount,
  onNotifications,
  onSettings,
  onLogout,
  onAnalytics,
  children,
}: DashboardLayoutProps) {
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const groups = useMemo(() => getNavigation(
    user.role,
    user.account_approval_status === 'APPROVED',
    user.is_active,
  ), [user.role, user.account_approval_status, user.is_active])
  const handlers = { onNotifications, onSettings, onLogout, onAnalytics }
  const basePath = user.role === 'admin' ? '/admin' : user.role === 'donor' ? '/donor' : '/dashboard'

  useEffect(() => {
    if (!location.hash) return
    const anchor = decodeURIComponent(location.hash.slice(1))
    window.requestAnimationFrame(() => {
      document.getElementById(anchor)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  }, [location.hash, location.pathname])

  const renderSidebar = (isMobile: boolean, isCollapsed: boolean) => (
    <div className="flex h-full flex-col overflow-y-auto">
      {!isMobile && (
        <Link to={`${basePath}#${user.role === 'admin' ? 'admin-dashboard' : 'dashboard'}`} className="flex h-16 shrink-0 items-center gap-3 border-b border-slate-800 px-5">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-white">
            <Droplets size={23} />
          </span>
          {!isCollapsed && (
            <span className="text-xl font-extrabold tracking-tight text-white">
              Blood<span className="text-red-400">Life</span>
            </span>
          )}
        </Link>
      )}

      <div className={`mx-3 mt-4 rounded-xl border border-slate-800 bg-slate-900/70 p-3 ${isCollapsed ? 'hidden' : ''}`}>
        <p className="truncate text-sm font-bold text-white">{user.full_name}</p>
        <p className="mt-0.5 truncate text-[11px] capitalize text-slate-400">{user.role} workspace</p>
      </div>

      <SidebarItems
        groups={groups}
        role={user.role}
        collapsed={isCollapsed}
        mobile={isMobile}
        unreadCount={unreadCount}
        onClose={() => setMobileOpen(false)}
        handlers={handlers}
      />

      {!isMobile && (
        <div className="mt-auto hidden border-t border-slate-800 p-3 lg:block">
        <button
          type="button"
          onClick={() => setCollapsed((value) => !value)}
          className="flex min-h-10 w-full items-center justify-center gap-2 rounded-lg text-xs font-semibold text-slate-400 hover:bg-slate-800 hover:text-white"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <ChevronRight size={17} /> : <><ChevronLeft size={17} /><span>Collapse sidebar</span></>}
        </button>
        </div>
      )}
    </div>
  )

  return (
    <div className="min-h-screen min-w-0 bg-slate-50 text-slate-800">
      <aside className={`fixed inset-y-0 left-0 z-40 hidden bg-[#172554] shadow-xl shadow-slate-950/10 transition-[width] duration-200 lg:block ${collapsed ? 'w-20' : 'w-72'}`}>
        {renderSidebar(false, collapsed)}
      </aside>

      {mobileOpen && (
        <button
          type="button"
          aria-label="Close navigation drawer"
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-40 bg-slate-950/50 lg:hidden"
        />
      )}
      <aside className={`fixed inset-y-0 left-0 z-50 w-72 bg-[#172554] shadow-2xl transition-transform duration-200 lg:hidden ${mobileOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-4">
          <span className="text-lg font-extrabold text-white">Blood<span className="text-red-400">Life</span></span>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="flex h-11 w-11 items-center justify-center rounded-xl text-slate-300 hover:bg-slate-800"
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>
        {renderSidebar(true, false)}
      </aside>

      <div className={`min-h-screen min-w-0 transition-[padding] duration-200 ${collapsed ? 'lg:pl-20' : 'lg:pl-72'}`}>
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur-md sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 lg:hidden"
              aria-label="Open dashboard navigation"
              aria-expanded={mobileOpen}
            >
              <Menu size={20} />
            </button>
            <Link
              to={`${basePath}#${user.role === 'admin' ? 'admin-dashboard' : 'dashboard'}`}
              className="flex min-w-0 items-center gap-2"
              aria-label="BloodLife dashboard"
            >
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-red-600 text-white">
                <Droplets size={20} />
              </span>
              <span className="whitespace-nowrap text-lg font-extrabold tracking-tight text-slate-900">
                Blood<span className="text-red-600">Life</span>
              </span>
            </Link>
            <span className="hidden items-center gap-2 border-l border-slate-200 pl-3 text-xs font-semibold text-slate-500 md:inline-flex">
              <Activity size={15} className="text-red-600" />
              {user.role === 'admin' ? 'Administration' : 'Community workspace'}
            </span>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              onClick={onNotifications}
              className="relative flex h-11 w-11 items-center justify-center rounded-xl border border-slate-200 text-slate-600 transition hover:bg-slate-50 hover:text-red-600"
              aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ''}`}
            >
              <Bell size={18} />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
                  {unreadCount > 99 ? '99+' : unreadCount}
                </span>
              )}
            </button>
            <button
              type="button"
              onClick={onSettings}
              className="flex min-h-11 items-center gap-2 rounded-xl border border-slate-200 px-2.5 text-slate-700 transition hover:bg-slate-50 sm:px-3"
              aria-label="Open profile and settings"
            >
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-red-50 text-red-700">
                <UserRound size={15} />
              </span>
              <span className="hidden max-w-36 truncate text-xs font-semibold sm:block">{user.full_name}</span>
            </button>
          </div>
        </header>

        <div className="mx-auto w-full max-w-[1600px] min-w-0 px-4 py-5 sm:px-6 lg:px-8">
          <Breadcrumbs role={user.role} />
          {children}
        </div>
      </div>
    </div>
  )
}
