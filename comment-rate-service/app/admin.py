from django.contrib import admin
from .models import Comment

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'product_id', 'username', 'role', 'rating', 'parent', 'created_at']
    list_filter  = ['role', 'rating']
    search_fields = ['username', 'content']
