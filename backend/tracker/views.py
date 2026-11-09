from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
import csv
from django.http import HttpResponse
from django.core.paginator import Paginator, EmptyPage
from django.contrib.auth.models import User
from django.db.models import Sum, Count, Q, Value, CharField
from django.utils import timezone
from datetime import datetime
from decimal import Decimal, InvalidOperation
from django.conf import settings

from .models import Income, Expense, Profile, Budget
from .Serializers import (
    IncomeSerializer,
    ExpenseSerializer,
    BudgetSerializer,
    ProfileSerializer,
    UserRegisterSerializer,
)
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken


# ================================
# Income APIs
# ================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_incomes(request):
    incomes = Income.objects.filter(user=request.user).order_by('-date', '-id')
    
    # Advanced filtering
    search = request.GET.get('search', '').strip()
    if search:
        incomes = incomes.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(category__icontains=search)
        )
    category = request.GET.get('category', '').strip()
    if category and category.lower() != 'all':
        incomes = incomes.filter(category__iexact=category)
    month = request.GET.get('month', '').strip()
    if month:
        incomes = incomes.filter(date__startswith=month)
    start_date = request.GET.get('start_date', '').strip()
    if start_date:
        incomes = incomes.filter(date__gte=start_date)
    end_date = request.GET.get('end_date', '').strip()
    if end_date:
        incomes = incomes.filter(date__lte=end_date)
    min_amount = request.GET.get('min_amount')
    if min_amount:
        try:
            incomes = incomes.filter(amount__gte=Decimal(min_amount))
        except (ValueError, TypeError, InvalidOperation):
            pass
    max_amount = request.GET.get('max_amount')
    if max_amount:
        try:
            incomes = incomes.filter(amount__lte=Decimal(max_amount))
        except (ValueError, TypeError, InvalidOperation):
            pass

    page = request.GET.get('page')
    if page:
        try:
            page_num = max(1, int(page))
            page_size = min(100, max(1, int(request.GET.get('page_size', 10))))
        except (ValueError, TypeError):
            page_num = 1
            page_size = 10
        paginator = Paginator(incomes, page_size)
        try:
            p_obj = paginator.page(page_num)
        except EmptyPage:
            p_obj = []
        serializer = IncomeSerializer(p_obj, many=True, context={'request': request})
        return Response({
            'count': paginator.count,
            'total_pages': paginator.num_pages,
            'current_page': page_num,
            'page_size': page_size,
            'has_next': p_obj.has_next() if hasattr(p_obj, 'has_next') else False,
            'has_previous': p_obj.has_previous() if hasattr(p_obj, 'has_previous') else False,
            'results': serializer.data,
        })
        
    serializer = IncomeSerializer(incomes, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_income(request):
    serializer = IncomeSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def income_detail(request, pk):
    try:
        income = Income.objects.get(pk=pk, user=request.user)
    except Income.DoesNotExist:
        return Response({"detail": "Income record not found."}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = IncomeSerializer(income, context={'request': request})
        return Response(serializer.data)

    elif request.method in ['PUT', 'PATCH']:
        partial = (request.method == 'PATCH')
        serializer = IncomeSerializer(income, data=request.data, partial=partial, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        income.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ================================
# Expense APIs
# ================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_Expenses(request):
    expenses = Expense.objects.filter(user=request.user).order_by('-date', '-id')
    
    # Advanced filtering
    search = request.GET.get('search', '').strip()
    if search:
        expenses = expenses.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(category__icontains=search)
        )
    category = request.GET.get('category', '').strip()
    if category and category.lower() != 'all':
        expenses = expenses.filter(category__iexact=category)
    month = request.GET.get('month', '').strip()
    if month:
        expenses = expenses.filter(date__startswith=month)
    start_date = request.GET.get('start_date', '').strip()
    if start_date:
        expenses = expenses.filter(date__gte=start_date)
    end_date = request.GET.get('end_date', '').strip()
    if end_date:
        expenses = expenses.filter(date__lte=end_date)
    min_amount = request.GET.get('min_amount')
    if min_amount:
        try:
            expenses = expenses.filter(amount__gte=Decimal(min_amount))
        except (ValueError, TypeError, InvalidOperation):
            pass
    max_amount = request.GET.get('max_amount')
    if max_amount:
        try:
            expenses = expenses.filter(amount__lte=Decimal(max_amount))
        except (ValueError, TypeError, InvalidOperation):
            pass

    page = request.GET.get('page')
    if page:
        try:
            page_num = max(1, int(page))
            page_size = min(100, max(1, int(request.GET.get('page_size', 10))))
        except (ValueError, TypeError):
            page_num = 1
            page_size = 10
        paginator = Paginator(expenses, page_size)
        try:
            p_obj = paginator.page(page_num)
        except EmptyPage:
            p_obj = []
        serializer = ExpenseSerializer(p_obj, many=True, context={'request': request})
        return Response({
            'count': paginator.count,
            'total_pages': paginator.num_pages,
            'current_page': page_num,
            'page_size': page_size,
            'has_next': p_obj.has_next() if hasattr(p_obj, 'has_next') else False,
            'has_previous': p_obj.has_previous() if hasattr(p_obj, 'has_previous') else False,
            'results': serializer.data,
        })

    serializer = ExpenseSerializer(expenses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_expense(request):
    serializer = ExpenseSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def expense_detail(request, pk):
    try:
        expense = Expense.objects.get(pk=pk, user=request.user)
    except Expense.DoesNotExist:
        return Response({"detail": "Expense record not found."}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = ExpenseSerializer(expense, context={'request': request})
        return Response(serializer.data)

    elif request.method in ['PUT', 'PATCH']:
        partial = (request.method == 'PATCH')
        serializer = ExpenseSerializer(expense, data=request.data, partial=partial, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        expense.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ================================
# Budget APIs
# ================================

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def budgets_list_create(request):
    if request.method == 'GET':
        budgets = Budget.objects.filter(user=request.user)
        month = request.GET.get('month')
        if month:
            budgets = budgets.filter(month=month)
        serializer = BudgetSerializer(budgets, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        category = request.data.get('category') or None
        month = request.data.get('month') or timezone.now().strftime('%Y-%m')
        
        # Check if already exists for user, category, month
        existing = Budget.objects.filter(user=request.user, category=category, month=month).first()
        if existing:
            serializer = BudgetSerializer(existing, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer = BudgetSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def budget_detail(request, pk):
    try:
        budget = Budget.objects.get(pk=pk, user=request.user)
    except Budget.DoesNotExist:
        return Response({"detail": "Budget record not found."}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = BudgetSerializer(budget)
        return Response(serializer.data)

    elif request.method in ['PUT', 'PATCH']:
        partial = (request.method == 'PATCH')
        serializer = BudgetSerializer(budget, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        budget.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ================================
# Unified Transactions API (Pagination, Filtering, Search & CSV)
# ================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_transactions(request):
    user = request.user
    txn_type = request.GET.get('type', 'all').lower().strip()
    search = request.GET.get('search', '').strip()
    category = request.GET.get('category', '').strip()
    month = request.GET.get('month', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    min_amount = request.GET.get('min_amount')
    max_amount = request.GET.get('max_amount')
    sort_by = request.GET.get('sort_by', 'date-desc')
    export_format = request.GET.get('export', '').lower().strip()

    def apply_filters(qs):
        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(category__icontains=search)
            )
        if category and category.lower() != 'all':
            qs = qs.filter(category__iexact=category)
        if month:
            qs = qs.filter(date__startswith=month)
        if start_date:
            qs = qs.filter(date__gte=start_date)
        if end_date:
            qs = qs.filter(date__lte=end_date)
        if min_amount:
            try:
                qs = qs.filter(amount__gte=Decimal(min_amount))
            except (ValueError, TypeError, InvalidOperation):
                pass
        if max_amount:
            try:
                qs = qs.filter(amount__lte=Decimal(max_amount))
            except (ValueError, TypeError, InvalidOperation):
                pass
        return qs

    fields = ('id', 'type', 'title', 'amount', 'category', 'date', 'description', 'receipt', 'created_at')

    sort_mapping = {
        'date-desc': ('-date', '-created_at'),
        'date-asc': ('date', 'created_at'),
        'amount-desc': ('-amount', '-date'),
        'amount-asc': ('amount', 'date'),
    }
    order_fields = sort_mapping.get(sort_by, ('-date', '-created_at'))

    inc_filtered = apply_filters(Income.objects.filter(user=user))
    exp_filtered = apply_filters(Expense.objects.filter(user=user))

    if txn_type == 'income':
        qs = inc_filtered.order_by().annotate(
            type=Value('income', output_field=CharField())
        ).values(*fields).order_by(*order_fields)
        total_income = inc_filtered.aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        total_expense = Decimal('0.00')
        total_count = inc_filtered.count()
    elif txn_type == 'expense':
        qs = exp_filtered.order_by().annotate(
            type=Value('expense', output_field=CharField())
        ).values(*fields).order_by(*order_fields)
        total_income = Decimal('0.00')
        total_expense = exp_filtered.aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        total_count = exp_filtered.count()
    else:
        inc_annotated = inc_filtered.order_by().annotate(
            type=Value('income', output_field=CharField())
        ).values(*fields)
        exp_annotated = exp_filtered.order_by().annotate(
            type=Value('expense', output_field=CharField())
        ).values(*fields)
        qs = inc_annotated.union(exp_annotated).order_by(*order_fields)
        total_income = inc_filtered.aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        total_expense = exp_filtered.aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        total_count = inc_filtered.count() + exp_filtered.count()

    # CSV Export
    if export_format == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        date_str = timezone.now().strftime('%Y-%m-%d')
        response['Content-Disposition'] = f'attachment; filename="FinSight_Transactions_{date_str}.csv"'
        writer = csv.writer(response)
        writer.writerow(['Type', 'Title', 'Amount', 'Category', 'Date', 'Description', 'Receipt URL', 'Created At'])
        for item in qs:
            receipt_file = item.get('receipt')
            receipt_url = request.build_absolute_uri(settings.MEDIA_URL + str(receipt_file)) if receipt_file else ''
            writer.writerow([
                item['type'].upper(),
                item['title'],
                float(item['amount']),
                item['category'],
                item['date'].strftime('%Y-%m-%d') if item.get('date') else '',
                item.get('description', '') or '',
                receipt_url,
                item['created_at'].isoformat() if item.get('created_at') else '',
            ])
        return response

    # Pagination
    try:
        page = max(1, int(request.GET.get('page', 1)))
        page_size = min(100, max(1, int(request.GET.get('page_size', 10))))
    except (ValueError, TypeError):
        page = 1
        page_size = 10

    paginator = Paginator(qs, page_size)
    try:
        page_obj = paginator.page(page)
    except EmptyPage:
        page_obj = []

    results = []
    for item in page_obj:
        receipt_file = item.get('receipt')
        receipt_url = request.build_absolute_uri(settings.MEDIA_URL + str(receipt_file)) if receipt_file else None
        results.append({
            'id': item['id'],
            'type': item['type'],
            'title': item['title'],
            'amount': float(item['amount']),
            'category': item['category'],
            'date': item['date'].strftime('%Y-%m-%d') if item.get('date') else None,
            'description': item.get('description', '') or '',
            'receipt': receipt_url,
            'created_at': item['created_at'].isoformat() if item.get('created_at') else None,
        })

    return Response({
        'count': total_count,
        'total_pages': paginator.num_pages,
        'current_page': page,
        'page_size': page_size,
        'has_next': page_obj.has_next() if hasattr(page_obj, 'has_next') else False,
        'has_previous': page_obj.has_previous() if hasattr(page_obj, 'has_previous') else False,
        'summary': {
            'filtered_income': float(total_income),
            'filtered_expense': float(total_expense),
            'filtered_net': float(total_income - total_expense),
            'total_count': total_count,
        },
        'results': results,
    })


# ================================
# Analytics & Summary API
# ================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def analytics_summary(request):
    user = request.user
    today = timezone.now().date()
    selected_month = request.GET.get('month') or today.strftime('%Y-%m')

    # Overall Totals
    total_income = Income.objects.filter(user=user).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
    total_expense = Expense.objects.filter(user=user).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
    total_balance = total_income - total_expense
    savings_rate = 0
    if total_income > 0:
        savings_rate = round(float((total_balance / total_income) * 100), 1)

    # Current/Selected Month Totals
    month_income = Income.objects.filter(user=user, date__startswith=selected_month).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
    month_expense = Expense.objects.filter(user=user, date__startswith=selected_month).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
    month_balance = month_income - month_expense

    # Category Expenses breakdown for selected month (or all if requested)
    scope_expenses = Expense.objects.filter(user=user)
    filter_by_month = request.GET.get('filter_by_month', 'true').lower() == 'true'
    if filter_by_month:
        scope_expenses = scope_expenses.filter(date__startswith=selected_month)

    cat_expense_qs = scope_expenses.values('category').annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')

    cat_total_sum = sum(c['total'] for c in cat_expense_qs) or Decimal('1.00')
    category_expenses = [
        {
            'category': c['category'],
            'total': float(c['total']),
            'count': c['count'],
            'percentage': round(float((c['total'] / cat_total_sum) * 100), 1)
        }
        for c in cat_expense_qs
    ]

    # Category Incomes breakdown
    scope_incomes = Income.objects.filter(user=user)
    if filter_by_month:
        scope_incomes = scope_incomes.filter(date__startswith=selected_month)
        
    cat_income_qs = scope_incomes.values('category').annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')

    category_incomes = [
        {
            'category': c['category'],
            'total': float(c['total']),
            'count': c['count']
        }
        for c in cat_income_qs
    ]

    # Monthly Cashflow Trend (Past 6 months)
    all_expenses = Expense.objects.filter(user=user)
    all_incomes = Income.objects.filter(user=user)
    
    # Collect unique YYYY-MM
    months_set = set()
    for d in all_expenses.values_list('date', flat=True):
        if d:
            months_set.add(d.strftime('%Y-%m'))
    for d in all_incomes.values_list('date', flat=True):
        if d:
            months_set.add(d.strftime('%Y-%m'))
    months_set.add(today.strftime('%Y-%m'))
    sorted_months = sorted(list(months_set))[-6:]

    monthly_cashflow = []
    for m in sorted_months:
        inc = all_incomes.filter(date__startswith=m).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        exp = all_expenses.filter(date__startswith=m).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        monthly_cashflow.append({
            'month': m,
            'income': float(inc),
            'expense': float(exp),
            'net': float(inc - exp)
        })

    # Budgets for selected month
    budgets = Budget.objects.filter(user=user, month=selected_month)
    budget_data = []
    overall_budget = None
    for b in budgets:
        if not b.category:
            overall_budget = {
                'id': b.id,
                'amount': float(b.amount),
                'spent': float(month_expense),
                'remaining': float(b.amount - month_expense),
                'percentage': round(float((month_expense / b.amount) * 100) if b.amount > 0 else 0, 1),
            }
        else:
            cat_spent = scope_expenses.filter(category=b.category).aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
            budget_data.append({
                'id': b.id,
                'category': b.category,
                'amount': float(b.amount),
                'spent': float(cat_spent),
                'remaining': float(b.amount - cat_spent),
                'percentage': round(float((cat_spent / b.amount) * 100) if b.amount > 0 else 0, 1),
            })

    # Recent Transactions (Combined latest 10)
    recent_incomes = Income.objects.filter(user=user).order_by('-date', '-id')[:10]
    recent_expenses = Expense.objects.filter(user=user).order_by('-date', '-id')[:10]
    
    combined = []
    for i in recent_incomes:
        combined.append({
            'id': i.id,
            'type': 'income',
            'title': i.title,
            'amount': float(i.amount),
            'category': i.category,
            'date': i.date.strftime('%Y-%m-%d'),
            'description': i.description,
            'receipt': request.build_absolute_uri(i.receipt.url) if i.receipt else None,
            'created_at': i.created_at.isoformat() if i.created_at else None,
        })
    for e in recent_expenses:
        combined.append({
            'id': e.id,
            'type': 'expense',
            'title': e.title,
            'amount': float(e.amount),
            'category': e.category,
            'date': e.date.strftime('%Y-%m-%d'),
            'description': e.description,
            'receipt': request.build_absolute_uri(e.receipt.url) if e.receipt else None,
            'created_at': e.created_at.isoformat() if e.created_at else None,
        })
    
    combined.sort(key=lambda x: (x['date'], x.get('created_at') or ''), reverse=True)
    recent_transactions = combined[:10]
    total_transactions_count = Income.objects.filter(user=user).count() + Expense.objects.filter(user=user).count()

    return Response({
        'summary': {
            'total_income': float(total_income),
            'total_expense': float(total_expense),
            'total_balance': float(total_balance),
            'savings_rate': savings_rate,
            'month_income': float(month_income),
            'month_expense': float(month_expense),
            'month_balance': float(month_balance),
            'selected_month': selected_month,
            'total_transactions_count': total_transactions_count,
        },
        'category_expenses': category_expenses,
        'category_incomes': category_incomes,
        'monthly_cashflow': monthly_cashflow,
        'budget_overview': {
            'overall': overall_budget,
            'categories': budget_data,
        },
        'recent_transactions': recent_transactions,
    })


# ================================
# Auth & Profile APIs
# ================================

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegisterSerializer
    permission_classes = [AllowAny]


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['username'] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        profile, _ = Profile.objects.get_or_create(user=self.user)
        data['user'] = {
            'username': self.user.username,
            'email': self.user.email,
            'full_name': profile.full_name,
            'currency': profile.currency,
            'currency_symbol': profile.currency_symbol,
        }
        return data


class LoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh_token")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            return Response({"message": "Successfully logged out."}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"message": "Successfully logged out."}, status=status.HTTP_200_OK)


class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile)
        return Response(serializer.data)

    def put(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not old_password or not new_password:
            return Response({"detail": "Both old and new passwords are required."}, status=status.HTTP_400_BAD_REQUEST)

        if not user.check_password(old_password):
            return Response({"detail": "Incorrect current password."}, status=status.HTTP_400_BAD_REQUEST)

        if len(new_password) < 6:
            return Response({"detail": "New password must be at least 6 characters."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()
        return Response({"message": "Password changed successfully."}, status=status.HTTP_200_OK)
