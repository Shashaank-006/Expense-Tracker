import React from 'react';
import { Modal } from './Modal';
import { AlertTriangle } from 'lucide-react';

export const ConfirmModal = ({
  isOpen,
  onClose,
  onConfirm,
  title = 'Confirm Action',
  message = 'Are you sure you want to delete this item? This action cannot be undone.',
  confirmText = 'Delete',
  cancelText = 'Cancel',
  danger = true,
  loading = false,
}) => {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title={title} maxWidth="420px">
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.875rem' }}>
          <div
            style={{
              padding: '0.625rem',
              borderRadius: '0.75rem',
              background: 'var(--rose-bg)',
              color: 'var(--rose-500)',
              flexShrink: 0,
            }}
          >
            <AlertTriangle size={22} />
          </div>
          <p style={{ fontSize: '0.875rem', color: 'var(--text-body)', lineHeight: 1.5, paddingTop: '0.25rem' }}>
            {message}
          </p>
        </div>

        <div className="modal-footer-btns">
          <button
            type="button"
            onClick={onClose}
            disabled={loading}
            className="btn-secondary"
          >
            {cancelText}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={loading}
            className="btn-primary"
            style={{
              background: danger ? 'var(--rose-500)' : 'var(--primary-600)',
              boxShadow: danger
                ? '0 4px 12px rgba(244, 63, 94, 0.3)'
                : '0 4px 12px rgba(79, 70, 229, 0.3)',
            }}
          >
            {loading ? 'Deleting...' : confirmText}
          </button>
        </div>
      </div>
    </Modal>
  );
};

export default ConfirmModal;
