import React, { useState, useEffect, useRef } from 'react';
import { Modal } from './Modal';
import { useFinance } from '../context/FinanceContext';
import {
  ArrowUpRight,
  ArrowDownLeft,
  UploadCloud,
  FileText,
  Image as ImageIcon,
  Trash2,
  X,
  ExternalLink,
  Paperclip,
} from 'lucide-react';
import confetti from 'canvas-confetti';

export const TransactionModal = ({
  isOpen,
  onClose,
  initialType = 'expense',
  transactionToEdit = null,
}) => {
  const {
    addExpenseItem,
    updateExpenseItem,
    addIncomeItem,
    updateIncomeItem,
    expenseCategories,
    incomeCategories,
    currencySymbol,
  } = useFinance();

  const isEdit = !!transactionToEdit;
  const [type, setType] = useState(initialType);
  const [title, setTitle] = useState('');
  const [amount, setAmount] = useState('');
  const [category, setCategory] = useState('');
  const [date, setDate] = useState(() => new Date().toISOString().split('T')[0]);
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({});

  // Receipt & Attachment States
  const [receiptFile, setReceiptFile] = useState(null);
  const [receiptPreview, setReceiptPreview] = useState(null);
  const [existingReceipt, setExistingReceipt] = useState(null);
  const [clearReceipt, setClearReceipt] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (transactionToEdit) {
      setType(transactionToEdit.type || 'expense');
      setTitle(transactionToEdit.title || '');
      setAmount(transactionToEdit.amount || '');
      setCategory(transactionToEdit.category || '');
      setDate(
        transactionToEdit.date
          ? transactionToEdit.date.split('T')[0]
          : new Date().toISOString().split('T')[0]
      );
      setDescription(transactionToEdit.description || '');
      setExistingReceipt(transactionToEdit.receipt || null);
    } else {
      setType(initialType);
      setTitle('');
      setAmount('');
      setCategory(initialType === 'income' ? 'Salary' : 'groceries');
      setDate(new Date().toISOString().split('T')[0]);
      setDescription('');
      setExistingReceipt(null);
    }
    setReceiptFile(null);
    setReceiptPreview(null);
    setClearReceipt(false);
    setIsDragging(false);
    setErrors({});
  }, [transactionToEdit, initialType, isOpen]);

  // Clean up object URL when component unmounts or preview changes
  useEffect(() => {
    return () => {
      if (receiptPreview) {
        URL.revokeObjectURL(receiptPreview);
      }
    };
  }, [receiptPreview]);

  const categories = type === 'expense' ? expenseCategories : incomeCategories;

  const handleFileSelect = (selectedFile) => {
    if (!selectedFile) return;

    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp', 'application/pdf'];
    const maxSizeBytes = 5 * 1024 * 1024; // 5 MB

    const ext = selectedFile.name.split('.').pop()?.toLowerCase();
    const isAllowedExt = ['jpg', 'jpeg', 'png', 'webp', 'pdf'].includes(ext);

    if (!isAllowedExt && !allowedTypes.includes(selectedFile.type)) {
      setErrors((prev) => ({
        ...prev,
        receipt: 'Unsupported file format. Please upload JPG, PNG, WEBP, or PDF.',
      }));
      return;
    }

    if (selectedFile.size > maxSizeBytes) {
      setErrors((prev) => ({
        ...prev,
        receipt: `File size exceeds 5MB (${(selectedFile.size / (1024 * 1024)).toFixed(1)}MB). Please choose a smaller file.`,
      }));
      return;
    }

    setErrors((prev) => ({ ...prev, receipt: '' }));
    setReceiptFile(selectedFile);
    setClearReceipt(false);

    if (selectedFile.type.startsWith('image/') || ['jpg', 'jpeg', 'png', 'webp'].includes(ext)) {
      setReceiptPreview(URL.createObjectURL(selectedFile));
    } else {
      setReceiptPreview(null);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const handleRemoveReceiptFile = () => {
    if (receiptPreview) {
      URL.revokeObjectURL(receiptPreview);
    }
    setReceiptFile(null);
    setReceiptPreview(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleRemoveExistingReceipt = () => {
    setExistingReceipt(null);
    setClearReceipt(true);
  };

  const validate = () => {
    const errs = {};
    if (!title.trim()) errs.title = 'Title / name is required';
    if (!amount || isNaN(amount) || Number(amount) <= 0) {
      errs.amount = 'Please enter a valid amount greater than 0';
    }
    if (!category) errs.category = 'Please select a category';
    if (!date) errs.date = 'Please select a date';
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setSubmitting(true);

    let payload;
    if (receiptFile || clearReceipt) {
      const formData = new FormData();
      formData.append('title', title.trim());
      formData.append('amount', parseFloat(amount));
      formData.append('category', category);
      formData.append('date', date);
      formData.append('description', description.trim());
      if (receiptFile) {
        formData.append('receipt', receiptFile);
      } else if (clearReceipt) {
        formData.append('clear_receipt', 'true');
      }
      payload = formData;
    } else {
      payload = {
        title: title.trim(),
        amount: parseFloat(amount),
        category,
        date,
        description: description.trim(),
      };
    }

    try {
      if (isEdit) {
        if (type === 'income') {
          await updateIncomeItem(transactionToEdit.id, payload);
        } else {
          await updateExpenseItem(transactionToEdit.id, payload);
        }
      } else {
        if (type === 'income') {
          await addIncomeItem(payload);
          confetti({
            particleCount: 50,
            spread: 60,
            origin: { y: 0.8 },
          });
        } else {
          await addExpenseItem(payload);
        }
      }
      onClose();
    } catch (err) {
      console.error(err);
      const receiptErr =
        err.response?.data?.receipt || err.response?.data?.detail?.receipt;
      if (receiptErr) {
        setErrors((prev) => ({
          ...prev,
          receipt: Array.isArray(receiptErr) ? receiptErr[0] : String(receiptErr),
        }));
      }
    } finally {
      setSubmitting(false);
    }
  };

  const isExistingPdf = existingReceipt && existingReceipt.toLowerCase().split('?')[0].endsWith('.pdf');

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? `Edit ${type === 'income' ? 'Income' : 'Expense'}` : 'New Transaction'}
      maxWidth="560px"
    >
      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        {/* Type tabs (if not editing) */}
        {!isEdit && (
          <div className="modal-tabs-row">
            <button
              type="button"
              onClick={() => {
                setType('expense');
                setCategory('groceries');
              }}
              className={`modal-tab-btn ${type === 'expense' ? 'active' : ''}`}
            >
              <ArrowDownLeft size={16} style={{ color: 'var(--rose-500)' }} />
              Expense
            </button>
            <button
              type="button"
              onClick={() => {
                setType('income');
                setCategory('Salary');
              }}
              className={`modal-tab-btn ${type === 'income' ? 'active' : ''}`}
            >
              <ArrowUpRight size={16} style={{ color: 'var(--emerald-500)' }} />
              Income
            </button>
          </div>
        )}

        {/* Amount */}
        <div className="form-group">
          <label className="form-label">Amount</label>
          <div className="input-wrapper">
            <span
              style={{
                position: 'absolute',
                left: '1rem',
                fontSize: '1.125rem',
                fontWeight: 700,
                color: 'var(--text-muted)',
              }}
            >
              {currencySymbol}
            </span>
            <input
              type="number"
              step="0.01"
              value={amount}
              onChange={(e) => {
                setAmount(e.target.value);
                if (errors.amount) setErrors((prev) => ({ ...prev, amount: '' }));
              }}
              placeholder="0.00"
              className="auth-input"
              style={{
                fontSize: '1.25rem',
                fontWeight: 800,
                paddingLeft: '2.5rem',
                background: 'var(--bg-input)',
                borderColor: errors.amount ? 'var(--rose-500)' : 'var(--border-card)',
                color: 'var(--text-title)',
              }}
            />
          </div>
          {errors.amount && (
            <span style={{ fontSize: '0.75rem', color: 'var(--rose-500)', fontWeight: 600 }}>
              {errors.amount}
            </span>
          )}
        </div>

        {/* Title */}
        <div className="form-group">
          <label className="form-label">Title / Description</label>
          <input
            type="text"
            value={title}
            onChange={(e) => {
              setTitle(e.target.value);
              if (errors.title) setErrors((prev) => ({ ...prev, title: '' }));
            }}
            placeholder={type === 'expense' ? 'e.g., Grocery Shopping' : 'e.g., Monthly Salary'}
            className="auth-input"
            style={{
              paddingLeft: '1rem',
              background: 'var(--bg-input)',
              borderColor: errors.title ? 'var(--rose-500)' : 'var(--border-card)',
              color: 'var(--text-title)',
            }}
          />
          {errors.title && (
            <span style={{ fontSize: '0.75rem', color: 'var(--rose-500)', fontWeight: 600 }}>
              {errors.title}
            </span>
          )}
        </div>

        {/* Category */}
        <div className="form-group">
          <label className="form-label">Category</label>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="auth-input"
            style={{
              paddingLeft: '1rem',
              background: 'var(--bg-input)',
              borderColor: 'var(--border-card)',
              color: 'var(--text-title)',
              cursor: 'pointer',
            }}
          >
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {cat.name}
              </option>
            ))}
          </select>
        </div>

        {/* Date */}
        <div className="form-group">
          <label className="form-label">Date</label>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="auth-input"
            style={{
              paddingLeft: '1rem',
              background: 'var(--bg-input)',
              borderColor: 'var(--border-card)',
              color: 'var(--text-title)',
            }}
          />
        </div>

        {/* Notes */}
        <div className="form-group">
          <label className="form-label">Notes (Optional)</label>
          <textarea
            rows="2"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Add extra details..."
            className="auth-input"
            style={{
              padding: '0.75rem 1rem',
              background: 'var(--bg-input)',
              borderColor: 'var(--border-card)',
              color: 'var(--text-title)',
              resize: 'vertical',
            }}
          />
        </div>

        {/* Receipt / Invoice Attachment */}
        <div className="form-group">
          <label className="form-label" style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
            <Paperclip size={14} style={{ color: 'var(--periwinkle-dark)' }} />
            Receipt or Invoice (Optional)
          </label>

          {/* Hidden File Input */}
          <input
            ref={fileInputRef}
            type="file"
            accept=".jpg,.jpeg,.png,.webp,.pdf,image/jpeg,image/png,image/webp,application/pdf"
            onChange={(e) => handleFileSelect(e.target.files?.[0])}
            style={{ display: 'none' }}
          />

          {/* Case 1: Newly selected file */}
          {receiptFile ? (
            <div
              className="file-preview-card"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0.75rem 1rem',
                borderRadius: '0.75rem',
                background: 'var(--bg-input)',
                border: '1px solid var(--periwinkle-primary)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', overflow: 'hidden' }}>
                {receiptPreview ? (
                  <img
                    src={receiptPreview}
                    alt="Receipt preview"
                    style={{
                      width: '3rem',
                      height: '3rem',
                      borderRadius: '0.5rem',
                      objectFit: 'cover',
                      border: '1px solid var(--border-card)',
                      flexShrink: 0,
                    }}
                  />
                ) : (
                  <div
                    style={{
                      width: '3rem',
                      height: '3rem',
                      borderRadius: '0.5rem',
                      background: 'rgba(239, 68, 68, 0.12)',
                      color: '#ef4444',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <FileText size={22} />
                  </div>
                )}
                <div style={{ minWidth: 0 }}>
                  <p
                    style={{
                      fontSize: '0.8125rem',
                      fontWeight: 700,
                      color: 'var(--text-title)',
                      margin: 0,
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                    }}
                  >
                    {receiptFile.name}
                  </p>
                  <p style={{ fontSize: '0.6875rem', color: 'var(--text-muted)', margin: '0.125rem 0 0' }}>
                    {(receiptFile.size / 1024).toFixed(0)} KB • Ready to upload
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={handleRemoveReceiptFile}
                style={{
                  padding: '0.375rem',
                  borderRadius: '0.375rem',
                  color: 'var(--rose-500)',
                  background: 'transparent',
                  border: 'none',
                  cursor: 'pointer',
                }}
                title="Remove file"
              >
                <X size={18} />
              </button>
            </div>
          ) : existingReceipt && !clearReceipt ? (
            /* Case 2: Existing attachment on record */
            <div
              className="file-preview-card"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0.75rem 1rem',
                borderRadius: '0.75rem',
                background: 'var(--bg-input)',
                border: '1px solid var(--border-card)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', overflow: 'hidden' }}>
                <div
                  style={{
                    width: '3rem',
                    height: '3rem',
                    borderRadius: '0.5rem',
                    background: isExistingPdf ? 'rgba(239, 68, 68, 0.12)' : 'var(--periwinkle-bg)',
                    color: isExistingPdf ? '#ef4444' : 'var(--periwinkle-dark)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0,
                  }}
                >
                  {isExistingPdf ? <FileText size={22} /> : <ImageIcon size={22} />}
                </div>
                <div style={{ minWidth: 0 }}>
                  <p
                    style={{
                      fontSize: '0.8125rem',
                      fontWeight: 700,
                      color: 'var(--text-title)',
                      margin: 0,
                    }}
                  >
                    Attached Receipt
                  </p>
                  <a
                    href={existingReceipt}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      fontSize: '0.6875rem',
                      color: 'var(--periwinkle-primary)',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '0.25rem',
                      marginTop: '0.125rem',
                      textDecoration: 'none',
                      fontWeight: 600,
                    }}
                  >
                    <span>View current receipt</span>
                    <ExternalLink size={11} />
                  </a>
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="btn-secondary"
                  style={{ padding: '0.375rem 0.625rem', fontSize: '0.6875rem' }}
                >
                  Replace
                </button>
                <button
                  type="button"
                  onClick={handleRemoveExistingReceipt}
                  style={{
                    padding: '0.375rem',
                    borderRadius: '0.375rem',
                    color: 'var(--rose-500)',
                    background: 'transparent',
                    border: 'none',
                    cursor: 'pointer',
                  }}
                  title="Remove receipt"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ) : (
            /* Case 3: Empty dropzone */
            <div>
              <div
                className={`file-dropzone ${isDragging ? 'dragging' : ''}`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
              >
                <div
                  style={{
                    width: '2.5rem',
                    height: '2.5rem',
                    borderRadius: '50%',
                    background: 'var(--periwinkle-bg)',
                    color: 'var(--periwinkle-dark)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  <UploadCloud size={20} />
                </div>
                <div>
                  <p style={{ fontSize: '0.8125rem', fontWeight: 700, color: 'var(--text-title)', margin: 0 }}>
                    Click to upload or drag & drop
                  </p>
                  <p style={{ fontSize: '0.6875rem', color: 'var(--text-muted)', margin: '0.25rem 0 0' }}>
                    JPG, PNG, WEBP or PDF (max 5MB)
                  </p>
                </div>
              </div>
              {clearReceipt && (
                <p style={{ fontSize: '0.6875rem', color: 'var(--amber-500)', marginTop: '0.375rem', fontWeight: 600 }}>
                  * Existing receipt will be removed upon saving.
                </p>
              )}
            </div>
          )}

          {errors.receipt && (
            <span style={{ fontSize: '0.75rem', color: 'var(--rose-500)', fontWeight: 600, marginTop: '0.375rem', display: 'block' }}>
              {errors.receipt}
            </span>
          )}
        </div>

        {/* Action Buttons */}
        <div className="modal-footer-btns">
          <button type="button" onClick={onClose} className="btn-secondary">
            Cancel
          </button>
          <button type="submit" disabled={submitting} className="btn-primary">
            {submitting ? 'Saving...' : isEdit ? 'Save Changes' : type === 'income' ? '+ Add Income' : '+ Add Expense'}
          </button>
        </div>
      </form>
    </Modal>
  );
};

export default TransactionModal;
