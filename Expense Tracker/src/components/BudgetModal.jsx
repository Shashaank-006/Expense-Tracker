import React, { useState, useEffect } from 'react';
import { Modal } from './Modal';
import { useFinance } from '../context/FinanceContext';
import { Target, Layers } from 'lucide-react';

export const BudgetModal = ({
  isOpen,
  onClose,
  budgetToEdit = null,
}) => {
  const { saveBudgetItem, expenseCategories, currencySymbol, selectedMonth } = useFinance();

  const [category, setCategory] = useState('');
  const [amount, setAmount] = useState('');
  const [isOverall, setIsOverall] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (budgetToEdit) {
      if (!budgetToEdit.category) {
        setIsOverall(true);
        setCategory('');
      } else {
        setIsOverall(false);
        setCategory(budgetToEdit.category);
      }
      setAmount(budgetToEdit.amount || '');
    } else {
      setIsOverall(false);
      setCategory('groceries');
      setAmount('');
    }
    setError('');
  }, [budgetToEdit, isOpen]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!amount || isNaN(amount) || Number(amount) <= 0) {
      setError('Please enter a valid budget target amount greater than 0');
      return;
    }

    setSubmitting(true);
    try {
      await saveBudgetItem({
        category: isOverall ? null : category,
        amount: parseFloat(amount),
        month: selectedMonth,
      });
      onClose();
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={budgetToEdit ? 'Edit Budget Target' : 'Set Monthly Budget'}
    >
      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        {/* Scope Type */}
        <div className="modal-tabs-row">
          <button
            type="button"
            onClick={() => setIsOverall(false)}
            className={`modal-tab-btn ${!isOverall ? 'active' : ''}`}
          >
            <Layers size={16} />
            Category Budget
          </button>
          <button
            type="button"
            onClick={() => setIsOverall(true)}
            className={`modal-tab-btn ${isOverall ? 'active' : ''}`}
          >
            <Target size={16} />
            Overall Monthly Cap
          </button>
        </div>

        {/* Category Selector (if not overall) */}
        {!isOverall && (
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
              {expenseCategories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Budget Limit Amount */}
        <div className="form-group">
          <label className="form-label">
            Target Limit for {selectedMonth}
          </label>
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
                setError('');
              }}
              placeholder="e.g. 15000"
              className="auth-input"
              style={{
                fontSize: '1.25rem',
                fontWeight: 800,
                paddingLeft: '2.5rem',
                background: 'var(--bg-input)',
                borderColor: error ? 'var(--rose-500)' : 'var(--border-card)',
                color: 'var(--text-title)',
              }}
            />
          </div>
          {error && (
            <span style={{ fontSize: '0.75rem', color: 'var(--rose-500)', fontWeight: 600 }}>
              {error}
            </span>
          )}
        </div>

        {/* Action Buttons */}
        <div className="modal-footer-btns">
          <button type="button" onClick={onClose} className="btn-secondary">
            Cancel
          </button>
          <button type="submit" disabled={submitting} className="btn-primary">
            {submitting ? 'Saving...' : 'Set Budget'}
          </button>
        </div>
      </form>
    </Modal>
  );
};

export default BudgetModal;
