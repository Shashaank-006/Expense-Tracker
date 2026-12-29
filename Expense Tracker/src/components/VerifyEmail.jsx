import React, { useEffect, useState, useRef } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CheckCircle2, AlertCircle, Loader2, ArrowRight, Mail, RefreshCw } from 'lucide-react';
import { verifyEmail, resendVerification } from '../api';
import { useToast } from '../context/ToastContext';

export const VerifyEmail = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') || '';
  const calledRef = useRef(false);

  const [status, setStatus] = useState(token ? 'verifying' : 'missing');
  const [message, setMessage] = useState('');
  const [resendEmail, setResendEmail] = useState('');
  const [resending, setResending] = useState(false);

  const { success, error } = useToast();

  useEffect(() => {
    if (!token || calledRef.current) return;
    calledRef.current = true;

    const runVerification = async () => {
      try {
        const res = await verifyEmail({ token });
        setStatus('success');
        setMessage(res.data?.message || 'Your email has been verified successfully.');
      } catch (err) {
        setStatus('error');
        setMessage(
          err.response?.data?.detail ||
            'This verification link is invalid or has expired.'
        );
      }
    };

    runVerification();
  }, [token]);

  const handleResend = async (e) => {
    e.preventDefault();
    if (!resendEmail.trim()) return;
    setResending(true);
    try {
      const res = await resendVerification({ email: resendEmail.trim().toLowerCase() });
      success(res.data?.message || 'If an unverified account exists, a new link has been sent.');
      setResendEmail('');
    } catch (err) {
      error(err.response?.data?.detail || 'Could not resend verification email.');
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="auth-page-container">
      <div className="auth-orb-1"></div>
      <div className="auth-orb-2"></div>

      <div className="auth-card" style={{ textAlign: 'center' }}>
        {status === 'verifying' && (
          <div className="auth-header">
            <div className="auth-logo-icon">
              <Loader2 size={28} className="animate-spin" />
            </div>
            <h1 className="auth-title">Verifying Email...</h1>
            <p className="auth-subtitle">Please wait while we confirm your email address.</p>
          </div>
        )}

        {status === 'success' && (
          <>
            <div className="auth-header">
              <div className="auth-logo-icon" style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}>
                <CheckCircle2 size={28} />
              </div>
              <h1 className="auth-title">Email Verified!</h1>
              <p className="auth-subtitle">{message}</p>
            </div>
            <Link to="/login" className="auth-submit-btn" style={{ textDecoration: 'none', marginTop: '1rem' }}>
              <span>Sign In Now</span>
              <ArrowRight size={16} />
            </Link>
          </>
        )}

        {(status === 'error' || status === 'missing') && (
          <>
            <div className="auth-header">
              <div className="auth-logo-icon" style={{ background: 'linear-gradient(135deg, #ef4444, #dc2626)' }}>
                <AlertCircle size={28} />
              </div>
              <h1 className="auth-title">Verification Failed</h1>
              <p className="auth-subtitle">
                {message || 'No verification token was provided in the link.'}
              </p>
            </div>

            <form onSubmit={handleResend} className="auth-form" style={{ marginTop: '1rem', textAlign: 'left' }}>
              <div className="form-group">
                <label className="form-label">Need a new verification link?</label>
                <div className="input-wrapper">
                  <span className="input-icon-left">
                    <Mail size={16} />
                  </span>
                  <input
                    type="email"
                    required
                    value={resendEmail}
                    onChange={(e) => setResendEmail(e.target.value)}
                    placeholder="Enter your email address"
                    className="auth-input"
                  />
                </div>
              </div>
              <button type="submit" disabled={resending} className="auth-submit-btn">
                <RefreshCw size={15} />
                <span>{resending ? 'Sending...' : 'Resend Verification Email'}</span>
              </button>
            </form>

            <div className="auth-footer">
              <Link to="/login" className="auth-link">Back to Sign In</Link>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default VerifyEmail;
