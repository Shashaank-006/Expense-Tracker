from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from decimal import Decimal
from datetime import date
from .models import Income, Expense, Budget, Profile


class TrackerAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        
        # Create User 1
        self.user1 = User.objects.create_user(
            username="user1",
            email="user1@example.com",
            password="Password123!"
        )
        Profile.objects.create(user=self.user1, full_name="User One")

        # Create User 2
        self.user2 = User.objects.create_user(
            username="user2",
            email="user2@example.com",
            password="Password123!"
        )
        Profile.objects.create(user=self.user2, full_name="User Two")

        # Get JWT for User 1
        res = self.client.post('/tracker/login/', {
            'username': 'user1',
            'password': 'Password123!'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.token1 = res.data['access']
        self.refresh1 = res.data['refresh']

        # Get JWT for User 2
        res = self.client.post('/tracker/login/', {
            'username': 'user2',
            'password': 'Password123!'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.token2 = res.data['access']
        self.refresh2 = res.data['refresh']

    def test_unauthenticated_requests_blocked(self):
        # Client without auth header
        res = self.client.get('/tracker/expenses/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        res = self.client.get('/tracker/incomes/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        res = self.client.get('/tracker/budgets/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        res = self.client.get('/tracker/analytics/summary/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_income_crud_and_user_isolation(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token1}')

        # Create income for User 1
        res = self.client.post('/tracker/incomes/create/', {
            'title': 'Salary',
            'amount': '50000.00',
            'category': 'Salary',
            'date': '2026-09-01',
            'description': 'Monthly salary'
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        income_id = res.data['id']

        # Fetch incomes for User 1
        res = self.client.get('/tracker/incomes/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]['title'], 'Salary')

        # Switch to User 2: Should NOT see User 1's income
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token2}')
        res = self.client.get('/tracker/incomes/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 0)

        # User 2 cannot access or delete User 1's income
        res = self.client.get(f'/tracker/incomes/{income_id}/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        res = self.client.delete(f'/tracker/incomes/{income_id}/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_expense_crud_and_user_isolation(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token1}')

        # Create expense for User 1
        res = self.client.post('/tracker/expenses/create/', {
            'title': 'Groceries Supermarket',
            'amount': '4500.50',
            'category': 'groceries',
            'date': '2026-09-05',
            'description': 'Weekly food supplies'
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        expense_id = res.data['id']

        # Fetch expenses
        res = self.client.get('/tracker/expenses/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

        # Update expense
        res = self.client.patch(f'/tracker/expenses/{expense_id}/', {
            'title': 'Groceries & Household',
            'amount': '4600.00'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['title'], 'Groceries & Household')

        # User 2 cannot access User 1's expense
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token2}')
        res = self.client.get(f'/tracker/expenses/{expense_id}/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_budget_creation_and_analytics(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token1}')

        # Create Income
        self.client.post('/tracker/incomes/create/', {
            'title': 'Client Payment',
            'amount': '80000.00',
            'category': 'Freelance',
            'date': '2026-09-01'
        })

        # Create Expense
        self.client.post('/tracker/expenses/create/', {
            'title': 'Rent',
            'amount': '25000.00',
            'category': 'rent',
            'date': '2026-09-02'
        })

        # Set Budget
        res = self.client.post('/tracker/budgets/', {
            'category': 'rent',
            'amount': '30000.00',
            'month': '2026-09'
        })
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        # Get Analytics Summary
        res = self.client.get('/tracker/analytics/summary/?month=2026-09')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        summary = res.data['summary']
        self.assertEqual(summary['total_income'], 80000.0)
        self.assertEqual(summary['total_expense'], 25000.0)
        self.assertEqual(summary['total_balance'], 55000.0)
        self.assertEqual(summary['savings_rate'], 68.8)
        self.assertEqual(len(res.data['recent_transactions']), 2)

    def test_profile_update(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token1}')

        res = self.client.get('/tracker/profile/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['username'], 'user1')

        res = self.client.put('/tracker/profile/', {
            'full_name': 'Dr. User One',
            'email': 'user1_new@example.com',
            'currency': 'USD',
            'currency_symbol': '$'
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['full_name'], 'Dr. User One')
        self.assertEqual(res.data['currency'], 'USD')
        self.assertEqual(res.data['currency_symbol'], '$')

    def test_token_refresh_workflow(self):
        # Request a new access token using valid refresh token
        res = self.client.post('/tracker/token/refresh/', {
            'refresh': self.refresh1
        })
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)
        new_access = res.data['access']
        new_refresh = res.data.get('refresh')

        # Use new access token to query protected profile endpoint
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {new_access}')
        profile_res = self.client.get('/tracker/profile/')
        self.assertEqual(profile_res.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_res.data['username'], 'user1')

        # Since ROTATE_REFRESH_TOKENS and BLACKLIST_AFTER_ROTATION are True,
        # using the old refresh token should now fail
        old_res = self.client.post('/tracker/token/refresh/', {
            'refresh': self.refresh1
        })
        self.assertEqual(old_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # But using the newly rotated refresh token succeeds
        if new_refresh:
            second_refresh_res = self.client.post('/tracker/token/refresh/', {
                'refresh': new_refresh
            })
            self.assertEqual(second_refresh_res.status_code, status.HTTP_200_OK)

    def test_logout_blacklists_refresh_token(self):
        # Login and obtain tokens
        res = self.client.post('/tracker/login/', {
            'username': 'user1',
            'password': 'Password123!'
        })
        refresh_token = res.data['refresh']

        # Call logout endpoint with refresh token
        logout_res = self.client.post('/tracker/logout/', {
            'refresh_token': refresh_token
        })
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        # Attempting to refresh with the blacklisted token should fail with 401
        refresh_res = self.client.post('/tracker/token/refresh/', {
            'refresh': refresh_token
        })
        self.assertEqual(refresh_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_server_side_pagination_and_filtering(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token1}')

        # Seed 5 Incomes
        for i in range(1, 6):
            Income.objects.create(
                user=self.user1,
                title=f"Income Project {i}",
                amount=Decimal(1000 * i),
                category="Salary" if i % 2 == 0 else "Freelance",
                date=f"2026-09-0{i}",
                description=f"Desc income {i}"
            )

        # Seed 5 Expenses
        for i in range(1, 6):
            Expense.objects.create(
                user=self.user1,
                title=f"Expense Bill {i}",
                amount=Decimal(500 * i),
                category="groceries" if i % 2 == 0 else "dining",
                date=f"2026-09-1{i}",
                description=f"Desc expense {i}"
            )

        # 1. Test pagination on 'all': 10 total items, page 1 of size 4
        res = self.client.get('/tracker/transactions/?page=1&page_size=4')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 10)
        self.assertEqual(res.data['total_pages'], 3)
        self.assertEqual(len(res.data['results']), 4)
        self.assertTrue(res.data['has_next'])
        self.assertFalse(res.data['has_previous'])
        self.assertIn('summary', res.data)
        self.assertEqual(res.data['summary']['filtered_income'], 15000.0)
        self.assertEqual(res.data['summary']['filtered_expense'], 7500.0)

        # 2. Test filter by type='income'
        res = self.client.get('/tracker/transactions/?type=income')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 5)
        self.assertTrue(all(item['type'] == 'income' for item in res.data['results']))

        # 3. Test filter by type='expense'
        res = self.client.get('/tracker/transactions/?type=expense')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 5)
        self.assertTrue(all(item['type'] == 'expense' for item in res.data['results']))

        # 4. Test search keyword
        res = self.client.get('/tracker/transactions/?search=Project 3')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['results'][0]['title'], 'Income Project 3')

        # 5. Test category filter
        res = self.client.get('/tracker/transactions/?category=groceries')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 2)

        # 6. Test amount sorting (highest first)
        res = self.client.get('/tracker/transactions/?sort_by=amount-desc')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['results'][0]['amount'], 5000.0)

        # 7. Test min and max amount filters
        res = self.client.get('/tracker/transactions/?min_amount=2000&max_amount=4000')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        for item in res.data['results']:
            self.assertTrue(2000 <= item['amount'] <= 4000)

        # 8. Test CSV Export
        res = self.client.get('/tracker/transactions/?export=csv')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res['Content-Type'], 'text/csv; charset=utf-8')
        content = res.content.decode('utf-8')
        self.assertIn('Type,Title,Amount,Category,Date,Description,Receipt URL,Created At', content)
        self.assertIn('INCOME,Income Project 1', content)

        # 9. Test User Isolation: User 2 sees 0 transactions
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token2}')
        res = self.client.get('/tracker/transactions/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 0)
        self.assertEqual(len(res.data['results']), 0)

    def test_receipt_attachment_workflow(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token1}')

        # 1. Test uploading an image receipt with an expense
        image_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4"
        uploaded_image = SimpleUploadedFile("invoice.png", image_content, content_type="image/png")

        res = self.client.post('/tracker/expenses/create/', {
            'title': 'Office Supplies',
            'amount': '1250.00',
            'category': 'groceries',
            'date': '2026-09-10',
            'description': 'Paper and pens',
            'receipt': uploaded_image,
        }, format='multipart')

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(res.data['receipt'])
        self.assertIn('/media/receipts/', res.data['receipt'])
        expense_id = res.data['id']

        # 2. Test querying via transactions endpoint returns receipt URL
        res = self.client.get('/tracker/transactions/?search=Office Supplies')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['results']), 1)
        self.assertIsNotNone(res.data['results'][0]['receipt'])
        self.assertIn('/media/receipts/', res.data['results'][0]['receipt'])

        # 3. Test uploading a PDF receipt with an income
        pdf_content = b"%PDF-1.4 sample pdf content"
        uploaded_pdf = SimpleUploadedFile("invoice.pdf", pdf_content, content_type="application/pdf")

        res = self.client.post('/tracker/incomes/create/', {
            'title': 'Consulting Fee',
            'amount': '30000.00',
            'category': 'Freelance',
            'date': '2026-09-11',
            'receipt': uploaded_pdf,
        }, format='multipart')

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(res.data['receipt'])
        self.assertTrue(res.data['receipt'].endswith('.pdf'))
        income_id = res.data['id']

        # 4. Test rejecting invalid file formats (e.g. .exe)
        invalid_file = SimpleUploadedFile("malicious.exe", b"binary content", content_type="application/octet-stream")
        res = self.client.post('/tracker/expenses/create/', {
            'title': 'Bad File Test',
            'amount': '100.00',
            'category': 'groceries',
            'date': '2026-09-12',
            'receipt': invalid_file,
        }, format='multipart')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('receipt', res.data)

        # 5. Test rejecting file size > 5MB
        huge_file = SimpleUploadedFile("huge.jpg", b"0" * (6 * 1024 * 1024), content_type="image/jpeg")
        res = self.client.post('/tracker/expenses/create/', {
            'title': 'Huge File Test',
            'amount': '100.00',
            'category': 'groceries',
            'date': '2026-09-12',
            'receipt': huge_file,
        }, format='multipart')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('receipt', res.data)

        # 6. Test clearing receipt via clear_receipt=true
        res = self.client.patch(f'/tracker/expenses/{expense_id}/', {
            'clear_receipt': 'true',
        }, format='multipart')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsNone(res.data['receipt'])

        # Verify expense in DB no longer has a receipt
        exp_obj = Expense.objects.get(id=expense_id)
        self.assertFalse(bool(exp_obj.receipt))

