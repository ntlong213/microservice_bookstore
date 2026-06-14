import uuid
from django.db import models
from django.utils.text import slugify


class DomainStatus(models.TextChoices):
    NEW = 'NEW', 'New'
    SELLING = 'SELLING', 'Selling'
    OUT_OF_STOCK = 'OUT_OF_STOCK', 'Out of Stock'
    DISCONTINUED = 'DISCONTINUED', 'Discontinued'


class DomainOrigin(models.TextChoices):
    VIETNAM = 'Vietnam', 'Vietnam'
    JAPAN = 'Japan', 'Japan'
    KOREA = 'Korea', 'Korea'
    USA = 'USA', 'USA'
    CHINA = 'China', 'China'
    OTHER = 'Other', 'Other'


class DomainColor(models.TextChoices):
    RED = 'Red', 'Red'
    BLUE = 'Blue', 'Blue'
    GREEN = 'Green', 'Green'
    BLACK = 'Black', 'Black'
    WHITE = 'White', 'White'
    OTHER = 'Other', 'Other'


class DomainLanguage(models.TextChoices):
    VIETNAMESE = 'Vietnamese', 'Vietnamese'
    ENGLISH = 'English', 'English'
    JAPANESE = 'Japanese', 'Japanese'
    CHINESE = 'Chinese', 'Chinese'
    OTHER = 'Other', 'Other'


class DomainSize(models.TextChoices):
    XS = 'XS', 'XS'
    S = 'S', 'S'
    M = 'M', 'M'
    L = 'L', 'L'
    XL = 'XL', 'XL'
    XXL = 'XXL', 'XXL'


class DomainMaterial(models.TextChoices):
    COTTON = 'Cotton', 'Cotton'
    POLYESTER = 'Polyester', 'Polyester'
    LEATHER = 'Leather', 'Leather'
    WOOL = 'Wool', 'Wool'
    OTHER = 'Other', 'Other'


class DomainGender(models.TextChoices):
    MALE = 'Male', 'Male'
    FEMALE = 'Female', 'Female'
    UNISEX = 'Unisex', 'Unisex'


class DomainSeason(models.TextChoices):
    SPRING = 'Spring', 'Spring'
    SUMMER = 'Summer', 'Summer'
    AUTUMN = 'Autumn', 'Autumn'
    WINTER = 'Winter', 'Winter'
    ALL = 'All', 'All Seasons'


class DomainCondition(models.TextChoices):
    NEW = 'New', 'New'
    USED = 'Used', 'Used'
    REFURBISHED = 'Refurbished', 'Refurbished'


class CategoryModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    description = models.TextField(blank=True, null=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
    )

    class Meta:
        db_table = 'categories'
        verbose_name = 'category'
        verbose_name_plural = 'categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class BrandModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    logo_url = models.URLField(max_length=500, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'brands'
        verbose_name = 'brand'
        verbose_name_plural = 'brands'

    def __str__(self):
        return self.name


class AuthorModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    bio = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'authors'
        verbose_name = 'author'
        verbose_name_plural = 'authors'

    def __str__(self):
        return self.name


class PublisherModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    address = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'publishers'
        verbose_name = 'publisher'
        verbose_name_plural = 'publishers'

    def __str__(self):
        return self.name


class ProductModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, null=True)
    slug = models.SlugField(max_length=300, null=True, unique=True, blank=True)
    category = models.ForeignKey(
        CategoryModel,
        on_delete=models.PROTECT,
        related_name='products',
        null=True,
        blank=True,
    )
    origin = models.CharField(
        max_length=50,
        null=True,
        choices=[(tag.value, tag.value) for tag in DomainOrigin],
    )
    price = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    original_price = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    import_price = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    stock = models.IntegerField(default=0)
    sold_count = models.IntegerField(default=0)
    rating = models.IntegerField(null=True, blank=True, default=0)
    avg_rating = models.FloatField(default=0.0)
    review_count = models.IntegerField(default=0)
    image_url = models.URLField(max_length=1000, blank=True, null=True)
    tags = models.CharField(max_length=500, blank=True, default='')
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=[(tag.value, tag.value) for tag in DomainStatus],
        default=DomainStatus.NEW.value,
    )
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)
    view_count = models.BigIntegerField(default=0)
    description = models.TextField(blank=True, null=True)
    color = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        choices=[(tag.value, tag.value) for tag in DomainColor],
    )
    brand = models.ForeignKey(
        BrandModel,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='products',
    )
    discriminator = models.CharField(max_length=255, null=True, blank=True)

    @property
    def avatar(self):
        return self.images.filter(is_avatar=True).first()

    class Meta:
        db_table = 'products'

    def save(self, *args, **kwargs):
        if not self.slug and self.name:
            base = slugify(self.name)
            slug, n = base, 1
            while ProductModel.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name or str(self.id)


class BookModel(ProductModel):
    author = models.ForeignKey(
        AuthorModel,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    publisher = models.ForeignKey(
        PublisherModel,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    isbn = models.CharField(max_length=20, blank=True, default='')
    pub_date = models.CharField(max_length=50, null=True, blank=True)
    publish_year = models.IntegerField(null=True, blank=True)
    language = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        choices=[(tag.value, tag.value) for tag in DomainLanguage],
    )
    pages = models.IntegerField(null=True, blank=True)
    page_count = models.IntegerField(null=True, blank=True)
    format = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'books'
        verbose_name = 'book'
        verbose_name_plural = 'books'

    def save(self, *args, **kwargs):
        self.discriminator = 'book'
        super().save(*args, **kwargs)


class FashionModel(ProductModel):
    sizes = models.CharField(max_length=200, blank=True, default='')
    colors = models.CharField(max_length=200, blank=True, default='')
    size = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        choices=[(tag.value, tag.value) for tag in DomainSize],
    )
    material = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        choices=[(tag.value, tag.value) for tag in DomainMaterial],
    )
    gender = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        choices=[(tag.value, tag.value) for tag in DomainGender],
    )
    season = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        choices=[(tag.value, tag.value) for tag in DomainSeason],
    )

    class Meta:
        db_table = 'fashion_products'
        verbose_name = 'fashion_product'
        verbose_name_plural = 'fashion_products'

    def save(self, *args, **kwargs):
        self.discriminator = 'fashion'
        super().save(*args, **kwargs)


class ElectronicModel(ProductModel):
    model = models.CharField(max_length=100, null=True, blank=True)
    model_number = models.CharField(max_length=100, blank=True, default='')
    tech_spec = models.JSONField(null=True, blank=True)
    specs = models.TextField(blank=True, default='')
    warranty_period = models.DateField(null=True)
    condition = models.CharField(
        max_length=50,
        null=True,
        choices=[(tag.value, tag.value) for tag in DomainCondition],
    )
    voltage = models.FloatField(null=True)

    class Meta:
        db_table = 'electronic_products'

    def save(self, *args, **kwargs):
        self.discriminator = 'electronic'
        super().save(*args, **kwargs)


class ProductImageModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        ProductModel,
        on_delete=models.CASCADE,
        related_name='images',
    )
    img_url = models.CharField(max_length=500)
    public_id = models.CharField(max_length=255, blank=True, null=True)
    is_avatar = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'product_images'
        verbose_name = 'product_image'
        verbose_name_plural = 'product_images'


class StockReservationModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        ProductModel,
        on_delete=models.CASCADE,
        related_name='reservations',
    )
    order_id = models.UUIDField(db_index=True)
    quantity = models.IntegerField()
    status = models.CharField(
        max_length=50,
        null=True,
        choices=[(tag.value, tag.value) for tag in DomainStatus],
    )
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.CharField(max_length=255, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stock_reservations'
        indexes = [
            models.Index(fields=['product', 'status']),
            models.Index(fields=['order_id']),
            models.Index(fields=['expires_at']),
        ]

    def __str__(self):
        return f"Reservation {self.id} - Product {self.product_id}"
