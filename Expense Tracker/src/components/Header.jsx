import React from 'react';
import { Menu, Sun, Moon, Plus, Calendar, RefreshCw } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useFinance } from '../context/FinanceContext';

export const Header = ({ onOpenSidebar, onOpenTransactionModal, title = 'Dashboard' }) => {
  const { isDark, toggleTheme } = useTheme();
  const { selectedMonth, setSelectedMonth, refreshData, loading } = useFinance();

  const getRecentMonths = () => {
    const list = [];
    const now = new Date();
    for (let i = 0; i < 12; i++) {
      const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
      const val = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
      const label = d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
      list.push({ val, label });
    }
    return list;
  };

  const months = getRecentMonths();

  return (
    <header className="top-header">
      <div className="header-left">
        <button
          onClick={onOpenSidebar}
          className="mobile-menu-btn"
          aria-label="Open sidebar"
        >
          <Menu size={22} />
        </button>

        <h1 className="page-title">{title}</h1>
      </div>

      <div className="header-right">
        {/* Month Selector */}
        <div className="header-select-wrapper">
          <Calendar size={14} className="header-select-icon" />
          <select
            value={selectedMonth}
            onChange={(e) => setSelectedMonth(e.target.value)}
            className="header-select"
          >
            {months.map((m) => (
              <option key={m.val} value={m.val}>
                {m.label}
              </option>
            ))}
          </select>
        </div>

        {/* Refresh button */}
        <button
          onClick={refreshData}
          disabled={loading}
          className="header-btn-icon"
          title="Refresh Data"
        >
          <RefreshCw size={15} style={{ animation: loading ? 'spin 1s linear infinite' : 'none' }} />
        </button>

        {/* Theme Toggle Button */}
        <button
          onClick={toggleTheme}
          className="header-btn-icon"
          title={isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
          aria-label="Toggle theme"
        >
          {isDark ? (
            <Sun size={16} style={{ color: '#fbbf24' }} />
          ) : (
            <Moon size={16} style={{ color: '#4f46e5' }} />
          )}
        </button>

        {/* Quick Add Button */}
        <button
          onClick={() => onOpenTransactionModal('expense')}
          className="header-btn-cta"
        >
          <Plus size={16} strokeWidth={2.5} />
          <span>Add</span>
        </button>
      </div>
    </header>
  );
};

export default Header;
