/** Main layout with sidebar navigation */
import { ReactNode, useState } from 'react';
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { cn } from '../../utils/helpers';
import {
  LayoutDashboard,
  FileText,
  Search,
  User,
  Settings,
  LogOut,
  Menu,
  X,
  ChevronDown,
  ChevronRight,
  FolderOpen,
  Bookmark,
  Tag,
  Users,
  Building2,
  Bell,
  Shield,
} from 'lucide-react';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard, roles: ['student'] },
  { name: 'Dashboard', href: '/staff/dashboard', icon: LayoutDashboard, roles: ['teacher', 'admin'] },
  { name: 'Dashboard', href: '/admin/dashboard', icon: LayoutDashboard, roles: ['admin'] },
  { name: 'Notices', href: '/notices/create', icon: FileText, roles: ['teacher', 'admin'] },
  { name: 'Search', href: '/search', icon: Search, roles: ['student', 'teacher', 'admin'] },
];

const studentNav = [
  { name: 'Active', href: '/dashboard?tab=active', icon: FileText },
  { name: 'Upcoming', href: '/dashboard?tab=upcoming', icon: Bell },
  { name: 'Deadlines', href: '/dashboard?tab=deadlines', icon: Bell },
  { name: 'Archive', href: '/dashboard?tab=archive', icon: FolderOpen },
  { name: 'Bookmarks', href: '/dashboard?tab=bookmarks', icon: Bookmark },
  { name: 'Folders', href: '/dashboard?tab=folders', icon: FolderOpen },
  { name: 'Tags', href: '/dashboard?tab=tags', icon: Tag },
];

const adminNav = [
  { name: 'Users', href: '/admin/users', icon: Users },
  { name: 'College Structure', href: '/admin/structure', icon: Building2 },
  { name: 'System Settings', href: '/admin/settings', icon: Settings },
];

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getNavItems = () => {
    if (!user) return [];
    const base = navigation.filter(item => item.roles.includes(user.role));
    if (user.role === 'student') {
      return [...base, ...studentNav.map(item => ({ ...item, roles: ['student'] }))];
    }
    if (user.role === 'admin') {
      return [...base, ...adminNav.map(item => ({ ...item, roles: ['admin'] }))];
    }
    return base;
  };

  const navItems = getNavItems();

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Mobile sidebar backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 w-64 bg-white border-r border-gray-200 transform transition-transform duration-200 lg:translate-x-0',
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        )}
        aria-label="Sidebar"
      >
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200">
            <span className="text-xl font-bold text-primary-600">PolicyTime</span>
            <button
              className="lg:hidden p-2 rounded-lg text-gray-500 hover:bg-gray-100"
              onClick={() => setMobileMenuOpen(false)}
              aria-label="Close sidebar"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 overflow-y-auto p-4 space-y-1" aria-label="Main navigation">
            {navItems.map((item) => (
              <NavLink
                key={item.href}
                to={item.href}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                  )
                }
                onClick={() => setMobileMenuOpen(false)}
              >
                <item.icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
                {item.name}
              </NavLink>
            ))}
          </nav>

          {/* Footer */}
          <div className="p-4 border-t border-gray-200">
            <div className="flex items-center gap-3 px-3 py-2">
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900 truncate">{user?.full_name}</p>
                <p className="text-xs text-gray-500 capitalize">{user?.role}</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-3 px-3 py-2 text-sm font-medium text-gray-600 rounded-lg hover:bg-gray-100 hover:text-gray-900 transition-colors"
            >
              <LogOut className="h-5 w-5" aria-hidden="true" />
              Logout
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 bg-white border-b border-gray-200">
          <div className="flex items-center justify-between h-16 px-4 sm:px-6">
            <button
              className="lg:hidden p-2 rounded-lg text-gray-500 hover:bg-gray-100"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="h-6 w-6" />
            </button>

            <div className="flex-1 lg:flex-none">
              <h1 className="text-lg font-semibold text-gray-900">
                {navItems.find(item => item.href === location.pathname)?.name || 'PolicyTime'}
              </h1>
            </div>

            <div className="flex items-center gap-4">
              <div className="hidden sm:block text-sm text-gray-500">
                {user?.email}
              </div>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}