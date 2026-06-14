from rest_framework import serializers
from .models import User, Admin, Staff, Customer, Address, FavoriteProduct


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email',
            'phone_number', 'date_of_birth', 'gender',
            'is_active', 'avatar_url', 'role',
        ]
        read_only_fields = ['id', 'role']


class AdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Admin
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email',
            'phone_number', 'date_of_birth', 'gender',
            'is_active', 'avatar_url', 'role', 'position',
        ]
        read_only_fields = ['id', 'role']


class StaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = Staff
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email',
            'phone_number', 'date_of_birth', 'gender',
            'is_active', 'avatar_url', 'role', 'employment_type',
        ]
        read_only_fields = ['id', 'role']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email',
            'phone_number', 'date_of_birth', 'gender',
            'is_active', 'avatar_url', 'role',
            'height', 'weight', 'foot_length',
        ]
        read_only_fields = ['id', 'role']


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)
    first_name = serializers.CharField(max_length=255, required=False, default='')
    last_name = serializers.CharField(max_length=255, required=False, default='')
    phone_number = serializers.CharField(max_length=10, required=False, default='')
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    gender = serializers.CharField(max_length=10, required=False, allow_blank=True)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ['id', 'address']
        read_only_fields = ['id']


class FavoriteProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = FavoriteProduct
        fields = [
            'id', 'product_id', 'name', 'origin',
            'price', 'stock', 'status', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class CreateStaffSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)
    first_name = serializers.CharField(max_length=255, required=False, default='')
    last_name = serializers.CharField(max_length=255, required=False, default='')
    phone_number = serializers.CharField(max_length=10, required=False, default='')
    employment_type = serializers.CharField(max_length=100, required=False, default='full-time')


class CreateCustomerSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)
    first_name = serializers.CharField(max_length=255, required=False, default='')
    last_name = serializers.CharField(max_length=255, required=False, default='')
    phone_number = serializers.CharField(max_length=10, required=False, default='')
    height = serializers.FloatField(required=False, allow_null=True)
    weight = serializers.FloatField(required=False, allow_null=True)
    foot_length = serializers.FloatField(required=False, allow_null=True)
