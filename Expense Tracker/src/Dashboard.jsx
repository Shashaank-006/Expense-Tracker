import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Wallet,
  ArrowUpRight,
  ArrowDownLeft,
  PiggyBank,
  TrendingUp,
  Receipt,
  Plus,
  ArrowRight,
  Target,
  Sparkles,
  PieChart as PieIcon,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { useFinance } from './context/FinanceContext';
import { useAuth } from './AuthContext';
import { StatCard } from './components/StatCard';
import { CategoryBadge } from './components/CategoryBadge';
import { TransactionModal } from './components/TransactionModal';
import { BudgetModal } from './components/BudgetModal';

export const Dashboard = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const {
    summary,
    categoryExpenses,
    monthlyCashflow,
    budgetOverview,
    transactions,
    selectedMonth,
    formatCurrency,
    initialLoading,
  } = useFinance();

  const [transactionModalOpen, setTransactionModalOpen] = useState(false);
  const [transactionType, setTransactionType] = useState('expense');
  const [budgetModalOpen, setBudgetModalOpen] = useState(false);

  const openAddTransaction = (type = 'expense') => {
    setTransactionType(type);
    setTransactionModalOpen(true);
  };

  const PIE_COLORS = [
    '#8B9FE8',
    '#6FBF9E',
    '#E89999',
    '#E8B04B',
    '#9B8BE8',
    '#6EB5BF',
    '#E88BA8',
    '#8BC4E8',
    '#A28BE8',
    '#7BD4B0',
    '#DDA0DD',
    '#8B8FA3',
  ];

  const CustomBarTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div
          style={{
            padding: '0.75rem',
            background: 'var(--bg-card)',
            border: '1px solid var(--border-card)',
            borderRadius: '0.875rem',
            boxShadow: 'var(--card-shadow)',
            fontSize: '0.75rem',
          }}
        >
          <p style={{ fontWeight: 800, color: 'var(--text-title)', marginBottom: '0.375rem' }}>{label}</p>
          <div style={{ color: 'var(--emerald-500)', display: 'flex', justifyContent: 'space-between', gap: '1rem' }}>
            <span>Income:</span>
            <span style={{ fontWeight: 700 }}>{formatCurrency(payload[0]?.value)}</span>
          </div>
          <div style={{ color: 'var(--rose-500)', display: 'flex', justifyContent: 'space-between', gap: '1rem' }}>
            <span>Expenses:</span>
            <span style={{ fontWeight: 700 }}>{formatCurrency(payload[1]?.value)}</span>
          </div>
        </div>
      );
    }
    return null;
  };

  const CustomPieTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0];
      return (
        <div
          style={{
            padding: '0.75rem',
            background: 'var(--bg-card)',
            border: '1px solid var(--border-card)',
            borderRadius: '0.875rem',
            boxShadow: 'var(--card-shadow)',
            fontSize: '0.75rem',
          }}
        >
          <p style={{ fontWeight: 800, color: 'var(--text-title)' }}>{data.name}</p>
          <div style={{ color: 'var(--text-body)', display: 'flex', justifyContent: 'space-between', gap: '1rem' }}>
            <span>Amount:</span>
            <span style={{ fontWeight: 700 }}>{formatCurrency(data.value)}</span>
          </div>
          <div style={{ color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between', gap: '1rem' }}>
            <span>Share:</span>
            <span style={{ fontWeight: 700 }}>{data.payload.percentage}%</span>
          </div>
        </div>
      );
    }
    return null;
  };

  const recentTxns = transactions.slice(0, 6);
  const pieData = categoryExpenses.map((c, i) => ({
    name: c.category.charAt(0).toUpperCase() + c.category.slice(1),
    value: c.total,
    percentage: c.percentage,
    color: PIE_COLORS[i % PIE_COLORS.length],
  }));

  const overallBudget = budgetOverview?.overall;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Welcome Banner */}
      <div className="welcome-banner">
        <div>
          <div className="welcome-badge">
            <Sparkles size={12} className="welcome-badge-icon" />
            <span>Financial Health Overview</span>
          </div>
          <h2 className="welcome-title">
            Welcome back, {user?.full_name || user?.username}!
          </h2>
          <p className="welcome-desc">
            You've retained{' '}
            <strong className="welcome-highlight">
              {summary.savings_rate > 0 ? `${summary.savings_rate}%` : '0%'}
            </strong>{' '}
            of your income this month. Keep up the great financial discipline!
          </p>
        </div>

        <div className="welcome-actions">
          <button
            onClick={() => openAddTransaction('income')}
            className="welcome-btn-secondary"
          >
            <ArrowUpRight size={16} />
            <span>+ Income</span>
          </button>
          <button
            onClick={() => openAddTransaction('expense')}
            className="welcome-btn-primary"
          >
            <ArrowDownLeft size={16} strokeWidth={2.5} />
            <span>+ Expense</span>
          </button>
        </div>
      </div>

      {/* 4 Stat Cards */}
      <div className="dashboard-grid-4">
        <StatCard
          title="Total Net Balance"
          value={formatCurrency(summary.total_balance)}
          subtitle="All-time retained net wealth"
          icon={Wallet}
          colorScheme={summary.total_balance >= 0 ? 'emerald' : 'rose'}
        />
        <StatCard
          title={`Income (${selectedMonth})`}
          value={formatCurrency(summary.month_income)}
          subtitle="Monthly cash inflows"
          icon={ArrowUpRight}
          colorScheme="emerald"
        />
        <StatCard
          title={`Expenses (${selectedMonth})`}
          value={formatCurrency(summary.month_expense)}
          subtitle="Monthly cash outflows"
          icon={ArrowDownLeft}
          colorScheme="rose"
        />
        <StatCard
          title="Savings Rate"
          value={`${summary.savings_rate}%`}
          subtitle={`Net: ${formatCurrency(summary.month_balance)}`}
          icon={PiggyBank}
          trend={summary.savings_rate}
          trendLabel={`${summary.savings_rate}% Saved`}
          colorScheme="purple"
        />
      </div>

      {/* Overall Budget Progress Alert */}
      {overallBudget && (
        <div className="content-card" style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Target size={18} style={{ color: 'var(--primary-500)' }} />
              <span style={{ fontWeight: 700, fontSize: '0.875rem', color: 'var(--text-title)' }}>
                Monthly Spending Budget Limit
              </span>
            </div>
            <span
              className={`trend-pill ${
                overallBudget.percentage > 100
                  ? 'trend-negative'
                  : overallBudget.percentage > 80
                  ? 'trend-pill'
                  : 'trend-positive'
              }`}
              style={{
                background:
                  overallBudget.percentage > 100
                    ? 'var(--rose-bg)'
                    : overallBudget.percentage > 80
                    ? 'var(--amber-bg)'
                    : 'var(--emerald-bg)',
                color:
                  overallBudget.percentage > 100
                    ? 'var(--rose-500)'
                    : overallBudget.percentage > 80
                    ? 'var(--amber-500)'
                    : 'var(--emerald-500)',
              }}
            >
              {overallBudget.percentage}% Used
            </span>
          </div>

          <div
            style={{
              width: '100%',
              background: 'var(--bg-input)',
              borderRadius: '9999px',
              height: '0.625rem',
              overflow: 'hidden',
            }}
          >
            <div
              style={{
                height: '100%',
                borderRadius: '9999px',
                width: `${Math.min(overallBudget.percentage, 100)}%`,
                background:
                  overallBudget.percentage > 100
                    ? 'var(--rose-500)'
                    : overallBudget.percentage > 80
                    ? 'var(--amber-500)'
                    : 'var(--primary-600)',
                transition: 'width 0.4s ease',
              }}
            />
          </div>

          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              fontSize: '0.75rem',
              color: 'var(--text-muted)',
            }}
          >
            <span>Spent: {formatCurrency(overallBudget.spent)}</span>
            <span>Target: {formatCurrency(overallBudget.amount)}</span>
            <span>
              Remaining:{' '}
              <strong style={{ color: overallBudget.remaining < 0 ? 'var(--rose-500)' : 'var(--emerald-500)' }}>
                {formatCurrency(overallBudget.remaining)}
              </strong>
            </span>
          </div>
        </div>
      )}

      {/* Main Charts */}
      <div className="dashboard-main-grid">
        {/* Cash Flow Bar Chart */}
        <div className="content-card">
          <div className="card-header-row">
            <div>
              <h3 className="card-header-title">Monthly Cash Flow</h3>
              <p className="card-header-sub">Income vs Expenses over time</p>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', fontSize: '0.75rem', fontWeight: 700 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem', color: 'var(--emerald-500)' }}>
                <span style={{ width: '0.5rem', height: '0.5rem', borderRadius: '9999px', background: 'var(--emerald-500)' }} />
                <span>Income</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem', color: 'var(--rose-500)' }}>
                <span style={{ width: '0.5rem', height: '0.5rem', borderRadius: '9999px', background: 'var(--rose-500)' }} />
                <span>Expense</span>
              </div>
            </div>
          </div>

          <div style={{ height: '280px', width: '100%' }}>
            {monthlyCashflow.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={monthlyCashflow} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.15)" />
                  <XAxis dataKey="month" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip content={<CustomBarTooltip />} />
                  <Bar dataKey="income" fill="#6FBF9E" radius={[6, 6, 0, 0]} maxBarSize={30} />
                  <Bar dataKey="expense" fill="#E89999" radius={[6, 6, 0, 0]} maxBarSize={30} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.8125rem' }}>
                No cash flow records yet.
              </div>
            )}
          </div>
        </div>

        {/* Expense Category Donut */}
        <div className="content-card">
          <div className="card-header-row">
            <div>
              <h3 className="card-header-title">Expense Breakdown</h3>
              <p className="card-header-sub">By category ({selectedMonth})</p>
            </div>
            <PieIcon size={18} style={{ color: 'var(--text-muted)' }} />
          </div>

          <div style={{ height: '220px', width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            {pieData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={85}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip content={<CustomPieTooltip />} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.8125rem' }}>
                No expenses this month.
              </div>
            )}
          </div>

          {/* Chips */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.375rem', paddingTop: '0.75rem', borderTop: '1px solid var(--border-card)' }}>
            {pieData.slice(0, 4).map((item) => (
              <div
                key={item.name}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.375rem',
                  padding: '0.25rem 0.5rem',
                  background: 'var(--bg-input)',
                  borderRadius: '0.5rem',
                  fontSize: '0.6875rem',
                  fontWeight: 600,
                  color: 'var(--text-body)',
                }}
              >
                <span style={{ width: '0.5rem', height: '0.5rem', borderRadius: '9999px', background: item.color }} />
                <span>{item.name}</span>
                <span style={{ color: 'var(--text-muted)' }}>({item.percentage}%)</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Transactions & Quick Actions */}
      <div className="dashboard-main-grid">
        {/* Recent Transactions */}
        <div className="content-card">
          <div className="card-header-row">
            <div>
              <h3 className="card-header-title">Recent Transactions</h3>
              <p className="card-header-sub">Latest income and spending records</p>
            </div>
            <button
              onClick={() => navigate('/transactions')}
              style={{
                fontSize: '0.75rem',
                fontWeight: 700,
                color: 'var(--primary-500)',
                display: 'flex',
                alignItems: 'center',
                gap: '0.25rem',
                cursor: 'pointer',
              }}
            >
              View All <ArrowRight size={14} />
            </button>
          </div>

          {recentTxns.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.625rem' }}>
              {recentTxns.map((txn) => (
                <div
                  key={`${txn.type}-${txn.id}`}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '0.75rem 1rem',
                    background: 'var(--bg-input)',
                    borderRadius: '1rem',
                    border: '1px solid var(--border-card)',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', minWidth: 0 }}>
                    <CategoryBadge category={txn.category} showLabel={false} size="sm" />
                    <div style={{ minWidth: 0 }}>
                      <p style={{ fontSize: '0.875rem', fontWeight: 700, color: 'var(--text-title)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {txn.title}
                      </p>
                      <div style={{ fontSize: '0.6875rem', color: 'var(--text-muted)' }}>
                        <span style={{ textTransform: 'capitalize' }}>{txn.category}</span>
                        {' • '}
                        <span>
                          {new Date(txn.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div style={{ textAlign: 'right', flexShrink: 0 }}>
                    <div className={txn.type === 'income' ? 'amount-income' : 'amount-expense'}>
                      {txn.type === 'income' ? '+' : '-'} {formatCurrency(txn.amount)}
                    </div>
                    <span style={{ fontSize: '0.625rem', textTransform: 'uppercase', fontWeight: 700, color: 'var(--text-muted)' }}>
                      {txn.type}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ padding: '2.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
              <Receipt size={36} style={{ margin: '0 auto 0.5rem', opacity: 0.5 }} />
              <p style={{ fontSize: '0.875rem', fontWeight: 600 }}>No transactions yet</p>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="content-card">
            <h3 className="card-header-title" style={{ marginBottom: '1rem' }}>Quick Actions</h3>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
              <button
                onClick={() => openAddTransaction('expense')}
                className="quick-act-btn quick-act-expense"
              >
                <ArrowDownLeft size={20} />
                <span>+ Add Expense</span>
              </button>

              <button
                onClick={() => openAddTransaction('income')}
                className="quick-act-btn quick-act-income"
              >
                <ArrowUpRight size={20} />
                <span>+ Add Income</span>
              </button>

              <button
                onClick={() => setBudgetModalOpen(true)}
                className="quick-act-btn quick-act-budget"
              >
                <Target size={20} />
                <span>Set Budget</span>
              </button>

              <button
                onClick={() => navigate('/analytics')}
                className="quick-act-btn quick-act-analytics"
              >
                <TrendingUp size={20} />
                <span>Analytics</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Modals */}
      <TransactionModal
        isOpen={transactionModalOpen}
        onClose={() => setTransactionModalOpen(false)}
        initialType={transactionType}
      />
      <BudgetModal
        isOpen={budgetModalOpen}
        onClose={() => setBudgetModalOpen(false)}
      />
    </div>
  );
};

export default Dashboard;