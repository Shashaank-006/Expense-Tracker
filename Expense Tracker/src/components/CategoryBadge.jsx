import React from 'react';
import {
  ShoppingBag,
  Utensils,
  Home,
  Zap,
  Car,
  Film,
  HeartPulse,
  Dumbbell,
  Tv,
  BookOpen,
  MoreHorizontal,
  Banknote,
  Briefcase,
  TrendingUp,
  Award,
  Clock,
  Gift,
  HelpCircle,
} from 'lucide-react';

const iconMap = {
  // Expenses
  groceries: { Icon: ShoppingBag, color: '#10b981', bg: 'rgba(16, 185, 129, 0.12)', label: 'Groceries' },
  dining: { Icon: Utensils, color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.12)', label: 'Dining Out' },
  shopping: { Icon: ShoppingBag, color: '#ec4899', bg: 'rgba(236, 72, 153, 0.12)', label: 'Shopping' },
  rent: { Icon: Home, color: '#6366f1', bg: 'rgba(99, 102, 241, 0.12)', label: 'Rent & Housing' },
  electricity: { Icon: Zap, color: '#eab308', bg: 'rgba(234, 179, 8, 0.12)', label: 'Utilities & Bills' },
  transport: { Icon: Car, color: '#06b6d4', bg: 'rgba(6, 182, 212, 0.12)', label: 'Transport' },
  entertainment: { Icon: Film, color: '#8b5cf6', bg: 'rgba(139, 92, 246, 0.12)', label: 'Entertainment' },
  medicines: { Icon: HeartPulse, color: '#ef4444', bg: 'rgba(239, 68, 68, 0.12)', label: 'Healthcare' },
  gym: { Icon: Dumbbell, color: '#14b8a6', bg: 'rgba(20, 184, 166, 0.12)', label: 'Gym & Fitness' },
  subscriptions: { Icon: Tv, color: '#3b82f6', bg: 'rgba(59, 130, 246, 0.12)', label: 'Subscriptions' },
  education: { Icon: BookOpen, color: '#84cc16', bg: 'rgba(132, 204, 22, 0.12)', label: 'Education' },
  other: { Icon: MoreHorizontal, color: '#64748b', bg: 'rgba(100, 116, 139, 0.12)', label: 'Other' },

  // Incomes
  salary: { Icon: Banknote, color: '#10b981', bg: 'rgba(16, 185, 129, 0.12)', label: 'Salary' },
  freelance: { Icon: Briefcase, color: '#3b82f6', bg: 'rgba(59, 130, 246, 0.12)', label: 'Freelance' },
  investment: { Icon: TrendingUp, color: '#8b5cf6', bg: 'rgba(139, 92, 246, 0.12)', label: 'Investment' },
  rental: { Icon: Home, color: '#06b6d4', bg: 'rgba(6, 182, 212, 0.12)', label: 'Rental' },
  commission: { Icon: Award, color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.12)', label: 'Commission' },
  overtime: { Icon: Clock, color: '#ec4899', bg: 'rgba(236, 72, 153, 0.12)', label: 'Overtime' },
  bonus: { Icon: Gift, color: '#eab308', bg: 'rgba(234, 179, 8, 0.12)', label: 'Bonus' },
};

export const getCategoryMeta = (rawCategory) => {
  const key = String(rawCategory || '').toLowerCase();
  return iconMap[key] || {
    Icon: HelpCircle,
    color: '#94a3b8',
    bg: 'rgba(148, 163, 184, 0.12)',
    label: rawCategory || 'General',
  };
};

export const CategoryBadge = ({ category, showLabel = true, size = 'md' }) => {
  const meta = getCategoryMeta(category);
  const Icon = meta.Icon;

  const boxSizes = {
    sm: '1.75rem',
    md: '2.125rem',
    lg: '2.5rem',
  };

  const iconSizes = {
    sm: 13,
    md: 16,
    lg: 19,
  };

  return (
    <div className="cat-badge-container">
      <div
        className="cat-icon-box"
        style={{
          width: boxSizes[size] || boxSizes.md,
          height: boxSizes[size] || boxSizes.md,
          backgroundColor: meta.bg,
          color: meta.color,
        }}
      >
        <Icon size={iconSizes[size] || 16} />
      </div>
      {showLabel && (
        <span className="cat-label-text">
          {meta.label}
        </span>
      )}
    </div>
  );
};

export default CategoryBadge;
