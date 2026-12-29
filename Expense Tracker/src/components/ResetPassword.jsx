import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Lock, Eye, EyeOff, ArrowRight, CheckCircle2, AlertCircle } from 'lucide-react';
import { resetPassword } from '../api';
import { useToast } from '../context/ToastContext';

export const ResetPassword = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') || '';

  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const { success, error } = useToast();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!token) {
      setErrorMsg('Reset token is missing from the link.');
      return;
    }
    if (password.length < 8) {
      setErrorMsg('Password must be at least 8 characters long.');
      return;
    }
    if (password !== confirmPassword) {
      setErrorMsg('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    setErrorMsg('');
    try {
      await resetPassword({
        token,
        new_password: password,
        confirm_password: confirmPassword,
      });
      setDone(true);
      success('Password reset successfully!');
    } catch (err) {
      const msg = err.response?.data?.detail || 'Invalid or expired reset link.';
      setErrorMsg(msg);
      error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page-container">
      <div className="auth-orb-1"></div>
      <div className="auth-orb-2"></div>

      <div className="auth-card">
        {!token ? (
          <div style={{ textAlign: 'center' }}>
            <div className="auth-header">
              <div className="auth-logo-icon" style={{ background: 'linear-gradient(135deg, #ef4444, #dc2626)' }}>
                <AlertCircle size={28} />
              </div>
              <h1 className="auth-title">Invalid Reset Link</h1>
              <p className="auth-subtitle">No reset token was found. Please request a new link.</p>
            </div>
            <Link to="/forgot-password" className="auth-submit-btn" style={{ textDecoration: 'none', marginTop: '1rem' }}>
              <span>Request New Link</span>
              <ArrowRight size={16} />
            </Link>
          </div>
        ) : done ? (
          <div style={{ textAlign: 'center' }}>
            <div className="auth-header">
              <div className="auth-logo-icon" style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}>
                <CheckCircle2 size={28} />
              </div>
              <h1 className="auth-title">Password Updated</h1>
              <p className="auth-subtitle">Your password has been reset. You can now sign in with your new password.</p>
            </div>
            <Link to="/login" className="auth-submit-btn" style={{ textDecoration: 'none', marginTop: '1rem' }}>
              <span>Sign In</span>
              <ArrowRight size={16} />
            </Link>
          </div>
        ) : (
          <>
            <div className="auth-header">
              <div className="auth-logo-icon">
                <Lock size={28} />
              </div>
              <h1 className="auth-title">Reset Password</h1>
              <p className="auth-subtitle">Choose a strong new password for your account.</p>
            </div>

            {errorMsg && <div className="auth-error-banner">{errorMsg}</div>}

            <form onSubmit={handleSubmit} className="auth-form">
              <div className="form-group">
                <label className="form-label">New Password</label>
                <div className="input-wrapper">
                  <span className="input-icon-left">
                    <Lock size={16} />
                  </span>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="8+ chars, upper, lower, number, symbol"
                    className="auth-input"
                    autoComplete="new-password"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="password-toggle-btn"
                  >
                    {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Confirm New Password</label>
                <div className="input-wrapper">
                  <span className="input-icon-left">
                    <Lock size={16} />
                  </span>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Repeat new password"
                    className="auth-input"
                    autoComplete="new-password"
                  />
                </div>
              </div>

              <button type="submit" disabled={submitting} className="auth-submit-btn">
                {submitting ? (
                  'Resetting...'
                ) : (
                  <>
                    <span>Reset Password</span>
                    <ArrowRight size={16} />
                  </>
                )}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
};

export default ResetPassword;
