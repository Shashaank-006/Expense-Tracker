import React, { useState } from 'react';
import {
  Mail,
  Calendar,
  LogOut,
  Save,
  KeyRound,
} from 'lucide-react';
import { useAuth } from './AuthContext';
import { useFinance } from './context/FinanceContext';
import { useToast } from './context/ToastContext';
import { changePassword, resendVerification } from './api';
import { useNavigate } from 'react-router-dom';

export const Profile = () => {
  const { user, updateUserProfile, logout } = useAuth();
  const { summary, budgets } = useFinance();
  const { success, error } = useToast();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [currency, setCurrency] = useState(user?.currency || 'INR');
  const [currencySymbol, setCurrencySymbol] = useState(user?.currency_symbol || '₹');
  const [updatingProfile, setUpdatingProfile] = useState(false);

  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [changingPassword, setChangingPassword] = useState(false);

  const currencies = [
    { code: 'INR', symbol: '₹', label: 'Indian Rupee (INR ₹)' },
    { code: 'USD', symbol: '$', label: 'US Dollar (USD $)' },
    { code: 'EUR', symbol: '€', label: 'Euro (EUR €)' },
    { code: 'GBP', symbol: '£', label: 'British Pound (GBP £)' },
    { code: 'CAD', symbol: 'CA$', label: 'Canadian Dollar (CAD $)' },
    { code: 'AUD', symbol: 'AU$', label: 'Australian Dollar (AUD $)' },
    { code: 'JPY', symbol: '¥', label: 'Japanese Yen (JPY ¥)' },
    { code: 'AED', symbol: 'AED', label: 'UAE Dirham (AED)' },
  ];

  const handleCurrencyChange = (code) => {
    const found = currencies.find((c) => c.code === code);
    if (found) {
      setCurrency(found.code);
      setCurrencySymbol(found.symbol);
    }
  };

  const handleProfileSubmit = async (e) => {
    e.preventDefault();
    setUpdatingProfile(true);
    try {
      const updated = await updateUserProfile({
        full_name: fullName,
        email,
        currency,
        currency_symbol: currencySymbol,
      });
      if (!updated.is_verified && email.trim().toLowerCase() !== (user?.email || '').toLowerCase()) {
        success('Profile updated! Please verify your new email address.');
      } else {
        success('Profile & preferences updated successfully!');
      }
    } catch (err) {
      console.error(err);
      error(err.response?.data?.detail || 'Failed to update profile.');
    } finally {
      setUpdatingProfile(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    if (!oldPassword || !newPassword || !confirmPassword) {
      error('Please fill in all password fields.');
      return;
    }
    if (newPassword.length < 8) {
      error('New password must be at least 8 characters with upper, lower, number, and symbol.');
      return;
    }
    if (newPassword !== confirmPassword) {
      error('New passwords do not match.');
      return;
    }

    setChangingPassword(true);
    try {
      await changePassword({
        old_password: oldPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      success('Password changed successfully!');
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      console.error(err);
      const msg = err.response?.data?.detail || 'Failed to update password. Check current password.';
      error(msg);
    } finally {
      setChangingPassword(false);
    }
  };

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
    <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Profile Header Card */}
      <div className="content-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem' }}>
          <div
            style={{
              width: '5rem',
              height: '5rem',
              borderRadius: '1.5rem',
              background: 'var(--primary-gradient)',
              color: '#ffffff',
              fontSize: '1.75rem',
              fontWeight: 800,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 8px 20px rgba(79, 70, 229, 0.3)',
            }}
          >
            {getInitials(user?.full_name || user?.email)}
          </div>

          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
              <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-title)' }}>
                {user?.full_name || user?.email}
              </h2>
              {user?.is_verified ? (
                <span className="auth-badge">Verified</span>
              ) : (
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      await resendVerification({ email: user?.email });
                      success('Verification email sent!');
                    } catch (e) {
                      error('Unable to resend verification email.');
                    }
                  }}
                  className="auth-badge"
                  style={{ background: 'rgba(245, 158, 11, 0.2)', color: '#d97706', cursor: 'pointer', border: 'none' }}
                  title="Click to resend verification email"
                >
                  Unverified (Resend)
                </button>
              )}
            </div>
            <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.375rem', marginBottom: '0.25rem' }}>
              <Mail size={14} /> {user?.email || 'No email provided'}
            </p>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
              <Calendar size={13} /> Joined: {user?.date_joined ? new Date(user.date_joined).toLocaleDateString('en-US', { month: 'short', year: 'numeric' }) : '—'}
            </p>
          </div>
        </div>

        <button
          onClick={handleLogout}
          className="btn-secondary"
          style={{ display: 'flex', alignItems: 'center', gap: '0.375rem', color: 'var(--rose-500)' }}
        >
          <LogOut size={15} /> Sign Out
        </button>
      </div>

      {/* Account Stats Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
        <div className="content-card" style={{ padding: '1.25rem' }}>
          <span className="stat-card-title">Total Records</span>
          <p style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-title)', marginTop: '0.25rem' }}>
            {summary?.total_transactions_count !== undefined ? summary.total_transactions_count : 0}
          </p>
          <span style={{ fontSize: '0.6875rem', color: 'var(--text-muted)' }}>Logged transactions</span>
        </div>

        <div className="content-card" style={{ padding: '1.25rem' }}>
          <span className="stat-card-title">Active Budgets</span>
          <p style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--primary-500)', marginTop: '0.25rem' }}>
            {budgets.length}
          </p>
          <span style={{ fontSize: '0.6875rem', color: 'var(--text-muted)' }}>Limits set</span>
        </div>

        <div className="content-card" style={{ padding: '1.25rem' }}>
          <span className="stat-card-title">Display Currency</span>
          <p style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--emerald-500)', marginTop: '0.25rem' }}>
            {user?.currency || 'INR'} ({user?.currency_symbol || '₹'})
          </p>
          <span style={{ fontSize: '0.6875rem', color: 'var(--text-muted)' }}>Global currency</span>
        </div>
      </div>

      {/* Preferences Form */}
      <div className="content-card">
        <div style={{ paddingBottom: '1rem', borderBottom: '1px solid var(--border-card)', marginBottom: '1.25rem' }}>
          <h3 className="card-header-title">General Preferences</h3>
          <p className="card-header-sub">Update full name, email, and preferred currency</p>
        </div>

        <form onSubmit={handleProfileSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="form-grid-2">
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="e.g. Alex Johnson"
                className="auth-input"
                style={{ paddingLeft: '1rem', background: 'var(--bg-input)', borderColor: 'var(--border-card)', color: 'var(--text-title)' }}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Email Address</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="alex@example.com"
                className="auth-input"
                style={{ paddingLeft: '1rem', background: 'var(--bg-input)', borderColor: 'var(--border-card)', color: 'var(--text-title)' }}
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Preferred Currency</label>
            <select
              value={currency}
              onChange={(e) => handleCurrencyChange(e.target.value)}
              className="auth-input"
              style={{ paddingLeft: '1rem', background: 'var(--bg-input)', borderColor: 'var(--border-card)', color: 'var(--text-title)', cursor: 'pointer' }}
            >
              {currencies.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.label}
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '0.5rem' }}>
            <button
              type="submit"
              disabled={updatingProfile}
              className="btn-primary"
              style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}
            >
              <Save size={15} />
              {updatingProfile ? 'Saving...' : 'Save Preferences'}
            </button>
          </div>
        </form>
      </div>

      {/* Password Form */}
      <div className="content-card">
        <div style={{ paddingBottom: '1rem', borderBottom: '1px solid var(--border-card)', marginBottom: '1.25rem' }}>
          <h3 className="card-header-title">Security & Password</h3>
          <p className="card-header-sub">Update your account password</p>
        </div>

        <form onSubmit={handlePasswordSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="form-group">
            <label className="form-label">Current Password</label>
            <input
              type="password"
              value={oldPassword}
              onChange={(e) => setOldPassword(e.target.value)}
              placeholder="••••••••"
              className="auth-input"
              style={{ paddingLeft: '1rem', background: 'var(--bg-input)', borderColor: 'var(--border-card)', color: 'var(--text-title)' }}
            />
          </div>

          <div className="form-grid-2">
            <div className="form-group">
              <label className="form-label">New Password</label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Min. 6 chars"
                className="auth-input"
                style={{ paddingLeft: '1rem', background: 'var(--bg-input)', borderColor: 'var(--border-card)', color: 'var(--text-title)' }}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Confirm New Password</label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Repeat new password"
                className="auth-input"
                style={{ paddingLeft: '1rem', background: 'var(--bg-input)', borderColor: 'var(--border-card)', color: 'var(--text-title)' }}
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '0.5rem' }}>
            <button
              type="submit"
              disabled={changingPassword}
              className="btn-secondary"
              style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}
            >
              <KeyRound size={15} />
              {changingPassword ? 'Updating...' : 'Update Password'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default Profile;
