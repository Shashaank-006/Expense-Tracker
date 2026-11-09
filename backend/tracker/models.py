from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Income(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='incomes')
    title = models.CharField(max_length=150)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=50)
    date = models.DateField()
    description = models.TextField(blank=True, default="")
    receipt = models.FileField(upload_to='receipts/%Y/%m/', null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f"{self.title} - {self.amount}"


class Expense(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expenses')
    title = models.CharField(max_length=150)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=50)
    date = models.DateField()
    description = models.TextField(blank=True, default="")
    receipt = models.FileField(upload_to='receipts/%Y/%m/', null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f"{self.title} - {self.amount}"


class Budget(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.CharField(max_length=50, blank=True, null=True, help_text="Category name or null/empty for overall budget")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    month = models.CharField(max_length=7, help_text="Format: YYYY-MM")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-month', 'category']

    def __str__(self):
        cat = self.category if self.category else "Overall"
        return f"{self.user.username} - {cat} ({self.month}): {self.amount}"


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=100, blank=True)
    currency = models.CharField(max_length=10, default="INR")
    currency_symbol = models.CharField(max_length=5, default="₹")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.username


from django.db.models.signals import post_delete
from django.dispatch import receiver
import os


@receiver(post_delete, sender=Income)
@receiver(post_delete, sender=Expense)
def auto_delete_receipt_file_on_delete(sender, instance, **kwargs):
    if instance.receipt:
        try:
            if instance.receipt.path and os.path.isfile(instance.receipt.path):
                os.remove(instance.receipt.path)
        except Exception:
            pass

