import React, { useState } from 'react';
import {
  Target,
  Plus,
  Edit2,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  TrendingUp,
} from 'lucide-react';
import { useFinance } from './context/FinanceContext';
import { CategoryBadge } from './components/CategoryBadge';
import { BudgetModal } from './components/BudgetModal';
import { ConfirmModal } from './components/ConfirmModal';
import { StatCard } from './components/StatCard';

export const Budgets = () => {
  const {
    budgetOverview,
    selectedMonth,
    formatCurrency,
    removeBudgetItem,
    summary,
  } = useFinance();

  const [budgetModalOpen, setBudgetModalOpen] = useState(false);
  const [budgetToEdit, setBudgetToEdit] = useState(null);

  const [confirmModalOpen, setConfirmModalOpen] = useState(false);
  const [budgetToDelete, setBudgetToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const handleOpenAdd = () => {
    setBudgetToEdit(null);
    setBudgetModalOpen(true);
  };

  const handleOpenEdit = (b) => {
    setBudgetToEdit(b);
    setBudgetModalOpen(true);
  };

  const handleOpenDelete = (b) => {
    setBudgetToDelete(b);
    setConfirmModalOpen(true);
  };

  const handleConfirmDelete = async () => {
    if (!budgetToDelete) return;
    setDeleting(true);
    try {
      await removeBudgetItem(budgetToDelete.id);
      setConfirmModalOpen(false);
      setBudgetToDelete(null);
    } catch (err) {
      console.error(err);
    } finally {
      setDeleting(false);
    }
  };

  const overall = budgetOverview?.overall;
  const categoryBudgets = budgetOverview?.categories || [];

  const totalCategoryAllocated = categoryBudgets.reduce((sum, b) => sum + b.amount, 0);
  const totalCategorySpent = categoryBudgets.reduce((sum, b) => sum + b.spent, 0);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-title)' }}>
            Budget Management
          </h2>
          <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
            Set spending limits and prevent overspending for {selectedMonth}
          </p>
        </div>

        <button
          onClick={handleOpenAdd}
          className="btn-primary"
          style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}
        >
          <Plus size={16} strokeWidth={2.5} />
          Set Budget Limit
        </button>
      </div>

      {/* Overview Stat Cards */}
      <div className="dashboard-grid-4" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))' }}>
        <StatCard
          title="Total Budget Target"
          value={formatCurrency(overall ? overall.amount : totalCategoryAllocated)}
          subtitle={`For ${selectedMonth}`}
          icon={Target}
          colorScheme="purple"
        />
        <StatCard
          title="Actual Spent"
          value={formatCurrency(summary.month_expense)}
          subtitle="Total month outflows"
          icon={TrendingUp}
          colorScheme="rose"
        />
        <StatCard
          title="Remaining Budget"
          value={formatCurrency(
            overall ? overall.remaining : totalCategoryAllocated - totalCategorySpent
          )}
          subtitle="Available to spend safely"
          icon={CheckCircle2}
          colorScheme={
            (overall ? overall.remaining : totalCategoryAllocated - totalCategorySpent) >= 0
              ? 'emerald'
              : 'rose'
          }
        />
      </div>

      {/* Overall Monthly Budget Ceiling Card */}
      {overall && (
        <div
          className="content-card"
          style={{
            background: 'linear-gradient(135deg, var(--periwinkle-bg) 0%, var(--bg-card) 100%)',
            borderColor: 'rgba(139, 159, 232, 0.3)',
            display: 'flex',
            flexDirection: 'column',
            gap: '1rem',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <div
                style={{
                  width: '2.5rem',
                  height: '2.5rem',
                  borderRadius: '0.75rem',
                  background: 'var(--periwinkle-bg)',
                  color: 'var(--periwinkle-primary)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <Target size={22} />
              </div>
              <div>
                <h3 style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--text-title)' }}>
                  Overall Monthly Spending Ceiling
                </h3>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  Total spending limit cap for all categories combined
                </p>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '0.375rem' }}>
              <button
                onClick={() => handleOpenEdit(overall)}
                style={{ padding: '0.375rem', borderRadius: '0.375rem', color: 'var(--text-muted)', cursor: 'pointer' }}
                title="Edit"
              >
                <Edit2 size={16} />
              </button>
              <button
                onClick={() => handleOpenDelete(overall)}
                style={{ padding: '0.375rem', borderRadius: '0.375rem', color: 'var(--rose-500)', cursor: 'pointer' }}
                title="Remove"
              >
                <Trash2 size={16} />
              </button>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', fontWeight: 700 }}>
              <span style={{ color: 'var(--text-body)' }}>
                Spent: {formatCurrency(overall.spent)} of {formatCurrency(overall.amount)}
              </span>
              <span style={{ color: overall.percentage > 100 ? 'var(--rose-500)' : 'var(--primary-500)' }}>
                {overall.percentage}% Utilized
              </span>
            </div>

            <div style={{ width: '100%', background: 'var(--bg-input)', borderRadius: '9999px', height: '0.75rem', overflow: 'hidden' }}>
              <div
                style={{
                  height: '100%',
                  borderRadius: '9999px',
                  width: `${Math.min(overall.percentage, 100)}%`,
                  background: overall.percentage > 100 ? 'var(--rose-500)' : 'var(--primary-600)',
                  transition: 'width 0.4s ease',
                }}
              />
            </div>
          </div>

          {overall.percentage > 100 && (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem',
                padding: '0.75rem',
                borderRadius: '0.75rem',
                background: 'var(--rose-bg)',
                color: 'var(--rose-500)',
                fontSize: '0.75rem',
                fontWeight: 600,
              }}
            >
              <AlertTriangle size={16} />
              <span>
                Warning: You have exceeded your overall monthly budget by{' '}
                <strong>{formatCurrency(Math.abs(overall.remaining))}</strong>!
              </span>
            </div>
          )}
        </div>
      )}

      {/* Category Budgets Grid */}
      <div>
        <h3 style={{ fontSize: '1.125rem', fontWeight: 800, color: 'var(--text-title)', marginBottom: '1rem' }}>
          Category Budgets ({categoryBudgets.length})
        </h3>

        {categoryBudgets.length > 0 ? (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '1rem' }}>
            {categoryBudgets.map((b) => {
              const isOver = b.percentage > 100;
              const isNear = b.percentage > 80 && !isOver;

              return (
                <div key={b.id} className="content-card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <CategoryBadge category={b.category} size="md" />
                    <div style={{ display: 'flex', gap: '0.25rem' }}>
                      <button
                        onClick={() => handleOpenEdit(b)}
                        style={{ padding: '0.375rem', color: 'var(--text-muted)', cursor: 'pointer' }}
                      >
                        <Edit2 size={14} />
                      </button>
                      <button
                        onClick={() => handleOpenDelete(b)}
                        style={{ padding: '0.375rem', color: 'var(--rose-500)', cursor: 'pointer' }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.375rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem' }}>
                      <span style={{ color: 'var(--text-muted)' }}>Spent:</span>
                      <span style={{ fontWeight: 700, color: 'var(--text-title)' }}>
                        {formatCurrency(b.spent)} / {formatCurrency(b.amount)}
                      </span>
                    </div>

                    <div style={{ width: '100%', background: 'var(--bg-input)', borderRadius: '9999px', height: '0.5rem', overflow: 'hidden' }}>
                      <div
                        style={{
                          height: '100%',
                          borderRadius: '9999px',
                          width: `${Math.min(b.percentage, 100)}%`,
                          background: isOver ? 'var(--rose-500)' : isNear ? 'var(--amber-500)' : 'var(--emerald-500)',
                        }}
                      />
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.6875rem', paddingTop: '0.25rem' }}>
                      <span style={{ fontWeight: 700, color: isOver ? 'var(--rose-500)' : 'var(--text-muted)' }}>
                        {b.percentage}% used
                      </span>
                      <span style={{ fontWeight: 700, color: b.remaining < 0 ? 'var(--rose-500)' : 'var(--emerald-500)' }}>
                        {b.remaining < 0 ? `Over by ${formatCurrency(Math.abs(b.remaining))}` : `Left: ${formatCurrency(b.remaining)}`}
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="content-card" style={{ padding: '3.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
            <Target size={40} style={{ margin: '0 auto 0.75rem', opacity: 0.5 }} />
            <p style={{ fontWeight: 700, color: 'var(--text-title)' }}>No category budgets for this month</p>
          </div>
        )}
      </div>

      {/* Modals */}
      <BudgetModal
        isOpen={budgetModalOpen}
        onClose={() => setBudgetModalOpen(false)}
        budgetToEdit={budgetToEdit}
      />

      <ConfirmModal
        isOpen={confirmModalOpen}
        onClose={() => setConfirmModalOpen(false)}
        onConfirm={handleConfirmDelete}
        title="Delete Budget Target"
        message="Are you sure you want to remove this budget target?"
        confirmText="Remove"
        loading={deleting}
      />
    </div>
  );
};

export default Budgets;
