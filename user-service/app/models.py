import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings


class User(AbstractUser):
    ROLE_CHOICES = (
        ("customer", "Customer"),
        ("admin", "Admin"),
        ("staff", "Staff"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_number = models.CharField(max_length=10)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    avatar_url = models.URLField(max_length=500, null=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="customer")

    # Discriminator for multi-table inheritance query
    column = models.CharField(max_length=255, null=True, blank=True)
    discriminator = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"

    class Meta:
        db_table = 'users_user'


class Admin(User):
    position = models.CharField(max_length=100)
    class Meta:
        verbose_name = "Admin"
        db_table = 'users_admin'

    def save(self, *args, **kwargs):
        self.role = 'admin'
        self.discriminator = 'admin'
        super().save(*args, **kwargs)


class Staff(User):
    employment_type = models.CharField(max_length=100)
    class Meta:
        verbose_name = "Staff"
        db_table = 'users_staff'

    def save(self, *args, **kwargs):
        self.role = 'staff'
        self.discriminator = 'staff'
        super().save(*args, **kwargs)


class Customer(User):
    height = models.FloatField(null=True, blank=True)
    weight = models.FloatField(null=True, blank=True)
    foot_length = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'users_customer'

    def save(self, *args, **kwargs):
        self.role = 'customer'
        self.discriminator = 'customer'
        super().save(*args, **kwargs)


class Address(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    address = models.CharField(max_length=500)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        to_field="id",
        db_column="user_id",
        on_delete=models.CASCADE,
        related_name="addresses",
    )

    def __str__(self):
        return f"Address: {self.address[:30]}... (User: {self.user.username})"

    class Meta:
        db_table = 'users_address'


class ProductStatus(str):
    NEW = "NEW"
    SELLING = "SELLING"
    OUT_OF_STOCK = "OUT_OF_STOCK"
    DISCONTINUED = "DISCONTINUED"


class FavoriteProduct(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        to_field="id",
        db_column="customer_id",
        on_delete=models.CASCADE,
        related_name="favorite_products",
    )
    product_id = models.UUIDField(db_index=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    origin = models.CharField(max_length=255, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock = models.IntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            (ProductStatus.NEW, "New"),
            (ProductStatus.SELLING, "Selling"),
            (ProductStatus.OUT_OF_STOCK, "Out of Stock"),
            (ProductStatus.DISCONTINUED, "Discontinued"),
        ],
        default=ProductStatus.NEW,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'users_favoriteproduct'
        unique_together = ('customer', 'product_id')
