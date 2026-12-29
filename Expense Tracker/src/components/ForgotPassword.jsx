import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound, Mail, ArrowRight, CheckCircle2 } from 'lucide-react';
import { forgotPassword } from '../api';
import { useToast } from '../context/ToastContext';

export const ForgotPassword = () => {
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const { error } = useToast();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email.trim()) {
      setErrorMsg('Please enter your email address.');
      return;
    }

    setSubmitting(true);
    setErrorMsg('');
    try {
      await forgotPassword({ email: email.trim().toLowerCase() });
      setSubmitted(true);
    } catch (err) {
      const msg = err.response?.data?.detail || 'Unable to process password reset request.';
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
        {submitted ? (
          <div style={{ textAlign: 'center' }}>
            <div className="auth-header">
              <div className="auth-logo-icon" style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}>
                <CheckCircle2 size={28} />
              </div>
              <h1 className="auth-title">Reset Link Sent</h1>
              <p className="auth-subtitle">
                If an account exists for <strong style={{ color: '#e2e8f0' }}>{email}</strong>,
                we've sent a password reset link. Check your inbox and spam folder.
              </p>
            </div>
            <Link to="/login" className="auth-submit-btn" style={{ textDecoration: 'none', marginTop: '1rem' }}>
              <span>Return to Sign In</span>
              <ArrowRight size={16} />
            </Link>
          </div>
        ) : (
          <>
            <div className="auth-header">
              <div className="auth-logo-icon">
                <KeyRound size={28} />
              </div>
              <h1 className="auth-title">Forgot Password?</h1>
              <p className="auth-subtitle">Enter your account email and we'll send you a reset link.</p>
            </div>

            {errorMsg && <div className="auth-error-banner">{errorMsg}</div>}

            <form onSubmit={handleSubmit} className="auth-form">
              <div className="form-group">
                <label className="form-label">Email Address</label>
                <div className="input-wrapper">
                  <span className="input-icon-left">
                    <Mail size={16} />
                  </span>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="auth-input"
                    autoComplete="email"
                  />
                </div>
              </div>

              <button type="submit" disabled={submitting} className="auth-submit-btn">
                {submitting ? (
                  'Sending link...'
                ) : (
                  <>
                    <span>Send Reset Link</span>
                    <ArrowRight size={16} />
                  </>
                )}
              </button>
            </form>

            <div className="auth-footer">
              Remember your password?
              <Link to="/login" className="auth-link">Sign In</Link>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default ForgotPassword;
