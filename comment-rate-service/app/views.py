import os
import uuid
import requests
from django.db.models import Avg, Count
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Comment
from .serializers import (
    CommentSerializer,
    CommentCreateSerializer,
    ReplyCreateSerializer,
    ProductRatingSerializer,
)

PRODUCT_SERVICE_URL = os.environ.get('PRODUCT_SERVICE_URL', 'http://product-service:8000')


def _check_product_exists(product_id):
    """Check product existence via product-service."""
    try:
        r = requests.get(f'{PRODUCT_SERVICE_URL}/api/products/{product_id}/', timeout=5)
        return r.status_code == 200
    except Exception:
        # Keep UX resilient if product-service is unavailable.
        return True


def _payload_user_id(payload) -> str:
    return str(payload.get('user_id', ''))


class HealthView(APIView):
    def get(self, request):
        return Response({'status': 'ok', 'service': 'comment-rate-service'})


class CommentListCreateView(APIView):
    """
    GET  /comments/?product_id=<uuid>  - list comments of product (public)
    POST /comments/                    - customer create comment+rating (JWT required)
    """

    def get(self, request):
        product_id = request.GET.get('product_id')
        if not product_id:
            return Response({'error': 'product_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        comments = Comment.objects.filter(
            product_id=product_id,
            parent__isnull=True,
        ).prefetch_related('replies')

        return Response(CommentSerializer(comments, many=True).data)

    def post(self, request):
        payload = getattr(request, 'user_payload', None)
        if not payload:
            return Response({'error': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)

        role = payload.get('role', '')
        if role not in ('customer', 'admin'):
            return Response(
                {'error': 'Only customer can create review.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = CommentCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        product_id = serializer.validated_data['product_id']
        if not _check_product_exists(product_id):
            return Response({'error': 'Product not found.'}, status=status.HTTP_404_NOT_FOUND)

        comment = Comment.objects.create(
            product_id=product_id,
            user_id=_payload_user_id(payload),
            username=payload.get('username', 'unknown'),
            role=role,
            content=serializer.validated_data['content'],
            rating=serializer.validated_data.get('rating'),
            parent=None,
        )
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class CommentDetailView(APIView):
    """
    GET    /comments/<id>/  - detail
    PUT    /comments/<id>/  - owner updates own top-level comment
    DELETE /comments/<id>/  - owner or staff/admin
    """

    @staticmethod
    def _get_comment(pk):
        try:
            return Comment.objects.get(pk=pk)
        except Comment.DoesNotExist:
            return None

    def get(self, request, pk):
        comment = self._get_comment(pk)
        if not comment:
            return Response({'error': 'Comment not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CommentSerializer(comment).data)

    def put(self, request, pk):
        payload = getattr(request, 'user_payload', None)
        if not payload:
            return Response({'error': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)

        comment = self._get_comment(pk)
        if not comment:
            return Response({'error': 'Comment not found.'}, status=status.HTTP_404_NOT_FOUND)

        if str(comment.user_id) != _payload_user_id(payload):
            return Response({'error': 'No permission to edit this comment.'}, status=status.HTTP_403_FORBIDDEN)

        if comment.parent is not None:
            return Response({'error': 'Reply cannot be edited here.'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = CommentCreateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        if 'content' in serializer.validated_data:
            comment.content = serializer.validated_data['content']
        if 'rating' in serializer.validated_data:
            comment.rating = serializer.validated_data['rating']
        comment.save()

        return Response(CommentSerializer(comment).data)

    def delete(self, request, pk):
        payload = getattr(request, 'user_payload', None)
        if not payload:
            return Response({'error': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)

        comment = self._get_comment(pk)
        if not comment:
            return Response({'error': 'Comment not found.'}, status=status.HTTP_404_NOT_FOUND)

        role = payload.get('role', '')
        if str(comment.user_id) != _payload_user_id(payload) and role not in ('staff', 'admin'):
            return Response({'error': 'No permission to delete this comment.'}, status=status.HTTP_403_FORBIDDEN)

        comment.delete()
        return Response({'message': 'Comment deleted.'}, status=status.HTTP_200_OK)


class CommentReplyView(APIView):
    """POST /comments/<id>/reply/ - staff/admin reply a top-level comment."""

    def post(self, request, pk):
        payload = getattr(request, 'user_payload', None)
        if not payload:
            return Response({'error': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)

        role = payload.get('role', '')
        if role not in ('staff', 'admin'):
            return Response(
                {'error': 'Only staff/admin can reply.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            parent_comment = Comment.objects.get(pk=pk)
        except Comment.DoesNotExist:
            return Response({'error': 'Comment not found.'}, status=status.HTTP_404_NOT_FOUND)

        if parent_comment.parent is not None:
            return Response(
                {'error': 'Can only reply to top-level comment.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ReplyCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        reply = Comment.objects.create(
            product_id=parent_comment.product_id,
            user_id=_payload_user_id(payload),
            username=payload.get('username', 'unknown'),
            role=role,
            content=serializer.validated_data['content'],
            rating=None,
            parent=parent_comment,
        )
        return Response(CommentSerializer(reply).data, status=status.HTTP_201_CREATED)


class ProductRatingView(APIView):
    """GET /products/<product_id>/rating/ - rating summary for one product."""

    def get(self, request, product_id):
        qs = Comment.objects.filter(
            product_id=product_id,
            parent__isnull=True,
            rating__isnull=False,
        )

        agg = qs.aggregate(avg=Avg('rating'), total=Count('id'))
        avg_rating = round(agg['avg'] or 0.0, 2)
        review_count = agg['total']

        breakdown = {str(star): qs.filter(rating=star).count() for star in range(1, 6)}

        data = {
            'product_id': product_id,
            'avg_rating': avg_rating,
            'review_count': review_count,
            'rating_breakdown': breakdown,
        }
        serializer = ProductRatingSerializer(data)
        return Response(serializer.data)


class ProductRatingBatchView(APIView):
    """
    GET /ratings/?product_ids=<uuid1>,<uuid2>
    Returns: { "<uuid>": {"avg_rating": 4.5, "review_count": 12}, ... }
    """

    def get(self, request):
        ids_param = request.GET.get('product_ids', '')
        ids = []
        for part in ids_param.split(','):
            part = part.strip()
            if not part:
                continue
            try:
                ids.append(uuid.UUID(part))
            except ValueError:
                continue

        if not ids:
            return Response({})

        qs_base = Comment.objects.filter(parent__isnull=True, rating__isnull=False)

        result = {}
        for product_id in ids:
            qs = qs_base.filter(product_id=product_id)
            agg = qs.aggregate(avg=Avg('rating'), total=Count('id'))
            result[str(product_id)] = {
                'avg_rating': round(agg['avg'] or 0.0, 1),
                'review_count': agg['total'],
            }

        return Response(result)
