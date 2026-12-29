import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from './AuthContext';
import { FinanceProvider } from './context/FinanceContext';
import { ToastProvider } from './context/ToastContext';
import { ThemeProvider } from './context/ThemeContext';

// Pages
import Dashboard from './Dashboard';
import Transactions from './Transactions';
import Budgets from './Budgets';
import Analytics from './Analytics';
import Profile from './Profile';
import Login from './components/Login';
import Register from './components/Register';
import VerifyEmail from './components/VerifyEmail';
import ForgotPassword from './components/ForgotPassword';
import ResetPassword from './components/ResetPassword';
import Logout from './Validation/Logout';

// Components
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import TransactionModal from './components/TransactionModal';

// Route Protection wrapper
const PrivateRoute = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--bg-main)', color: 'var(--text-title)' }}>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.75rem' }}>
          <div style={{ width: '2.5rem', height: '2.5rem', border: '3px solid var(--primary-500)', borderTopColor: 'transparent', borderRadius: '9999px', animation: 'spin 1s linear infinite' }}></div>
          <p style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-muted)' }}>Loading FinSight...</p>
        </div>
      </div>
    );
  }

  return isAuthenticated ? children : <Navigate to="/login" replace />;
};

// Main App Layout Wrapper
const AppLayout = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [transactionModalOpen, setTransactionModalOpen] = useState(false);
  const [modalType, setModalType] = useState('expense');

  const location = useLocation();

  const getPageTitle = () => {
    const path = location.pathname;
    if (path.includes('transactions') || path.includes('expense') || path.includes('income')) {
      return 'Transactions';
    }
    if (path.includes('budgets')) return 'Budgets';
    if (path.includes('analytics')) return 'Analytics';
    if (path.includes('profile')) return 'Profile & Settings';
    return 'Dashboard';
  };

  const openTransactionModal = (type = 'expense') => {
    setModalType(type);
    setTransactionModalOpen(true);
  };

  return (
    <div className="app-container">
      {/* Sidebar */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Main Content Area */}
      <div className="main-wrapper">
        {/* Top Navbar */}
        <Header
          title={getPageTitle()}
          onOpenSidebar={() => setSidebarOpen(true)}
          onOpenTransactionModal={openTransactionModal}
        />

        {/* Page Viewport */}
        <main className="content-body">
          <Outlet />
        </main>
      </div>

      {/* Global Add Transaction Modal */}
      <TransactionModal
        isOpen={transactionModalOpen}
        onClose={() => setTransactionModalOpen(false)}
        initialType={modalType}
      />
    </div>
  );
};

export const App = () => {
  return (
    <ThemeProvider>
      <ToastProvider>
        <FinanceProvider>
          <Router>
            <Routes>
              {/* Public Authentication Routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/verify-email" element={<VerifyEmail />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />
              <Route path="/logout" element={<Logout />} />

              {/* Protected Application Routes */}
              <Route
                path="/"
                element={
                  <PrivateRoute>
                    <AppLayout />
                  </PrivateRoute>
                }
              >
                <Route index element={<Navigate to="/dashboard" replace />} />
                <Route path="dashboard" element={<Dashboard />} />
                <Route path="transactions" element={<Transactions />} />
                <Route path="budgets" element={<Budgets />} />
                <Route path="analytics" element={<Analytics />} />
                <Route path="profile" element={<Profile />} />

                {/* Legacy route compatibility */}
                <Route path="expense" element={<Transactions />} />
                <Route path="income" element={<Transactions />} />
              </Route>

              {/* Catch-all */}
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Router>
        </FinanceProvider>
      </ToastProvider>
    </ThemeProvider>
  );
};

export default App;
