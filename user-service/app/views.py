import jwt
import datetime
import os
from django.contrib.auth.hashers import make_password, check_password
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import User, Admin, Staff, Customer, Address, FavoriteProduct
from .serializers import (
    UserSerializer, AdminSerializer, StaffSerializer, CustomerSerializer,
    RegisterSerializer, LoginSerializer, AddressSerializer,
    FavoriteProductSerializer, CreateStaffSerializer, CreateCustomerSerializer,
)

JWT_SECRET = os.environ.get('JWT_SECRET', 'jwt-secret-key-2024')


def _generate_token(user):
    payload = {
        'user_id': str(user.id),
        'username': user.username,
        'role': user.role,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24),
        'iat': datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')


def _get_user_from_token(request):
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if not token:
        return None, "No token provided"
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user = User.objects.get(id=payload['user_id'])
        return user, None
    except jwt.ExpiredSignatureError:
        return None, "Token expired"
    except (jwt.InvalidTokenError, User.DoesNotExist):
        return None, "Invalid token"


# ── Health ────────────────────────────────────────────────────────────────────

class HealthCheck(APIView):
    def get(self, request):
        return Response({"status": "ok", "service": "user-service"})


# ── Customer Auth ─────────────────────────────────────────────────────────────

class CustomerRegisterView(APIView):
    """POST /api/users/auth/register/"""
    def post(self, request):
        s = RegisterSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data
        if User.objects.filter(username=data['username']).exists():
            return Response({"error": "Username already exists"}, status=400)
        if User.objects.filter(email=data['email']).exists():
            return Response({"error": "Email already exists"}, status=400)
        user = Customer.objects.create(
            username=data['username'],
            email=data['email'],
            password=make_password(data['password']),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            phone_number=data.get('phone_number', ''),
            date_of_birth=data.get('date_of_birth'),
            gender=data.get('gender', ''),
        )
        token = _generate_token(user)
        return Response({
            "message": "Registered successfully",
            "token": token,
            "user": CustomerSerializer(user).data,
        }, status=201)


class CustomerLoginView(APIView):
    """POST /api/users/auth/login/customer/"""
    def post(self, request):
        s = LoginSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data
        try:
            user = User.objects.get(username=data['username'], role='customer')
        except User.DoesNotExist:
            return Response({"error": "Invalid credentials"}, status=401)
        if not check_password(data['password'], user.password):
            return Response({"error": "Invalid credentials"}, status=401)
        if not user.is_active:
            return Response({"error": "Account is disabled"}, status=403)
        token = _generate_token(user)
        return Response({"token": token, "user": CustomerSerializer(user).data})


class LogoutView(APIView):
    """POST /api/users/auth/logout/"""
    def post(self, request):
        return Response({"message": "Logged out successfully"})


# ── Customer Profile ──────────────────────────────────────────────────────────

class CustomerMeView(APIView):
    """GET / PUT /api/users/me/customer/"""
    def get(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            customer = Customer.objects.get(pk=user.pk)
        except Customer.DoesNotExist:
            return Response({"error": "Not a customer account"}, status=403)
        return Response(CustomerSerializer(customer).data)

    def put(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            customer = Customer.objects.get(pk=user.pk)
        except Customer.DoesNotExist:
            return Response({"error": "Not a customer account"}, status=403)
        s = CustomerSerializer(customer, data=request.data, partial=True)
        if s.is_valid():
            s.save()
            return Response(s.data)
        return Response(s.errors, status=400)


# ── Address ───────────────────────────────────────────────────────────────────

class AddressListView(APIView):
    """GET / POST /api/users/addresses/"""
    def get(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        addresses = Address.objects.filter(user=user)
        return Response(AddressSerializer(addresses, many=True).data)

    def post(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        s = AddressSerializer(data=request.data)
        if s.is_valid():
            s.save(user=user)
            return Response(s.data, status=201)
        return Response(s.errors, status=400)


class AddressDeleteView(APIView):
    """DELETE /api/users/addresses/<uuid:pk>/"""
    def delete(self, request, pk):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            address = Address.objects.get(pk=pk, user=user)
            address.delete()
            return Response(status=204)
        except Address.DoesNotExist:
            return Response({"error": "Address not found"}, status=404)


# ── Favorites ─────────────────────────────────────────────────────────────────

class FavoriteListView(APIView):
    """GET / POST /api/users/favorites/"""
    def get(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        favorites = FavoriteProduct.objects.filter(customer=user)
        return Response(FavoriteProductSerializer(favorites, many=True).data)

    def post(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        s = FavoriteProductSerializer(data=request.data)
        if s.is_valid():
            product_id = s.validated_data['product_id']
            if FavoriteProduct.objects.filter(customer=user, product_id=product_id).exists():
                return Response({"error": "Already in favorites"}, status=400)
            s.save(customer=user)
            return Response(s.data, status=201)
        return Response(s.errors, status=400)


class FavoriteDeleteView(APIView):
    """DELETE /api/users/favorites/<uuid:product_id>/"""
    def delete(self, request, product_id):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            fav = FavoriteProduct.objects.get(customer=user, product_id=product_id)
            fav.delete()
            return Response(status=204)
        except FavoriteProduct.DoesNotExist:
            return Response({"error": "Favorite not found"}, status=404)


# ── Management Auth ───────────────────────────────────────────────────────────

class AdminLoginView(APIView):
    """POST /api/management/auth/login/admin/"""
    def post(self, request):
        s = LoginSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data
        try:
            user = User.objects.get(username=data['username'], role='admin')
        except User.DoesNotExist:
            return Response({"error": "Invalid credentials"}, status=401)
        if not check_password(data['password'], user.password):
            return Response({"error": "Invalid credentials"}, status=401)
        if not user.is_active:
            return Response({"error": "Account is disabled"}, status=403)
        token = _generate_token(user)
        try:
            admin = Admin.objects.get(pk=user.pk)
            user_data = AdminSerializer(admin).data
        except Admin.DoesNotExist:
            user_data = UserSerializer(user).data
        return Response({"token": token, "user": user_data})


class StaffLoginView(APIView):
    """POST /api/management/auth/login/staff/"""
    def post(self, request):
        s = LoginSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data
        try:
            user = User.objects.get(username=data['username'], role='staff')
        except User.DoesNotExist:
            return Response({"error": "Invalid credentials"}, status=401)
        if not check_password(data['password'], user.password):
            return Response({"error": "Invalid credentials"}, status=401)
        if not user.is_active:
            return Response({"error": "Account is disabled"}, status=403)
        token = _generate_token(user)
        try:
            staff = Staff.objects.get(pk=user.pk)
            user_data = StaffSerializer(staff).data
        except Staff.DoesNotExist:
            user_data = UserSerializer(user).data
        return Response({"token": token, "user": user_data})


class ManagementLogoutView(APIView):
    """POST /api/management/auth/logout/"""
    def post(self, request):
        return Response({"message": "Logged out successfully"})


# ── Management Me ─────────────────────────────────────────────────────────────

class StaffMeView(APIView):
    """GET / PUT /api/management/me/staff/"""
    def get(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            staff = Staff.objects.get(pk=user.pk)
        except Staff.DoesNotExist:
            return Response({"error": "Not a staff account"}, status=403)
        return Response(StaffSerializer(staff).data)

    def put(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            staff = Staff.objects.get(pk=user.pk)
        except Staff.DoesNotExist:
            return Response({"error": "Not a staff account"}, status=403)
        s = StaffSerializer(staff, data=request.data, partial=True)
        if s.is_valid():
            s.save()
            return Response(s.data)
        return Response(s.errors, status=400)


class AdminMeView(APIView):
    """GET / PUT /api/management/me/admin/"""
    def get(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            admin = Admin.objects.get(pk=user.pk)
        except Admin.DoesNotExist:
            return Response({"error": "Not an admin account"}, status=403)
        return Response(AdminSerializer(admin).data)

    def put(self, request):
        user, err = _get_user_from_token(request)
        if err:
            return Response({"error": err}, status=401)
        try:
            admin = Admin.objects.get(pk=user.pk)
        except Admin.DoesNotExist:
            return Response({"error": "Not an admin account"}, status=403)
        s = AdminSerializer(admin, data=request.data, partial=True)
        if s.is_valid():
            s.save()
            return Response(s.data)
        return Response(s.errors, status=400)


# ── Staff Management (Admin only) ─────────────────────────────────────────────

class StaffListView(APIView):
    """GET / POST /api/management/staffs/"""
    def get(self, request):
        staffs = Staff.objects.all()
        return Response(StaffSerializer(staffs, many=True).data)

    def post(self, request):
        s = CreateStaffSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data
        if User.objects.filter(username=data['username']).exists():
            return Response({"error": "Username already exists"}, status=400)
        if User.objects.filter(email=data['email']).exists():
            return Response({"error": "Email already exists"}, status=400)
        staff = Staff.objects.create(
            username=data['username'],
            email=data['email'],
            password=make_password(data['password']),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            phone_number=data.get('phone_number', ''),
            employment_type=data.get('employment_type', 'full-time'),
        )
        return Response(StaffSerializer(staff).data, status=201)


class StaffDetailView(APIView):
    """GET / PUT / DELETE /api/management/staffs/<pk>/"""
    def _get(self, pk):
        try:
            return Staff.objects.get(pk=pk)
        except Staff.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Staff not found"}, status=404)
        return Response(StaffSerializer(obj).data)

    def put(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Staff not found"}, status=404)
        s = StaffSerializer(obj, data=request.data, partial=True)
        if s.is_valid():
            s.save()
            return Response(s.data)
        return Response(s.errors, status=400)

    def delete(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Staff not found"}, status=404)
        obj.delete()
        return Response(status=204)


# ── Customer Management (Admin only) ──────────────────────────────────────────

class CustomerListView(APIView):
    """GET / POST /api/management/customers/"""
    def get(self, request):
        customers = Customer.objects.all()
        return Response(CustomerSerializer(customers, many=True).data)

    def post(self, request):
        s = CreateCustomerSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        data = s.validated_data
        if User.objects.filter(username=data['username']).exists():
            return Response({"error": "Username already exists"}, status=400)
        if User.objects.filter(email=data['email']).exists():
            return Response({"error": "Email already exists"}, status=400)
        customer = Customer.objects.create(
            username=data['username'],
            email=data['email'],
            password=make_password(data['password']),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            phone_number=data.get('phone_number', ''),
            height=data.get('height'),
            weight=data.get('weight'),
            foot_length=data.get('foot_length'),
        )
        return Response(CustomerSerializer(customer).data, status=201)


class CustomerDetailView(APIView):
    """GET / PUT / DELETE /api/management/customers/<pk>/"""
    def _get(self, pk):
        try:
            return Customer.objects.get(pk=pk)
        except Customer.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Customer not found"}, status=404)
        return Response(CustomerSerializer(obj).data)

    def put(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Customer not found"}, status=404)
        s = CustomerSerializer(obj, data=request.data, partial=True)
        if s.is_valid():
            s.save()
            return Response(s.data)
        return Response(s.errors, status=400)

    def delete(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Customer not found"}, status=404)
        obj.delete()
        return Response(status=204)


# ── Token Validation (for API Gateway) ───────────────────────────────────────

class ValidateTokenView(APIView):
    """POST /api/users/auth/validate/"""
    def post(self, request):
        token = request.data.get('token', '')
        if not token:
            return Response({"valid": False, "error": "No token provided"}, status=400)
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
            return Response({"valid": True, "payload": payload})
        except jwt.ExpiredSignatureError:
            return Response({"valid": False, "error": "Token expired"}, status=401)
        except jwt.InvalidTokenError:
            return Response({"valid": False, "error": "Invalid token"}, status=401)
