import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Receipt,
  PieChart,
  Target,
  User,
  LogOut,
  ChevronRight,
  X,
  CreditCard,
} from 'lucide-react';
import { useAuth } from '../AuthContext';

export const Sidebar = ({ isOpen, onClose }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const navItems = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Transactions', path: '/transactions', icon: Receipt },
    { name: 'Budgets', path: '/budgets', icon: Target },
    { name: 'Analytics', path: '/analytics', icon: PieChart },
    { name: 'Profile & Settings', path: '/profile', icon: User },
  ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getInitials = (name) => {
    if (!name) return 'U';
    return name
      .split(' ')
      .map((n) => n[0])
      .join('')
      .toUpperCase()
      .substring(0, 2);
  };

  return (
    <>
      {/* Mobile Backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          className="mobile-backdrop"
        />
      )}

      {/* Sidebar */}
      <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
        {/* Brand */}
        <div className="sidebar-header">
          <div className="brand-wrapper">
            <div className="brand-icon">
              <CreditCard size={20} strokeWidth={2.5} />
            </div>
            <div className="brand-text-block">
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
                <span className="brand-title">FinSight</span>
                <span className="auth-badge">PRO</span>
              </div>
              <span className="brand-subtitle">Personal Finance Hub</span>
            </div>
          </div>

          <button
            onClick={onClose}
            className="sidebar-close-btn"
            aria-label="Close menu"
          >
            <X size={18} />
          </button>
        </div>

        {/* Navigation */}
        <div className="sidebar-nav">
          <div className="nav-section-title">Main Menu</div>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={onClose}
                className={({ isActive }) =>
                  `nav-link-item ${isActive ? 'active' : ''}`
                }
              >
                {({ isActive }) => (
                  <>
                    <div className="nav-link-left">
                      <Icon size={18} />
                      <span>{item.name}</span>
                    </div>
                    <ChevronRight size={14} style={{ opacity: isActive ? 1 : 0.4 }} />
                  </>
                )}
              </NavLink>
            );
          })}
        </div>

        {/* Footer / User Profile */}
        <div className="sidebar-footer">
          <div className="user-card-mini">
            <NavLink
              to="/profile"
              onClick={onClose}
              style={{ display: 'flex', alignItems: 'center', minWidth: 0, flex: 1 }}
            >
              <div className="user-avatar-initials">
                {getInitials(user?.full_name || user?.username)}
              </div>
              <div className="user-info-text">
                <div className="user-name-text">
                  {user?.full_name || user?.username || 'User'}
                </div>
                <div className="user-email-text">
                  {user?.email || `@${user?.username}`}
                </div>
              </div>
            </NavLink>

            <button
              onClick={handleLogout}
              style={{
                padding: '0.5rem',
                borderRadius: '0.5rem',
                color: 'var(--text-muted)',
                cursor: 'pointer',
              }}
              title="Sign Out"
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
