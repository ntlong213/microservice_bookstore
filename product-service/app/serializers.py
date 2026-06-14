from rest_framework import serializers
from .models import (
    CategoryModel, BrandModel, AuthorModel, PublisherModel,
    ProductModel, BookModel, FashionModel, ElectronicModel,
    ProductImageModel, StockReservationModel,
)


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = CategoryModel
        fields = ['id', 'name', 'slug', 'description', 'parent', 'children']

    def get_children(self, obj):
        return CategorySerializer(obj.children.all(), many=True).data


class CategoryFlatSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryModel
        fields = ['id', 'name', 'slug', 'description', 'parent']


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandModel
        fields = ['id', 'name', 'logo_url', 'description', 'country']


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuthorModel
        fields = ['id', 'name', 'bio']


class PublisherSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublisherModel
        fields = ['id', 'name', 'address']


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImageModel
        fields = ['id', 'img_url', 'public_id', 'is_avatar', 'created_at']


_PRODUCT_BASE_FIELDS = [
    'id', 'name', 'slug', 'category', 'category_id',
    'origin', 'price', 'original_price', 'import_price',
    'stock', 'sold_count', 'rating', 'avg_rating', 'review_count',
    'image_url', 'tags', 'is_active', 'is_featured',
    'status', 'created_at', 'updated_at', 'view_count',
    'description', 'color', 'brand', 'brand_id',
    'discriminator', 'images',
]


class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category = CategoryFlatSerializer(read_only=True)
    category_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    brand = BrandSerializer(read_only=True)
    brand_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = ProductModel
        fields = _PRODUCT_BASE_FIELDS
        read_only_fields = ['id', 'slug']


class BookSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category = CategoryFlatSerializer(read_only=True)
    category_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    brand = BrandSerializer(read_only=True)
    brand_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    author = AuthorSerializer(read_only=True)
    author_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    publisher = PublisherSerializer(read_only=True)
    publisher_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = BookModel
        fields = _PRODUCT_BASE_FIELDS + [
            'author', 'author_id', 'publisher', 'publisher_id',
            'isbn', 'pub_date', 'publish_year', 'language',
            'pages', 'page_count', 'format',
        ]
        read_only_fields = ['id', 'slug']


class FashionSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category = CategoryFlatSerializer(read_only=True)
    category_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    brand = BrandSerializer(read_only=True)
    brand_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = FashionModel
        fields = _PRODUCT_BASE_FIELDS + [
            'sizes', 'colors', 'size', 'material', 'gender', 'season',
        ]
        read_only_fields = ['id', 'slug']


class ElectronicSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    category = CategoryFlatSerializer(read_only=True)
    category_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    brand = BrandSerializer(read_only=True)
    brand_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = ElectronicModel
        fields = _PRODUCT_BASE_FIELDS + [
            'model', 'model_number', 'tech_spec', 'specs',
            'warranty_period', 'condition', 'voltage',
        ]
        read_only_fields = ['id', 'slug']


class StockReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockReservationModel
        fields = [
            'id', 'product', 'order_id', 'quantity',
            'status', 'expires_at', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'updated_at']
