import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { CreditCard, Lock, Mail, Eye, EyeOff, ArrowRight, RefreshCw } from 'lucide-react';
import { useAuth } from '../AuthContext';
import { useToast } from '../context/ToastContext';
import { resendVerification } from '../api';

export const Login = () => {
  const [form, setForm] = useState({ email: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);
  const [needsVerification, setNeedsVerification] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const { login } = useAuth();
  const { success, error } = useToast();
  const navigate = useNavigate();

  const handleInput = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setErrorMsg('');
    setNeedsVerification(false);
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!form.email || !form.password) {
      setErrorMsg('Please enter both your email address and password.');
      return;
    }

    setSubmitting(true);
    try {
      await login({
        email: form.email.trim().toLowerCase(),
        password: form.password,
      });
      success('Welcome back to FinSight!');
      navigate('/dashboard');
    } catch (err) {
      console.error(err);
      const status = err.response?.status;
      const detail = err.response?.data?.detail || 'Invalid email or password.';
      setErrorMsg(detail);
      if (status === 403 && detail.toLowerCase().includes('verify')) {
        setNeedsVerification(true);
      }
      error(detail);
    } finally {
      setSubmitting(false);
    }
  };

  const handleResendVerification = async () => {
    if (!form.email.trim()) return;
    setResending(true);
    try {
      const res = await resendVerification({ email: form.email.trim().toLowerCase() });
      success(res.data?.message || 'Verification email sent! Please check your inbox.');
    } catch (err) {
      error(err.response?.data?.detail || 'Unable to resend verification email right now.');
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="auth-page-container">
      <div className="auth-orb-1"></div>
      <div className="auth-orb-2"></div>

      <div className="auth-card">
        {/* Header */}
        <div className="auth-header">
          <div className="auth-logo-icon">
            <CreditCard size={28} strokeWidth={2.5} />
          </div>
          <div className="auth-title-row">
            <h1 className="auth-title">FinSight</h1>
            <span className="auth-badge">PRO</span>
          </div>
          <p className="auth-subtitle">Sign in to your personal financial cockpit</p>
        </div>

        {/* Error Alert */}
        {errorMsg && (
          <div className="auth-error-banner" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <span>{errorMsg}</span>
            {needsVerification && (
              <button
                type="button"
                onClick={handleResendVerification}
                disabled={resending}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.375rem',
                  fontSize: '0.75rem',
                  fontWeight: 700,
                  color: '#c7d2fe',
                  textDecoration: 'underline',
                  cursor: 'pointer',
                  background: 'transparent',
                  border: 'none',
                  padding: 0,
                  width: 'fit-content',
                }}
              >
                <RefreshCw size={12} />
                {resending ? 'Sending verification email...' : 'Resend verification email'}
              </button>
            )}
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleLogin} className="auth-form">
          <div className="form-group">
            <label className="form-label">Email Address</label>
            <div className="input-wrapper">
              <span className="input-icon-left">
                <Mail size={16} />
              </span>
              <input
                type="email"
                name="email"
                value={form.email}
                onChange={handleInput}
                placeholder="you@example.com"
                className="auth-input"
                autoComplete="email"
              />
            </div>
          </div>

          <div className="form-group">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <label className="form-label" style={{ marginBottom: 0 }}>Password</label>
              <Link
                to="/forgot-password"
                style={{ fontSize: '0.75rem', color: '#a5b4fc', fontWeight: 600, textDecoration: 'none' }}
              >
                Forgot password?
              </Link>
            </div>
            <div className="input-wrapper">
              <span className="input-icon-left">
                <Lock size={16} />
              </span>
              <input
                type={showPassword ? 'text' : 'password'}
                name="password"
                value={form.password}
                onChange={handleInput}
                placeholder="••••••••"
                className="auth-input"
                autoComplete="current-password"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="password-toggle-btn"
                title={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <button type="submit" disabled={submitting} className="auth-submit-btn">
            {submitting ? (
              'Signing in...'
            ) : (
              <>
                <span>Sign In</span>
                <ArrowRight size={16} />
              </>
            )}
          </button>
        </form>

        <div className="auth-footer">
          Don't have an account?
          <Link to="/register" className="auth-link">
            Create Account
          </Link>
        </div>
      </div>
    </div>
  );
};

export default Login;
