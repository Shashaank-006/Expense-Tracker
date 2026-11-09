import os
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Income, Expense, Profile, Budget


class UserRegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    full_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'full_name']

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("A user with that username already exists.")
        return value

    def validate_email(self, value):
        if value and User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with that email already exists.")
        return value

    def create(self, validated_data):
        email = validated_data.get('email', '')
        full_name = validated_data.pop('full_name', '')

        user = User.objects.create_user(
            username=validated_data['username'],
            email=email,
            password=validated_data['password'],
        )
        Profile.objects.get_or_create(user=user, defaults={'full_name': full_name})
        return user


ALLOWED_RECEIPT_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.pdf'}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_receipt_file(file):
    if not file:
        return file
    if hasattr(file, 'size') and file.size > MAX_FILE_SIZE_BYTES:
        raise serializers.ValidationError("Receipt file size cannot exceed 5MB.")
    if hasattr(file, 'name'):
        ext = os.path.splitext(file.name)[1].lower()
        if ext not in ALLOWED_RECEIPT_EXTENSIONS:
            raise serializers.ValidationError(
                f"Unsupported file format '{ext}'. Allowed formats: JPG, JPEG, PNG, WEBP, PDF."
            )
    return file


class IncomeSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    clear_receipt = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Income
        fields = [
            'id', 'user', 'title', 'amount', 'category', 'date',
            'description', 'receipt', 'clear_receipt', 'created_at', 'updated_at'
        ]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        return value

    def validate_receipt(self, value):
        return validate_receipt_file(value)

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        request = self.context.get('request')
        if instance.receipt:
            if request:
                ret['receipt'] = request.build_absolute_uri(instance.receipt.url)
            else:
                ret['receipt'] = instance.receipt.url
        else:
            ret['receipt'] = None
        return ret

    def create(self, validated_data):
        validated_data.pop('clear_receipt', None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        clear_receipt = validated_data.pop('clear_receipt', False)
        new_receipt = validated_data.get('receipt')

        if (clear_receipt or (new_receipt is None and 'receipt' in validated_data)) and instance.receipt:
            try:
                if instance.receipt.path and os.path.isfile(instance.receipt.path):
                    os.remove(instance.receipt.path)
            except Exception:
                pass
            instance.receipt = None
            validated_data['receipt'] = None
        elif new_receipt and instance.receipt and new_receipt != instance.receipt:
            try:
                if instance.receipt.path and os.path.isfile(instance.receipt.path):
                    os.remove(instance.receipt.path)
            except Exception:
                pass

        return super().update(instance, validated_data)


class ExpenseSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    clear_receipt = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Expense
        fields = [
            'id', 'user', 'title', 'amount', 'category', 'date',
            'description', 'receipt', 'clear_receipt', 'created_at', 'updated_at'
        ]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        return value

    def validate_receipt(self, value):
        return validate_receipt_file(value)

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        request = self.context.get('request')
        if instance.receipt:
            if request:
                ret['receipt'] = request.build_absolute_uri(instance.receipt.url)
            else:
                ret['receipt'] = instance.receipt.url
        else:
            ret['receipt'] = None
        return ret

    def create(self, validated_data):
        validated_data.pop('clear_receipt', None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        clear_receipt = validated_data.pop('clear_receipt', False)
        new_receipt = validated_data.get('receipt')

        if (clear_receipt or (new_receipt is None and 'receipt' in validated_data)) and instance.receipt:
            try:
                if instance.receipt.path and os.path.isfile(instance.receipt.path):
                    os.remove(instance.receipt.path)
            except Exception:
                pass
            instance.receipt = None
            validated_data['receipt'] = None
        elif new_receipt and instance.receipt and new_receipt != instance.receipt:
            try:
                if instance.receipt.path and os.path.isfile(instance.receipt.path):
                    os.remove(instance.receipt.path)
            except Exception:
                pass

        return super().update(instance, validated_data)



class BudgetSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Budget
        fields = ['id', 'user', 'category', 'amount', 'month', 'created_at', 'updated_at']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Budget limit must be greater than zero.")
        return value


class ProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.EmailField(source='user.email')
    date_joined = serializers.DateTimeField(source='user.date_joined', read_only=True)

    class Meta:
        model = Profile
        fields = ['username', 'email', 'full_name', 'currency', 'currency_symbol', 'date_joined']

    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        if 'email' in user_data:
            instance.user.email = user_data['email']
            instance.user.save()

        instance.full_name = validated_data.get('full_name', instance.full_name)
        instance.currency = validated_data.get('currency', instance.currency)
        instance.currency_symbol = validated_data.get('currency_symbol', instance.currency_symbol)
        instance.save()
        return instance
