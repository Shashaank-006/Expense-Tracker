import React from 'react';

export const SkeletonCard = () => (
  <div className="skeleton-card animate-pulse">
    <div className="skeleton-line h-4 w-1/3 mb-4"></div>
    <div className="skeleton-line h-8 w-2/3 mb-3"></div>
    <div className="skeleton-line h-3 w-1/2"></div>
  </div>
);

export const SkeletonTable = ({ rows = 5 }) => (
  <div className="skeleton-table space-y-3">
    {Array.from({ length: rows }).map((_, i) => (
      <div key={i} className="flex items-center justify-between p-4 bg-slate-100 dark:bg-slate-800/40 rounded-xl animate-pulse">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-slate-200 dark:bg-slate-700"></div>
          <div className="space-y-2">
            <div className="w-32 h-4 bg-slate-200 dark:bg-slate-700 rounded"></div>
            <div className="w-20 h-3 bg-slate-200 dark:bg-slate-700 rounded"></div>
          </div>
        </div>
        <div className="w-24 h-5 bg-slate-200 dark:bg-slate-700 rounded"></div>
      </div>
    ))}
  </div>
);

export const SkeletonChart = () => (
  <div className="skeleton-chart p-6 bg-slate-100 dark:bg-slate-800/40 rounded-2xl animate-pulse h-72 flex flex-col justify-between">
    <div className="flex justify-between items-center mb-6">
      <div className="w-32 h-5 bg-slate-200 dark:bg-slate-700 rounded"></div>
      <div className="w-16 h-4 bg-slate-200 dark:bg-slate-700 rounded"></div>
    </div>
    <div className="flex items-end gap-3 h-48 pt-8">
      {Array.from({ length: 6 }).map((_, i) => (
        <div
          key={i}
          className="flex-1 bg-slate-200 dark:bg-slate-700 rounded-t"
          style={{ height: `${30 + Math.sin(i + 1) * 40 + 20}%` }}
        ></div>
      ))}
    </div>
  </div>
);

export default {
  SkeletonCard,
  SkeletonTable,
  SkeletonChart,
};
