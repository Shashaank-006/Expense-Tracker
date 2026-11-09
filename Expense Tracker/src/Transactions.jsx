import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Search,
  Download,
  Plus,
  Edit2,
  Trash2,
  Receipt,
  ArrowDownLeft,
  ArrowUpRight,
  RefreshCw,
  Loader2,
  Paperclip,
} from 'lucide-react';
import { useFinance } from './context/FinanceContext';
import { useToast } from './context/ToastContext';
import { CategoryBadge } from './components/CategoryBadge';
import { TransactionModal } from './components/TransactionModal';
import { ConfirmModal } from './components/ConfirmModal';
import { ReceiptPreviewModal } from './components/ReceiptPreviewModal';
import { SkeletonTable } from './components/SkeletonLoader';
import { getTransactions, exportTransactionsCSV } from './api';

export const Transactions = () => {
  const {
    expenseCategories,
    incomeCategories,
    formatCurrency,
    removeExpenseItem,
    removeIncomeItem,
    refreshData,
  } = useFinance();
  const { success, error } = useToast();

  // Server Filter & Pagination States
  const [activeTab, setActiveTab] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [sortBy, setSortBy] = useState('date-desc');
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(10);

  // Server Data & Loading States
  const [transactionsList, setTransactionsList] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [filterSummary, setFilterSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);

  // Modals
  const [transactionModalOpen, setTransactionModalOpen] = useState(false);
  const [transactionType, setTransactionType] = useState('expense');
  const [editingTransaction, setEditingTransaction] = useState(null);

  const [confirmModalOpen, setConfirmModalOpen] = useState(false);
  const [transactionToDelete, setTransactionToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  // Receipt Preview Lightbox
  const [selectedReceiptTxn, setSelectedReceiptTxn] = useState(null);

  // Debounce search query (350ms)
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedSearch(searchQuery);
      setCurrentPage(1);
    }, 350);
    return () => clearTimeout(handler);
  }, [searchQuery]);

  // Fetch paginated transactions from server
  const fetchTransactions = useCallback(async () => {
    setLoading(true);
    try {
      const params = {
        type: activeTab,
        sort_by: sortBy,
        page: currentPage,
        page_size: itemsPerPage,
      };

      if (debouncedSearch.trim()) {
        params.search = debouncedSearch.trim();
      }
      if (selectedCategory && selectedCategory !== 'all') {
        params.category = selectedCategory;
      }

      const res = await getTransactions(params);
      const data = res.data;
      setTransactionsList(data.results || []);
      setTotalCount(data.count || 0);
      setTotalPages(data.total_pages || 1);
      setFilterSummary(data.summary || null);
    } catch (err) {
      console.error('Failed to load server transactions:', err);
      error('Failed to load transactions from server.');
    } finally {
      setLoading(false);
    }
  }, [activeTab, debouncedSearch, selectedCategory, sortBy, currentPage, itemsPerPage, error]);

  useEffect(() => {
    fetchTransactions();
  }, [fetchTransactions]);

  const handleOpenAdd = (type = 'expense') => {
    setEditingTransaction(null);
    setTransactionType(type);
    setTransactionModalOpen(true);
  };

  const handleOpenEdit = (txn) => {
    setEditingTransaction(txn);
    setTransactionType(txn.type);
    setTransactionModalOpen(true);
  };

  const handleOpenDelete = (txn) => {
    setTransactionToDelete(txn);
    setConfirmModalOpen(true);
  };

  const handleConfirmDelete = async () => {
    if (!transactionToDelete) return;
    setDeleting(true);
    try {
      if (transactionToDelete.type === 'income') {
        await removeIncomeItem(transactionToDelete.id);
      } else {
        await removeExpenseItem(transactionToDelete.id);
      }
      setConfirmModalOpen(false);
      setTransactionToDelete(null);
      // Refetch page and sync dashboard summary
      await fetchTransactions();
      await refreshData();
    } catch (err) {
      console.error(err);
    } finally {
      setDeleting(false);
    }
  };

  const handleModalClose = async () => {
    setTransactionModalOpen(false);
    await fetchTransactions();
    await refreshData();
  };

  const handleExportCSV = async () => {
    if (totalCount === 0) return;
    setExporting(true);
    try {
      const params = {
        type: activeTab,
        sort_by: sortBy,
      };
      if (debouncedSearch.trim()) params.search = debouncedSearch.trim();
      if (selectedCategory !== 'all') params.category = selectedCategory;

      const res = await exportTransactionsCSV(params);
      const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8;' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute(
        'download',
        `FinSight_Transactions_${new Date().toISOString().slice(0, 10)}.csv`
      );
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      success('Complete filtered dataset exported to CSV!');
    } catch (err) {
      console.error('Failed to export CSV:', err);
      error('Could not generate CSV export.');
    } finally {
      setExporting(false);
    }
  };

  const allCategories = [
    ...expenseCategories.map((c) => ({ id: c.id, name: c.name, type: 'expense' })),
    ...incomeCategories.map((c) => ({ id: c.id, name: c.name, type: 'income' })),
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-title)' }}>
            Transactions Hub
          </h2>
          <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
            Server-side search, multi-filter, pagination, and bulk data export
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.625rem' }}>
          <button
            onClick={fetchTransactions}
            disabled={loading}
            className="btn-secondary"
            style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}
            title="Refresh Table"
          >
            <RefreshCw size={15} style={{ animation: loading ? 'spin 1s linear infinite' : 'none' }} />
            Refresh
          </button>
          <button
            onClick={handleExportCSV}
            disabled={exporting || totalCount === 0}
            className="btn-secondary"
            style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}
          >
            {exporting ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
            {exporting ? 'Exporting...' : 'Export CSV'}
          </button>
          <button
            onClick={() => handleOpenAdd('income')}
            className="btn-primary"
            style={{ background: 'var(--emerald-500)', display: 'flex', alignItems: 'center', gap: '0.375rem' }}
          >
            <ArrowUpRight size={15} />
            + Income
          </button>
          <button
            onClick={() => handleOpenAdd('expense')}
            className="btn-primary"
            style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}
          >
            <ArrowDownLeft size={15} />
            + Expense
          </button>
        </div>
      </div>

      {/* Filter and Search Bar Controls */}
      <div className="content-card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        {/* Tabs & Dropdowns */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
          <div className="txn-tab-container">
            <button
              onClick={() => {
                setActiveTab('all');
                setCurrentPage(1);
              }}
              className={`txn-tab-pill ${activeTab === 'all' ? 'active' : ''}`}
            >
              All {activeTab === 'all' && `(${totalCount})`}
            </button>
            <button
              onClick={() => {
                setActiveTab('expense');
                setCurrentPage(1);
              }}
              className={`txn-tab-pill ${activeTab === 'expense' ? 'active' : ''}`}
              style={{ color: activeTab === 'expense' ? 'var(--rose-500)' : undefined }}
            >
              Expenses {activeTab === 'expense' && `(${totalCount})`}
            </button>
            <button
              onClick={() => {
                setActiveTab('income');
                setCurrentPage(1);
              }}
              className={`txn-tab-pill ${activeTab === 'income' ? 'active' : ''}`}
              style={{ color: activeTab === 'income' ? 'var(--emerald-500)' : undefined }}
            >
              Incomes {activeTab === 'income' && `(${totalCount})`}
            </button>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.625rem', flexWrap: 'wrap' }}>
            <select
              value={selectedCategory}
              onChange={(e) => {
                setSelectedCategory(e.target.value);
                setCurrentPage(1);
              }}
              className="header-select"
              style={{ paddingLeft: '1rem' }}
            >
              <option value="all">All Categories</option>
              {allCategories.map((c, i) => (
                <option key={`${c.id}-${i}`} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>

            <select
              value={sortBy}
              onChange={(e) => {
                setSortBy(e.target.value);
                setCurrentPage(1);
              }}
              className="header-select"
              style={{ paddingLeft: '1rem' }}
            >
              <option value="date-desc">Newest First</option>
              <option value="date-asc">Oldest First</option>
              <option value="amount-desc">Highest Amount</option>
              <option value="amount-asc">Lowest Amount</option>
            </select>

            <select
              value={itemsPerPage}
              onChange={(e) => {
                setItemsPerPage(Number(e.target.value));
                setCurrentPage(1);
              }}
              className="header-select"
              style={{ paddingLeft: '1rem', width: 'auto' }}
              title="Items per page"
            >
              <option value={10}>10 / page</option>
              <option value={25}>25 / page</option>
              <option value={50}>50 / page</option>
            </select>
          </div>
        </div>

        {/* Search Input */}
        <div className="input-wrapper">
          <span className="input-icon-left">
            <Search size={16} />
          </span>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by title, description, or category (server-filtered)..."
            className="auth-input"
            style={{
              background: 'var(--bg-input)',
              borderColor: 'var(--border-card)',
              color: 'var(--text-title)',
            }}
          />
        </div>

        {/* Filter Summary Stats */}
        {filterSummary && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '0.75rem',
              paddingTop: '0.5rem',
              borderTop: '1px solid var(--border-card)',
              fontSize: '0.75rem',
            }}
          >
            <span style={{ color: 'var(--text-muted)' }}>
              Found <strong>{totalCount}</strong> matching records
            </span>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
              <span style={{ color: 'var(--emerald-500)', fontWeight: 700 }}>
                Inflows: +{formatCurrency(filterSummary.filtered_income)}
              </span>
              <span style={{ color: 'var(--rose-500)', fontWeight: 700 }}>
                Outflows: -{formatCurrency(filterSummary.filtered_expense)}
              </span>
              <span style={{ color: filterSummary.filtered_net >= 0 ? 'var(--emerald-500)' : 'var(--rose-500)', fontWeight: 800 }}>
                Net: {formatCurrency(filterSummary.filtered_net)}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Table */}
      <div className="content-card" style={{ padding: 0, overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: '1.5rem' }}>
            <SkeletonTable rows={itemsPerPage > 10 ? 10 : itemsPerPage} />
          </div>
        ) : transactionsList.length > 0 ? (
          <div className="table-wrapper">
            <table className="modern-table">
              <thead>
                <tr>
                  <th>Transaction</th>
                  <th>Category</th>
                  <th>Date</th>
                  <th style={{ textAlign: 'center' }}>Receipt</th>
                  <th style={{ textAlign: 'right' }}>Amount</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {transactionsList.map((txn) => (
                  <tr key={`${txn.type}-${txn.id}`}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <div
                          style={{
                            width: '2rem',
                            height: '2rem',
                            borderRadius: '0.5rem',
                            background: txn.type === 'income' ? 'var(--emerald-bg)' : 'var(--rose-bg)',
                            color: txn.type === 'income' ? 'var(--emerald-500)' : 'var(--rose-500)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            flexShrink: 0,
                          }}
                        >
                          {txn.type === 'income' ? <ArrowUpRight size={16} /> : <ArrowDownLeft size={16} />}
                        </div>
                        <div>
                          <p style={{ fontWeight: 700, color: 'var(--text-title)' }}>{txn.title}</p>
                          {txn.description && (
                            <p style={{ fontSize: '0.6875rem', color: 'var(--text-muted)' }}>{txn.description}</p>
                          )}
                        </div>
                      </div>
                    </td>
                    <td>
                      <CategoryBadge category={txn.category} size="sm" />
                    </td>
                    <td style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                      {new Date(txn.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      {txn.receipt ? (
                        <button
                          type="button"
                          onClick={() => setSelectedReceiptTxn(txn)}
                          className="receipt-pill-btn"
                          title="View attached receipt or invoice"
                        >
                          <Paperclip size={12} />
                          <span>Receipt</span>
                        </button>
                      ) : (
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', opacity: 0.35 }}>—</span>
                      )}
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <span className={txn.type === 'income' ? 'amount-income' : 'amount-expense'}>
                        {txn.type === 'income' ? '+' : '-'} {formatCurrency(txn.amount)}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem' }}>
                        <button
                          onClick={() => handleOpenEdit(txn)}
                          style={{ padding: '0.375rem', borderRadius: '0.375rem', color: 'var(--text-muted)', cursor: 'pointer' }}
                          title="Edit"
                        >
                          <Edit2 size={15} />
                        </button>
                        <button
                          onClick={() => handleOpenDelete(txn)}
                          style={{ padding: '0.375rem', borderRadius: '0.375rem', color: 'var(--rose-500)', cursor: 'pointer' }}
                          title="Delete"
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div style={{ padding: '3.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
            <Receipt size={40} style={{ margin: '0 auto 0.75rem', opacity: 0.5 }} />
            <p style={{ fontWeight: 700, color: 'var(--text-title)' }}>No transactions found</p>
            <p style={{ fontSize: '0.75rem', marginTop: '0.25rem' }}>
              Try adjusting your search keywords, category, or active tab.
            </p>
          </div>
        )}

        {/* Pagination Bar */}
        {totalPages > 1 && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1rem 1.5rem', borderTop: '1px solid var(--border-card)', fontSize: '0.75rem', color: 'var(--text-muted)', flexWrap: 'wrap', gap: '0.75rem' }}>
            <span>
              Showing {Math.min((currentPage - 1) * itemsPerPage + 1, totalCount)}–
              {Math.min(currentPage * itemsPerPage, totalCount)} of {totalCount} records (Page {currentPage} of {totalPages})
            </span>
            <div style={{ display: 'flex', gap: '0.375rem' }}>
              <button
                onClick={() => setCurrentPage(1)}
                disabled={currentPage === 1 || loading}
                className="btn-secondary"
                style={{ padding: '0.375rem 0.625rem' }}
                title="First Page"
              >
                « First
              </button>
              <button
                onClick={() => setCurrentPage((p) => Math.max(p - 1, 1))}
                disabled={currentPage === 1 || loading}
                className="btn-secondary"
                style={{ padding: '0.375rem 0.75rem' }}
              >
                Previous
              </button>
              <button
                onClick={() => setCurrentPage((p) => Math.min(p + 1, totalPages))}
                disabled={currentPage === totalPages || loading}
                className="btn-secondary"
                style={{ padding: '0.375rem 0.75rem' }}
              >
                Next
              </button>
              <button
                onClick={() => setCurrentPage(totalPages)}
                disabled={currentPage === totalPages || loading}
                className="btn-secondary"
                style={{ padding: '0.375rem 0.625rem' }}
                title="Last Page"
              >
                Last »
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Modals */}
      <TransactionModal
        isOpen={transactionModalOpen}
        onClose={handleModalClose}
        initialType={transactionType}
        transactionToEdit={editingTransaction}
      />

      <ConfirmModal
        isOpen={confirmModalOpen}
        onClose={() => setConfirmModalOpen(false)}
        onConfirm={handleConfirmDelete}
        title="Delete Transaction"
        message={`Are you sure you want to delete "${transactionToDelete?.title}"? This action cannot be undone.`}
        confirmText="Delete"
        loading={deleting}
      />

      <ReceiptPreviewModal
        isOpen={!!selectedReceiptTxn}
        onClose={() => setSelectedReceiptTxn(null)}
        transaction={selectedReceiptTxn}
      />
    </div>
  );
};

export default Transactions;
