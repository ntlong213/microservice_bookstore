from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import (
    CategoryModel, BrandModel, AuthorModel, PublisherModel,
    ProductModel, BookModel, FashionModel, ElectronicModel,
    ProductImageModel, StockReservationModel, DomainStatus,
)
from .serializers import (
    CategorySerializer, CategoryFlatSerializer,
    BrandSerializer, AuthorSerializer, PublisherSerializer,
    ProductSerializer, BookSerializer, FashionSerializer, ElectronicSerializer,
    StockReservationSerializer,
)


def _get_product_serializer(discriminator):
    return {
        'book': (BookModel, BookSerializer),
        'fashion': (FashionModel, FashionSerializer),
        'electronic': (ElectronicModel, ElectronicSerializer),
    }.get(discriminator, (ProductModel, ProductSerializer))


# ── Health ────────────────────────────────────────────────────────────────────

class HealthCheck(APIView):
    def get(self, request):
        return Response({"status": "ok", "service": "product-service"})


# ── Category ──────────────────────────────────────────────────────────────────

class CategoryListView(APIView):
    """GET /api/categories/ — nested by default; ?all=true returns flat list."""
    def get(self, request):
        if request.GET.get('all') == 'true':
            cats = CategoryModel.objects.all()
            return Response(CategoryFlatSerializer(cats, many=True).data)
        roots = CategoryModel.objects.filter(parent__isnull=True)
        return Response(CategorySerializer(roots, many=True).data)

    def post(self, request):
        s = CategorySerializer(data=request.data)
        if s.is_valid():
            s.save()
            return Response(s.data, status=201)
        return Response(s.errors, status=400)


class CategoryAllView(APIView):
    """GET /api/categories/all/ — nested tree."""
    def get(self, request):
        roots = CategoryModel.objects.filter(parent__isnull=True)
        return Response(CategorySerializer(roots, many=True).data)


class CategoryDetailView(APIView):
    def _get(self, pk):
        try:
            return CategoryModel.objects.get(pk=pk)
        except CategoryModel.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Category not found"}, status=404)
        return Response(CategorySerializer(obj).data)

    def put(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Category not found"}, status=404)
        s = CategorySerializer(obj, data=request.data, partial=True)
        if s.is_valid():
            s.save()
            return Response(s.data)
        return Response(s.errors, status=400)

    def delete(self, request, pk):
        obj = self._get(pk)
        if not obj:
            return Response({"error": "Category not found"}, status=404)
        obj.delete()
        return Response(status=204)


# ── Homepage ──────────────────────────────────────────────────────────────────

class HomepageView(APIView):
    """GET /api/products/homepage/ — new arrivals, popular, recommended, best sellers."""
    def get(self, request):
        qs = ProductModel.objects.filter(status=DomainStatus.SELLING)
        new_arrivals = ProductSerializer(
            qs.order_by('-id')[:8], many=True
        ).data
        popular = ProductSerializer(
            qs.order_by('-view_count')[:8], many=True
        ).data
        best_sellers = ProductSerializer(
            qs.order_by('-avg_rating')[:8], many=True
        ).data
        return Response({
            "new_arrivals": new_arrivals,
            "popular": popular,
            "recommended": new_arrivals,
            "best_sellers": best_sellers,
        })


# ── Product List / Search ─────────────────────────────────────────────────────

class ProductListView(APIView):
    """GET /api/products/ — list with filters."""
    def get(self, request):
        qs = ProductModel.objects.all()
        discriminator = request.GET.get('type')
        category = request.GET.get('category')
        brand = request.GET.get('brand')
        status = request.GET.get('status')
        origin = request.GET.get('origin')

        if discriminator:
            qs = qs.filter(discriminator=discriminator)
        if category:
            qs = qs.filter(category_id=category)
        if brand:
            qs = qs.filter(brand_id=brand)
        if status:
            qs = qs.filter(status=status)
        if origin:
            qs = qs.filter(origin=origin)

        return Response(ProductSerializer(qs.select_related('category', 'brand'), many=True).data)


class ProductSearchView(APIView):
    """GET /api/products/search/?q= — search by name."""
    def get(self, request):
        q = request.GET.get('q', '').strip()
        if not q:
            return Response({"error": "Query parameter 'q' is required"}, status=400)
        qs = ProductModel.objects.filter(name__icontains=q)
        return Response(ProductSerializer(qs, many=True).data)


# ── Product Detail ────────────────────────────────────────────────────────────

class ProductDetailByIdView(APIView):
    """GET /api/products/<id>/"""
    def get(self, request, pk):
        try:
            product = ProductModel.objects.get(pk=pk)
        except ProductModel.DoesNotExist:
            return Response({"error": "Product not found"}, status=404)
        product.view_count += 1
        product.save(update_fields=['view_count'])
        model_cls, ser_cls = _get_product_serializer(product.discriminator)
        try:
            concrete = model_cls.objects.get(pk=pk)
            return Response(ser_cls(concrete).data)
        except model_cls.DoesNotExist:
            return Response(ProductSerializer(product).data)


class ProductDetailBySlugView(APIView):
    """GET /api/products/<slug:slug>/"""
    def get(self, request, slug):
        try:
            product = ProductModel.objects.get(slug=slug)
        except ProductModel.DoesNotExist:
            return Response({"error": "Product not found"}, status=404)
        product.view_count += 1
        product.save(update_fields=['view_count'])
        model_cls, ser_cls = _get_product_serializer(product.discriminator)
        try:
            concrete = model_cls.objects.get(pk=product.pk)
            return Response(ser_cls(concrete).data)
        except model_cls.DoesNotExist:
            return Response(ProductSerializer(product).data)


# ── Stock Reservations ────────────────────────────────────────────────────────

class ReservationCreateView(APIView):
    """POST /api/products/reservations/ — tạo stock reservation."""
    def post(self, request):
        s = StockReservationSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)
        product = s.validated_data['product']
        qty = s.validated_data['quantity']
        if product.stock < qty:
            return Response({"error": "Insufficient stock"}, status=400)
        product.stock -= qty
        product.save(update_fields=['stock'])
        reservation = s.save()
        return Response(StockReservationSerializer(reservation).data, status=201)


class ReservationListView(APIView):
    """GET /api/products/reservations/list/ — list by order_id or product_id."""
    def get(self, request):
        qs = StockReservationModel.objects.all()
        order_id = request.GET.get('order_id')
        product_id = request.GET.get('product_id')
        if order_id:
            qs = qs.filter(order_id=order_id)
        if product_id:
            qs = qs.filter(product_id=product_id)
        return Response(StockReservationSerializer(qs, many=True).data)


class ReservationDetailView(APIView):
    """GET / POST /api/products/reservations/<reservation_id>/"""
    def _get(self, reservation_id):
        try:
            return StockReservationModel.objects.get(pk=reservation_id)
        except StockReservationModel.DoesNotExist:
            return None

    def get(self, request, reservation_id):
        obj = self._get(reservation_id)
        if not obj:
            return Response({"error": "Reservation not found"}, status=404)
        return Response(StockReservationSerializer(obj).data)

    def post(self, request, reservation_id):
        obj = self._get(reservation_id)
        if not obj:
            return Response({"error": "Reservation not found"}, status=404)
        action = request.data.get('action', 'cancel')
        if action == 'cancel':
            obj.product.stock += obj.quantity
            obj.product.save(update_fields=['stock'])
            obj.status = DomainStatus.OUT_OF_STOCK.value
            obj.save(update_fields=['status'])
            return Response({"message": "Reservation cancelled, stock restored"})
        return Response({"error": "Unknown action"}, status=400)


class ReservationConfirmView(APIView):
    """POST /api/products/reservations/<reservation_id>/confirm/"""
    def post(self, request, reservation_id):
        try:
            obj = StockReservationModel.objects.get(pk=reservation_id)
        except StockReservationModel.DoesNotExist:
            return Response({"error": "Reservation not found"}, status=404)
        obj.status = DomainStatus.SELLING.value
        obj.save(update_fields=['status'])
        return Response({"message": "Reservation confirmed"})


# ── Admin Product Management ──────────────────────────────────────────────────

class AdminProductListView(APIView):
    """GET /api/admin/products/ | POST /api/admin/products/"""
    def get(self, request):
        qs = ProductModel.objects.select_related('category', 'brand').all()
        return Response(ProductSerializer(qs, many=True).data)

    def post(self, request):
        discriminator = request.data.get('discriminator', 'product')
        _, ser_cls = _get_product_serializer(discriminator)
        s = ser_cls(data=request.data)
        if s.is_valid():
            instance = s.save()
            return Response(ser_cls(instance).data, status=201)
        return Response(s.errors, status=400)


class AdminProductDetailView(APIView):
    """PUT /api/admin/products/<id>/ | DELETE /api/admin/products/<id>/"""
    def _get(self, pk):
        try:
            return ProductModel.objects.get(pk=pk)
        except ProductModel.DoesNotExist:
            return None

    def put(self, request, pk):
        product = self._get(pk)
        if not product:
            return Response({"error": "Product not found"}, status=404)
        model_cls, ser_cls = _get_product_serializer(product.discriminator)
        try:
            concrete = model_cls.objects.get(pk=pk)
        except model_cls.DoesNotExist:
            concrete = product
            ser_cls = ProductSerializer
        s = ser_cls(concrete, data=request.data, partial=True)
        if s.is_valid():
            s.save()
            return Response(s.data)
        return Response(s.errors, status=400)

    def delete(self, request, pk):
        product = self._get(pk)
        if not product:
            return Response({"error": "Product not found"}, status=404)
        product.delete()
        return Response(status=204)


# ── Brand / Author / Publisher ────────────────────────────────────────────────

class BrandListView(APIView):
    def get(self, request):
        return Response(BrandSerializer(BrandModel.objects.all(), many=True).data)

    def post(self, request):
        s = BrandSerializer(data=request.data)
        if s.is_valid():
            s.save()
            return Response(s.data, status=201)
        return Response(s.errors, status=400)


class AuthorListView(APIView):
    def get(self, request):
        return Response(AuthorSerializer(AuthorModel.objects.all(), many=True).data)

    def post(self, request):
        s = AuthorSerializer(data=request.data)
        if s.is_valid():
            s.save()
            return Response(s.data, status=201)
        return Response(s.errors, status=400)


class PublisherListView(APIView):
    def get(self, request):
        return Response(PublisherSerializer(PublisherModel.objects.all(), many=True).data)

    def post(self, request):
        s = PublisherSerializer(data=request.data)
        if s.is_valid():
            s.save()
            return Response(s.data, status=201)
        return Response(s.errors, status=400)
