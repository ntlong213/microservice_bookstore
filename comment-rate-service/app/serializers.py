from rest_framework import serializers
from .models import Comment


class ReplySerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'user_id', 'username', 'role', 'content', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user_id', 'username', 'role', 'created_at', 'updated_at']


class CommentSerializer(serializers.ModelSerializer):
    replies = ReplySerializer(many=True, read_only=True)

    class Meta:
        model = Comment
        fields = [
            'id', 'product_id', 'user_id', 'username', 'role',
            'content', 'rating', 'parent', 'replies',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'user_id', 'username', 'role',
            'parent', 'replies', 'created_at', 'updated_at',
        ]


class CommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['product_id', 'content', 'rating']

    def validate_rating(self, value):
        if value is not None and not (1 <= value <= 5):
            raise serializers.ValidationError('Rating must be between 1 and 5.')
        return value


class ReplyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['content']


class ProductRatingSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    avg_rating = serializers.FloatField()
    review_count = serializers.IntegerField()
    rating_breakdown = serializers.DictField(child=serializers.IntegerField())
