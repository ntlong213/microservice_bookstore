from django.contrib import admin
from .models import CategoryModel, ProductModel, BrandModel, AuthorModel, PublisherModel

@admin.register(CategoryModel)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'slug']
    prepopulated_fields = {'slug': ('name',)}

@admin.register(ProductModel)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'discriminator', 'name', 'price', 'stock', 'status']
    list_filter = ['discriminator', 'status', 'category']
    search_fields = ['name']

@admin.register(BrandModel)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'country']

@admin.register(AuthorModel)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']

@admin.register(PublisherModel)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']
