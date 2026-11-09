import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import {
  TrendingUp,
  PieChart as PieIcon,
  ArrowUpRight,
  ArrowDownLeft,
  Sparkles,
} from 'lucide-react';
import { useFinance } from './context/FinanceContext';
import { StatCard } from './components/StatCard';

export const Analytics = () => {
  const {
    summary,
    categoryExpenses,
    categoryIncomes,
    monthlyCashflow,
    selectedMonth,
    formatCurrency,
  } = useFinance();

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

  const expensePieData = categoryExpenses.map((c, i) => ({
    name: c.category.charAt(0).toUpperCase() + c.category.slice(1),
    value: c.total,
    percentage: c.percentage,
    color: PIE_COLORS[i % PIE_COLORS.length],
  }));

  const incomePieData = categoryIncomes.map((c, i) => ({
    name: c.category.charAt(0).toUpperCase() + c.category.slice(1),
    value: c.total,
    color: PIE_COLORS[(i + 4) % PIE_COLORS.length],
  }));

  let runningBalance = 0;
  const growthData = monthlyCashflow.map((m) => {
    runningBalance += m.net;
    return {
      month: m.month,
      net: m.net,
      income: m.income,
      expense: m.expense,
      cumulative: runningBalance,
    };
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Header */}
      <div>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-title)' }}>
          Financial Analytics & Trends
        </h2>
        <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
          Savings growth trajectory, category distributions, and historical records
        </p>
      </div>

      {/* Metrics Row */}
      <div className="dashboard-grid-4">
        <StatCard
          title="Total Lifetime Income"
          value={formatCurrency(summary.total_income)}
          subtitle="All recorded earnings"
          icon={ArrowUpRight}
          colorScheme="emerald"
        />
        <StatCard
          title="Total Lifetime Expenses"
          value={formatCurrency(summary.total_expense)}
          subtitle="All recorded outflows"
          icon={ArrowDownLeft}
          colorScheme="rose"
        />
        <StatCard
          title="Net Accumulated Savings"
          value={formatCurrency(summary.total_balance)}
          subtitle="Lifetime retained wealth"
          icon={TrendingUp}
          colorScheme={summary.total_balance >= 0 ? 'blue' : 'rose'}
        />
        <StatCard
          title="Current Savings Rate"
          value={`${summary.savings_rate}%`}
          subtitle="Percentage of income retained"
          icon={Sparkles}
          colorScheme="purple"
        />
      </div>

      {/* Cashflow Growth Area Chart */}
      <div className="content-card">
        <div style={{ marginBottom: '1rem' }}>
          <h3 className="card-header-title">Cumulative Savings Growth Trajectory</h3>
          <p className="card-header-sub">Net capital progression over historical periods</p>
        </div>

        <div style={{ height: '280px', width: '100%' }}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={growthData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
              <defs>
                <linearGradient id="colorCumulative" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8B9FE8" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#8B9FE8" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.15)" />
              <XAxis dataKey="month" tick={{ fill: '#8B8FA3', fontSize: 11 }} />
              <YAxis tick={{ fill: '#8B8FA3', fontSize: 11 }} />
              <Tooltip
                formatter={(value) => [formatCurrency(value), 'Cumulative Net']}
                contentStyle={{
                  backgroundColor: 'var(--bg-card)',
                  borderColor: 'var(--border-card)',
                  borderRadius: '12px',
                  color: 'var(--text-title)',
                  fontSize: '12px',
                }}
              />
              <Area
                type="monotone"
                dataKey="cumulative"
                stroke="#8B9FE8"
                strokeWidth={3}
                fillOpacity={1}
                fill="url(#colorCumulative)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Two Column Donut Breakdown */}
      <div className="dashboard-main-grid" style={{ gridTemplateColumns: '1fr 1fr' }}>
        {/* Expenses Distribution */}
        <div className="content-card">
          <div className="card-header-row">
            <div>
              <h3 className="card-header-title">Expense Distribution ({selectedMonth})</h3>
              <p className="card-header-sub">Where your money goes</p>
            </div>
            <PieIcon size={18} style={{ color: 'var(--rose-500)' }} />
          </div>

          <div style={{ height: '240px', width: '100%' }}>
            {expensePieData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={expensePieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={85}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {expensePieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value) => formatCurrency(value)} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.8125rem' }}>
                No expense data for this period
              </div>
            )}
          </div>
        </div>

        {/* Incomes Distribution */}
        <div className="content-card">
          <div className="card-header-row">
            <div>
              <h3 className="card-header-title">Income Sources Breakdown</h3>
              <p className="card-header-sub">Where your earnings originate</p>
            </div>
            <PieIcon size={18} style={{ color: 'var(--emerald-500)' }} />
          </div>

          <div style={{ height: '240px', width: '100%' }}>
            {incomePieData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={incomePieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={85}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {incomePieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value) => formatCurrency(value)} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: '0.8125rem' }}>
                No income source data recorded
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Monthly Cashflow Table */}
      <div className="content-card" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '1.25rem 1.5rem', borderBottom: '1px solid var(--border-card)' }}>
          <h3 className="card-header-title">Monthly Cash Flow Records</h3>
        </div>

        <div className="table-wrapper">
          <table className="modern-table">
            <thead>
              <tr>
                <th>Month</th>
                <th style={{ textAlign: 'right' }}>Inflow (Income)</th>
                <th style={{ textAlign: 'right' }}>Outflow (Expense)</th>
                <th style={{ textAlign: 'right' }}>Net Savings</th>
                <th style={{ textAlign: 'right' }}>Savings Rate</th>
              </tr>
            </thead>
            <tbody>
              {monthlyCashflow.map((m) => {
                const rate = m.income > 0 ? Math.round((m.net / m.income) * 100) : 0;
                return (
                  <tr key={m.month}>
                    <td style={{ fontWeight: 800, color: 'var(--text-title)' }}>{m.month}</td>
                    <td style={{ textAlign: 'right', fontWeight: 700, color: 'var(--emerald-500)' }}>
                      {formatCurrency(m.income)}
                    </td>
                    <td style={{ textAlign: 'right', fontWeight: 700, color: 'var(--rose-500)' }}>
                      {formatCurrency(m.expense)}
                    </td>
                    <td style={{ textAlign: 'right', fontWeight: 800 }}>
                      <span style={{ color: m.net >= 0 ? 'var(--emerald-500)' : 'var(--rose-500)' }}>
                        {m.net >= 0 ? '+' : ''} {formatCurrency(m.net)}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right', fontWeight: 700, color: 'var(--text-title)' }}>
                      {rate}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default Analytics;
