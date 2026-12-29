import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { CreditCard, Lock, User, Mail, ArrowRight, CheckCircle2, RefreshCw } from 'lucide-react';
import { useAuth } from '../AuthContext';
import { useToast } from '../context/ToastContext';
import { resendVerification } from '../api';

export const Register = () => {
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    confirm_password: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [registeredEmail, setRegisteredEmail] = useState('');
  const [resending, setResending] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const { register } = useAuth();
  const { success, error } = useToast();

  const handleInput = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setErrorMsg('');
  };

  const validatePassword = (pwd) => {
    if (pwd.length < 8) return 'Password must be at least 8 characters long.';
    if (!/[A-Z]/.test(pwd)) return 'Password must include at least one uppercase letter.';
    if (!/[a-z]/.test(pwd)) return 'Password must include at least one lowercase letter.';
    if (!/\d/.test(pwd)) return 'Password must include at least one number.';
    if (!/[^A-Za-z0-9]/.test(pwd)) return 'Password must include at least one special character.';
    return null;
  };

  const handleRegister = async (e) => {
    e.preventDefault();

    if (!form.full_name.trim() || !form.email.trim() || !form.password || !form.confirm_password) {
      setErrorMsg('Please fill in all required fields.');
      return;
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(form.email.trim())) {
      setErrorMsg('Please enter a valid email address.');
      return;
    }

    const pwdError = validatePassword(form.password);
    if (pwdError) {
      setErrorMsg(pwdError);
      return;
    }

    if (form.password !== form.confirm_password) {
      setErrorMsg('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      const normalizedEmail = form.email.trim().toLowerCase();
      await register({
        full_name: form.full_name.trim(),
        email: normalizedEmail,
        password: form.password,
        confirm_password: form.confirm_password,
      });

      setRegisteredEmail(normalizedEmail);
      success('Account created! Please check your email to verify your account.');
    } catch (err) {
      console.error(err);
      const detail = err.response?.data?.detail;
      const msg = typeof detail === 'string'
        ? detail
        : 'Registration failed. Please check your details and try again.';
      setErrorMsg(msg);
      error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const handleResend = async () => {
    if (!registeredEmail) return;
    setResending(true);
    try {
      const res = await resendVerification({ email: registeredEmail });
      success(res.data?.message || 'Verification link resent.');
    } catch (err) {
      error(err.response?.data?.detail || 'Could not resend verification email.');
    } finally {
      setResending(false);
    }
  };

  if (registeredEmail) {
    return (
      <div className="auth-page-container">
        <div className="auth-orb-1"></div>
        <div className="auth-orb-2"></div>

        <div className="auth-card" style={{ textAlign: 'center' }}>
          <div className="auth-header">
            <div className="auth-logo-icon" style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}>
              <CheckCircle2 size={28} strokeWidth={2.5} />
            </div>
            <h1 className="auth-title">Check Your Email</h1>
            <p className="auth-subtitle" style={{ marginTop: '0.5rem' }}>
              We sent a verification link to <strong style={{ color: '#e2e8f0' }}>{registeredEmail}</strong>.
              Open the link to activate your account before signing in.
            </p>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginTop: '1rem' }}>
            <Link to="/login" className="auth-submit-btn" style={{ textDecoration: 'none' }}>
              <span>Go to Sign In</span>
              <ArrowRight size={16} />
            </Link>
            <button
              type="button"
              onClick={handleResend}
              disabled={resending}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '0.375rem',
                fontSize: '0.8125rem',
                color: '#a5b4fc',
                fontWeight: 600,
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                padding: '0.5rem',
              }}
            >
              <RefreshCw size={14} />
              {resending ? 'Sending...' : 'Resend verification email'}
            </button>
          </div>
        </div>
      </div>
    );
  }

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
            <h1 className="auth-title">Create an Account</h1>
          </div>
          <p className="auth-subtitle">Start managing your personal finances with FinSight</p>
        </div>

        {/* Error Alert */}
        {errorMsg && <div className="auth-error-banner">{errorMsg}</div>}

        {/* Form */}
        <form onSubmit={handleRegister} className="auth-form">
          <div className="form-group">
            <label className="form-label">Full Name *</label>
            <div className="input-wrapper">
              <span className="input-icon-left">
                <User size={16} />
              </span>
              <input
                type="text"
                name="full_name"
                value={form.full_name}
                onChange={handleInput}
                placeholder="e.g. Alex Johnson"
                className="auth-input"
                autoComplete="name"
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Email Address *</label>
            <div className="input-wrapper">
              <span className="input-icon-left">
                <Mail size={16} />
              </span>
              <input
                type="email"
                name="email"
                value={form.email}
                onChange={handleInput}
                placeholder="your.email@example.com"
                className="auth-input"
                autoComplete="email"
              />
            </div>
          </div>

          <div className="form-grid-2">
            <div className="form-group">
              <label className="form-label">Password *</label>
              <div className="input-wrapper">
                <span className="input-icon-left">
                  <Lock size={15} />
                </span>
                <input
                  type={showPassword ? 'text' : 'password'}
                  name="password"
                  value={form.password}
                  onChange={handleInput}
                  placeholder="Min. 8 chars"
                  className="auth-input"
                  style={{ paddingRight: '0.75rem' }}
                  autoComplete="new-password"
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Confirm Password *</label>
              <div className="input-wrapper">
                <span className="input-icon-left">
                  <Lock size={15} />
                </span>
                <input
                  type={showPassword ? 'text' : 'password'}
                  name="confirm_password"
                  value={form.confirm_password}
                  onChange={handleInput}
                  placeholder="Repeat password"
                  className="auth-input"
                  style={{ paddingRight: '0.75rem' }}
                  autoComplete="new-password"
                />
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '-0.25rem' }}>
            <span style={{ fontSize: '0.6875rem', color: '#94a3b8' }}>
              8+ chars, upper, lower, number & symbol
            </span>
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              style={{ fontSize: '0.75rem', color: '#94a3b8', cursor: 'pointer', background: 'transparent', border: 'none' }}
            >
              {showPassword ? 'Hide' : 'Show'}
            </button>
          </div>

          <button type="submit" disabled={submitting} className="auth-submit-btn">
            {submitting ? (
              'Creating account...'
            ) : (
              <>
                <span>Create Free Account</span>
                <ArrowRight size={16} />
              </>
            )}
          </button>
        </form>

        <div className="auth-footer">
          Already have an account?
          <Link to="/login" className="auth-link">
            Sign In
          </Link>
        </div>
      </div>
    </div>
  );
};

export default Register;
