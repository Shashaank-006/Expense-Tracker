import React from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

export const StatCard = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  trendLabel,
  colorScheme = 'blue',
  loading = false,
}) => {
  const colorMap = {
    blue: {
      iconBg: 'rgba(139, 159, 232, 0.16)',
      iconColor: '#8B9FE8',
    },
    emerald: {
      iconBg: 'rgba(111, 191, 158, 0.16)',
      iconColor: '#6FBF9E',
    },
    rose: {
      iconBg: 'rgba(232, 153, 153, 0.16)',
      iconColor: '#E89999',
    },
    purple: {
      iconBg: 'rgba(139, 159, 232, 0.16)',
      iconColor: '#8B9FE8',
    },
    amber: {
      iconBg: 'rgba(232, 176, 75, 0.16)',
      iconColor: '#E8B04B',
    },
    periwinkle: {
      iconBg: 'rgba(139, 159, 232, 0.16)',
      iconColor: '#8B9FE8',
    },
    teal: {
      iconBg: 'rgba(111, 191, 158, 0.16)',
      iconColor: '#6FBF9E',
    },
    coral: {
      iconBg: 'rgba(232, 153, 153, 0.16)',
      iconColor: '#E89999',
    },
  };

  const scheme = colorMap[colorScheme] || colorMap.blue;

  if (loading) {
    return (
      <div className="stat-card">
        <div className="skeleton-line" style={{ width: '6rem', height: '1rem', marginBottom: '0.75rem' }}></div>
        <div className="skeleton-line" style={{ width: '9rem', height: '2rem', marginBottom: '0.5rem' }}></div>
        <div className="skeleton-line" style={{ width: '5rem', height: '0.75rem' }}></div>
      </div>
    );
  }

  return (
    <div className="stat-card">
      <div className="stat-card-header">
        <span className="stat-card-title">{title}</span>
        {Icon && (
          <div
            className="stat-icon-badge"
            style={{ backgroundColor: scheme.iconBg, color: scheme.iconColor }}
          >
            <Icon size={18} />
          </div>
        )}
      </div>

      <div className="stat-value">{value}</div>

      <div className="stat-footer">
        {subtitle && <span>{subtitle}</span>}
        {trend !== undefined && (
          <div className={`trend-pill ${trend >= 0 ? 'trend-positive' : 'trend-negative'}`}>
            {trend > 0 ? (
              <TrendingUp size={11} />
            ) : trend < 0 ? (
              <TrendingDown size={11} />
            ) : (
              <Minus size={11} />
            )}
            <span>{trendLabel || `${Math.abs(trend)}%`}</span>
          </div>
        )}
      </div>
    </div>
  );
};

export default StatCard;
