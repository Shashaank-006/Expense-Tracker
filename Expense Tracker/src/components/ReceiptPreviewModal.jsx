import React, { useEffect, useState } from 'react';
import { X, Download, ExternalLink, FileText, Image as ImageIcon, Loader2 } from 'lucide-react';
import { useFinance } from '../context/FinanceContext';

export const ReceiptPreviewModal = ({ isOpen, onClose, transaction }) => {
  const { formatCurrency } = useFinance();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    if (isOpen) {
      document.body.style.overflow = 'hidden';
      window.addEventListener('keydown', handleKeyDown);
      setLoading(true);
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [isOpen, onClose]);

  if (!isOpen || !transaction || !transaction.receipt) return null;

  const receiptUrl = transaction.receipt;
  const isPdf = receiptUrl.toLowerCase().split('?')[0].endsWith('.pdf');
  const filename = receiptUrl.split('/').pop() || 'receipt';

  const handleDownload = async () => {
    try {
      const response = await fetch(receiptUrl);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${transaction.title.replace(/[^a-zA-Z0-9_-]/g, '_')}_receipt${isPdf ? '.pdf' : ''}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      // Fallback: direct download link or open
      window.open(receiptUrl, '_blank');
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose} style={{ zIndex: 10000 }}>
      <div
        className="modal-box"
        style={{
          maxWidth: '780px',
          width: '95vw',
          maxHeight: '92vh',
          display: 'flex',
          flexDirection: 'column',
          padding: 0,
          overflow: 'hidden',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '1.25rem 1.5rem',
            borderBottom: '1px solid var(--border-card)',
            background: 'var(--bg-card)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div
              style={{
                width: '2.5rem',
                height: '2.5rem',
                borderRadius: '0.625rem',
                background: isPdf ? 'rgba(239, 68, 68, 0.12)' : 'var(--periwinkle-bg)',
                color: isPdf ? '#ef4444' : 'var(--periwinkle-dark)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                flexShrink: 0,
              }}
            >
              {isPdf ? <FileText size={20} /> : <ImageIcon size={20} />}
            </div>
            <div>
              <h3 style={{ fontSize: '1.125rem', fontWeight: 800, color: 'var(--text-title)', margin: 0 }}>
                {transaction.title}
              </h3>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', margin: '0.125rem 0 0' }}>
                <span style={{ fontWeight: 600 }}>{transaction.category}</span> •{' '}
                {new Date(transaction.date).toLocaleDateString('en-US', {
                  month: 'short',
                  day: 'numeric',
                  year: 'numeric',
                })}{' '}
                •{' '}
                <span
                  style={{
                    fontWeight: 700,
                    color: transaction.type === 'income' ? 'var(--emerald-500)' : 'var(--rose-500)',
                  }}
                >
                  {transaction.type === 'income' ? '+' : '-'} {formatCurrency(transaction.amount)}
                </span>
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <button
              onClick={handleDownload}
              className="btn-secondary"
              style={{ padding: '0.5rem 0.75rem', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.375rem' }}
              title="Download Receipt"
            >
              <Download size={15} />
              <span>Download</span>
            </button>
            <a
              href={receiptUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-secondary"
              style={{ padding: '0.5rem 0.75rem', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.375rem', textDecoration: 'none' }}
              title="Open full document in new tab"
            >
              <ExternalLink size={15} />
              <span>Open in New Tab</span>
            </a>
            <button
              onClick={onClose}
              style={{
                padding: '0.5rem',
                borderRadius: '0.5rem',
                color: 'var(--text-muted)',
                cursor: 'pointer',
                background: 'transparent',
                border: 'none',
                display: 'flex',
                alignItems: 'center',
              }}
              aria-label="Close dialog"
            >
              <X size={20} />
            </button>
          </div>
        </div>

        {/* Content Viewer */}
        <div
          style={{
            flex: 1,
            minHeight: '400px',
            maxHeight: 'calc(92vh - 110px)',
            background: 'var(--bg-input)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            overflow: 'auto',
            position: 'relative',
            padding: isPdf ? '0' : '1.5rem',
          }}
        >
          {loading && (
            <div
              style={{
                position: 'absolute',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: '0.5rem',
                color: 'var(--text-muted)',
                fontSize: '0.8125rem',
              }}
            >
              <Loader2 size={28} className="animate-spin text-periwinkle" />
              <span>Loading receipt document...</span>
            </div>
          )}

          {isPdf ? (
            <iframe
              src={`${receiptUrl}#toolbar=1&navpanes=0`}
              title="Receipt PDF"
              onLoad={() => setLoading(false)}
              style={{
                width: '100%',
                height: '560px',
                border: 'none',
                background: '#ffffff',
                display: 'block',
              }}
            />
          ) : (
            <img
              src={receiptUrl}
              alt={`Receipt for ${transaction.title}`}
              onLoad={() => setLoading(false)}
              onError={() => setLoading(false)}
              style={{
                maxWidth: '100%',
                maxHeight: '65vh',
                objectFit: 'contain',
                borderRadius: '0.5rem',
                boxShadow: '0 8px 30px rgba(0, 0, 0, 0.15)',
                display: loading ? 'none' : 'block',
              }}
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default ReceiptPreviewModal;
