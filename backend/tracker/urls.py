from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # Income URLs
    path('incomes/', views.get_incomes, name='get_incomes'),
    path('incomes/create/', views.create_income, name='create_income'),
    path('incomes/<int:pk>/', views.income_detail, name='income_detail'),

    # Expense URLs
    path('expenses/', views.get_Expenses, name='get_Expenses'),
    path('expenses/create/', views.create_expense, name='create_expense'),
    path('expenses/<int:pk>/', views.expense_detail, name='expense_detail'),

    # Budget URLs
    path('budgets/', views.budgets_list_create, name='budgets_list_create'),
    path('budgets/<int:pk>/', views.budget_detail, name='budget_detail'),

    # Transactions URLs (Unified Pagination, Filtering, Search & CSV)
    path('transactions/', views.get_transactions, name='get_transactions'),

    # Analytics & Summary URLs
    path('analytics/summary/', views.analytics_summary, name='analytics_summary'),

    # Auth & Profile URLs
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change_password'),
]
