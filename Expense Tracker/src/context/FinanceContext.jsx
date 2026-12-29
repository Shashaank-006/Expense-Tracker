import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import {
  getIncomes,
  postIncome,
  updateIncome,
  deleteIncome,
  getExpenses,
  postExpense,
  updateExpense,
  deleteExpense,
  getBudgets,
  postBudget,
  deleteBudget,
  getAnalyticsSummary
} from '../api';
import { useAuth } from '../AuthContext';
import { useToast } from './ToastContext';

export const FinanceContext = createContext();

export const FinanceProvider = ({ children }) => {
  const { isAuthenticated, user } = useAuth();
  const { success, error } = useToast();

  const getCurrentMonthStr = () => {
    const d = new Date();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    return `${d.getFullYear()}-${month}`;
  };

  const [selectedMonth, setSelectedMonth] = useState(getCurrentMonthStr);
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);

  // Core financial state
  const [summary, setSummary] = useState({
    total_income: 0,
    total_expense: 0,
    total_balance: 0,
    savings_rate: 0,
    month_income: 0,
    month_expense: 0,
    month_balance: 0,
  });

  const [incomes, setIncomes] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [budgetOverview, setBudgetOverview] = useState({ overall: null, categories: [] });
  const [categoryExpenses, setCategoryExpenses] = useState([]);
  const [categoryIncomes, setCategoryIncomes] = useState([]);
  const [monthlyCashflow, setMonthlyCashflow] = useState([]);

  // Available categories config
  const expenseCategories = [
    { id: 'groceries', name: 'Groceries', color: '#10b981', icon: 'ShoppingBag' },
    { id: 'dining', name: 'Dining Out', color: '#f59e0b', icon: 'Utensils' },
    { id: 'shopping', name: 'Shopping', color: '#ec4899', icon: 'ShoppingBag' },
    { id: 'rent', name: 'Rent & Housing', color: '#6366f1', icon: 'Home' },
    { id: 'electricity', name: 'Utilities & Bills', color: '#eab308', icon: 'Zap' },
    { id: 'transport', name: 'Transport & Fuel', color: '#06b6d4', icon: 'Car' },
    { id: 'entertainment', name: 'Entertainment', color: '#8b5cf6', icon: 'Film' },
    { id: 'medicines', name: 'Healthcare & Meds', color: '#ef4444', icon: 'HeartPulse' },
    { id: 'gym', name: 'Fitness & Gym', color: '#14b8a6', icon: 'Dumbbell' },
    { id: 'subscriptions', name: 'Subscriptions', color: '#3b82f6', icon: 'Tv' },
    { id: 'education', name: 'Education', color: '#84cc16', icon: 'BookOpen' },
    { id: 'other', name: 'Other Expenses', color: '#64748b', icon: 'MoreHorizontal' },
  ];

  const incomeCategories = [
    { id: 'Salary', name: 'Salary / Wages', color: '#10b981', icon: 'Banknote' },
    { id: 'Freelance', name: 'Freelance & Consulting', color: '#3b82f6', icon: 'Briefcase' },
    { id: 'Investment', name: 'Investments & Dividends', color: '#8b5cf6', icon: 'TrendingUp' },
    { id: 'Rental', name: 'Rental Income', color: '#06b6d4', icon: 'Home' },
    { id: 'Commission', name: 'Commissions', color: '#f59e0b', icon: 'Award' },
    { id: 'Overtime', name: 'Overtime Pay', color: '#ec4899', icon: 'Clock' },
    { id: 'Bonus', name: 'Bonus & Gifts', color: '#eab308', icon: 'Gift' },
    { id: 'Other', name: 'Other Inflows', color: '#64748b', icon: 'PlusCircle' },
  ];

  const fetchAllData = useCallback(async () => {
    if (!isAuthenticated) return;
    setLoading(true);

    try {
      // Fetch analytics summary and budgets for selected month
      const [analyticsRes, budgetsRes] = await Promise.all([
        getAnalyticsSummary({ month: selectedMonth }),
        getBudgets({ month: selectedMonth }),
      ]);

      const analyticsData = analyticsRes.data;
      setSummary(analyticsData.summary);
      setCategoryExpenses(analyticsData.category_expenses || []);
      setCategoryIncomes(analyticsData.category_incomes || []);
      setMonthlyCashflow(analyticsData.monthly_cashflow || []);
      setBudgetOverview(analyticsData.budget_overview || { overall: null, categories: [] });
      setBudgets(budgetsRes.data || []);

      // Keep recent 10 transactions available for Dashboard without bulk table download
      const recentTxns = analyticsData.recent_transactions || [];
      setTransactions(recentTxns);
    } catch (err) {
      console.error('Error fetching financial data:', err);
      error('Failed to load financial records. Please check backend connection.');
    } finally {
      setLoading(false);
      setInitialLoading(false);
    }
  }, [isAuthenticated, selectedMonth, error]);

  useEffect(() => {
    if (isAuthenticated) {
      fetchAllData();
    }
  }, [fetchAllData, isAuthenticated]);

  // Transaction CRUD Helpers
  const addIncomeItem = async (data) => {
    try {
      const res = await postIncome(data);
      success('Income logged successfully!');
      await fetchAllData();
      return res.data;
    } catch (err) {
      console.error('Failed to add income:', err);
      const detail = err.response?.data?.detail;
      const msg = typeof detail === 'string'
        ? detail
        : detail?.amount || detail?.receipt || 'Failed to save income. Please try again.';
      error(msg);
      throw err;
    }
  };

  const updateIncomeItem = async (id, data) => {
    try {
      const res = await updateIncome(id, data);
      success('Income updated successfully!');
      await fetchAllData();
      return res.data;
    } catch (err) {
      console.error('Failed to update income:', err);
      error('Failed to update income record.');
      throw err;
    }
  };

  const removeIncomeItem = async (id) => {
    try {
      await deleteIncome(id);
      success('Income deleted successfully.');
      await fetchAllData();
    } catch (err) {
      console.error('Failed to delete income:', err);
      error('Could not delete income record.');
      throw err;
    }
  };

  const addExpenseItem = async (data) => {
    try {
      const res = await postExpense(data);
      success('Expense logged successfully!');
      await fetchAllData();
      return res.data;
    } catch (err) {
      console.error('Failed to add expense:', err);
      const detail = err.response?.data?.detail;
      const msg = typeof detail === 'string'
        ? detail
        : detail?.amount || detail?.receipt || 'Failed to save expense. Please try again.';
      error(msg);
      throw err;
    }
  };

  const updateExpenseItem = async (id, data) => {
    try {
      const res = await updateExpense(id, data);
      success('Expense updated successfully!');
      await fetchAllData();
      return res.data;
    } catch (err) {
      console.error('Failed to update expense:', err);
      error('Failed to update expense record.');
      throw err;
    }
  };

  const removeExpenseItem = async (id) => {
    try {
      await deleteExpense(id);
      success('Expense deleted successfully.');
      await fetchAllData();
    } catch (err) {
      console.error('Failed to delete expense:', err);
      error('Could not delete expense record.');
      throw err;
    }
  };

  // Budgets CRUD Helpers
  const saveBudgetItem = async (data) => {
    try {
      const res = await postBudget({ ...data, month: selectedMonth });
      success('Budget target saved!');
      await fetchAllData();
      return res.data;
    } catch (err) {
      console.error('Failed to set budget:', err);
      error('Failed to save budget target.');
      throw err;
    }
  };

  const removeBudgetItem = async (id) => {
    try {
      await deleteBudget(id);
      success('Budget removed.');
      await fetchAllData();
    } catch (err) {
      console.error('Failed to delete budget:', err);
      error('Could not remove budget.');
      throw err;
    }
  };

  const currencySymbol = user?.currency_symbol || '₹';

  const formatCurrency = (amount) => {
    const num = Number(amount || 0);
    return `${currencySymbol} ${num.toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  };

  return (
    <FinanceContext.Provider
      value={{
        selectedMonth,
        setSelectedMonth,
        loading,
        initialLoading,
        summary,
        incomes,
        expenses,
        transactions,
        budgets,
        budgetOverview,
        categoryExpenses,
        categoryIncomes,
        monthlyCashflow,
        expenseCategories,
        incomeCategories,
        currencySymbol,
        formatCurrency,
        refreshData: fetchAllData,
        addIncomeItem,
        updateIncomeItem,
        removeIncomeItem,
        addExpenseItem,
        updateExpenseItem,
        removeExpenseItem,
        saveBudgetItem,
        removeBudgetItem,
      }}
    >
      {children}
    </FinanceContext.Provider>
  );
};

export const useFinance = () => useContext(FinanceContext);
