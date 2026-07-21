from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


# ─── FOYDALANUVCHI PROFILI ──────────────────────────────────────────
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True)
    language = models.CharField(max_length=10, default='uz', choices=[('uz',"O'zbek"),('ru','Русский'),('en','English')])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


# ─── SOTUVCHI PROFILI ───────────────────────────────────────────────
class SellerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='seller_profile')
    shop_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    location = models.CharField(max_length=300)
    delivery_info = models.TextField(blank=True, null=True)
    delivery_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    free_delivery_from = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    logo = models.ImageField(upload_to='sellers/', blank=True, null=True)
    is_verified = models.BooleanField(default=False)

    # Premium / Reklama
    class PremiumPlan(models.TextChoices):
        FREE = 'free', 'Bepul'
        BASIC = 'basic', 'Basic (Top kategoriya)'
        PRO = 'pro', 'Pro (Barcha sahifada top)'
        VIP = 'vip', 'VIP (Reklama banneri)'

    premium_plan = models.CharField(max_length=20, choices=PremiumPlan.choices, default=PremiumPlan.FREE)
    premium_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_premium(self):
        if self.premium_plan == 'free':
            return False
        if self.premium_until and self.premium_until < timezone.now():
            return False
        return True

    @property
    def premium_days_left(self):
        if self.premium_until and self.premium_until > timezone.now():
            return (self.premium_until - timezone.now()).days
        return 0

    def __str__(self):
        return self.shop_name

    class Meta:
        verbose_name = "Sotuvchi"
        verbose_name_plural = "Sotuvchilar"


# ─── KATEGORIYA ─────────────────────────────────────────────────────
class Category(models.Model):
    name = models.CharField(max_length=200)
    icon = models.CharField(max_length=10, blank=True, null=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    is_top = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['order', 'name']
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"


# ─── MAHSULOT ────────────────────────────────────────────────────────
class Product(models.Model):
    seller = models.ForeignKey(SellerProfile, on_delete=models.CASCADE, related_name='products', null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products', null=True, blank=True)

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    old_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    brand = models.CharField(max_length=100, blank=True, null=True)
    model_name = models.CharField(max_length=100, blank=True, null=True)

    class ConditionChoice(models.TextChoices):
        NEW = 'new', 'Yangi'
        LIKE_NEW = 'like_new', 'Yangiday'
        GOOD = 'good', 'Yaxshi holda'
        ACCEPTABLE = 'acceptable', "Qoniqarli holda"

    condition = models.CharField(max_length=20, choices=ConditionChoice.choices, default=ConditionChoice.NEW)
    storage = models.CharField(max_length=50, blank=True, null=True)
    ram = models.CharField(max_length=50, blank=True, null=True)
    color = models.CharField(max_length=50, blank=True, null=True)
    battery = models.CharField(max_length=50, blank=True, null=True)
    screen_size = models.CharField(max_length=50, blank=True, null=True)
    camera = models.CharField(max_length=100, blank=True, null=True)
    os = models.CharField(max_length=100, blank=True, null=True)
    sim = models.CharField(max_length=50, blank=True, null=True)

    in_stock = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    # Aksiya
    is_sale = models.BooleanField(default=False, verbose_name="Aksiyada")
    sale_label = models.CharField(max_length=50, blank=True, null=True, verbose_name="Aksiya yorlig'i (masalan: HOT SALE)")
    sale_until = models.DateTimeField(null=True, blank=True, verbose_name="Aksiya tugash vaqti")

    is_ad = models.BooleanField(default=False)  # Reklama
    ad_until = models.DateTimeField(null=True, blank=True)  # Reklama muddati
    views_count = models.PositiveIntegerField(default=0)
    sold_count = models.PositiveIntegerField(default=0)  # Sotilgan soni

    created_at = models.DateTimeField(auto_now_add=True)
    update_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def discount_percent(self):
        if self.old_price and self.old_price > self.price:
            return int((1 - self.price / self.old_price) * 100)
        return None

    @property
    def avg_rating(self):
        reviews = self.reviews.all()
        if not reviews.exists():
            return None
        total = sum(r.rating for r in reviews)
        return round(total / reviews.count(), 1)

    @property
    def review_count(self):
        return self.reviews.count()

    @property
    def is_ad_active(self):
        if not self.is_ad:
            return False
        if self.ad_until and self.ad_until < timezone.now():
            return False
        return True

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"


# ─── PREMIUM TARIFLAR ────────────────────────────────────────────────
class PremiumPlan(models.Model):
    class PlanType(models.TextChoices):
        BASIC = 'basic', 'Basic'
        PRO = 'pro', 'Pro'
        VIP = 'vip', 'VIP'

    name = models.CharField(max_length=100)
    plan_type = models.CharField(max_length=20, choices=PlanType.choices)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.PositiveIntegerField(default=30)
    description = models.TextField(blank=True)
    features = models.JSONField(default=list)

    def __str__(self):
        return f"{self.name} — {self.price} so'm / {self.duration_days} kun"

    class Meta:
        verbose_name = "Premium tarif"
        verbose_name_plural = "Premium tariflar"


# ─── PREMIUM XARID ───────────────────────────────────────────────────
class PremiumPurchase(models.Model):
    seller = models.ForeignKey(SellerProfile, on_delete=models.CASCADE, related_name='purchases')
    plan = models.ForeignKey(PremiumPlan, on_delete=models.SET_NULL, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']


# ─── REYTING ─────────────────────────────────────────────────────────
class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(0), MaxValueValidator(10)])
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('product', 'author')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.author.username} → {self.product.name} ({self.rating}/10)"


# ─── QIDIRUV TARIXI ──────────────────────────────────────────────────
class SearchHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='searches', null=True, blank=True)
    session_key = models.CharField(max_length=40, blank=True, null=True)
    query = models.CharField(max_length=200)
    results_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


# ─── BUYURTMA ────────────────────────────────────────────────────────
class Order(models.Model):
    class OrderStatusChoice(models.TextChoices):
        PENDING = 'pending', 'Kutilmoqda'
        CONFIRMED = 'confirmed', 'Tasdiqlandi'
        PROCESSING = 'processing', 'Tayyorlanmoqda'
        SHIPPED = 'shipped', "Yo'lga chiqdi"
        DELIVERED = 'delivered', 'Yetkazildi'
        CANCELLED = 'cancelled', 'Bekor qilindi'
        RETURNED = 'returned', 'Qaytarildi'

    class PaymentMethodChoice(models.TextChoices):
        CASH = 'cash', 'Naqd pul'
        CARD = 'card', 'Plastik karta'
        CLICK = 'click', 'Click'
        PAYME = 'payme', 'Payme'
        UZUM = 'uzum', 'Uzum'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    description = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    update_at = models.DateTimeField(auto_now=True)
    is_status = models.CharField(max_length=30, choices=OrderStatusChoice.choices, default=OrderStatusChoice.PENDING)
    payment_method = models.CharField(max_length=20, choices=PaymentMethodChoice.choices, default=PaymentMethodChoice.CASH)

    def __str__(self):
        return f"#{self.id} — {self.user.username}"

    @property
    def total_order_price(self):
        return sum(item.item_total_price for item in self.items.all())

    class Meta:
        ordering = ['-created_at']


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='order_items')
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    count = models.IntegerField(validators=[MinValueValidator(1)])

    @property
    def item_total_price(self):
        return self.price * self.count

    def __str__(self):
        return self.product.name

    def save(self, *args, **kwargs):
        if not self.price:
            self.price = self.product.price
        super().save(*args, **kwargs)


# ─── WISHLIST ────────────────────────────────────────────────────────
class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} → {self.product.name}"


# ─── CHAT ────────────────────────────────────────────────────────────
class ChatRoom(models.Model):
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_rooms')
    seller = models.ForeignKey(SellerProfile, on_delete=models.CASCADE, related_name='chat_rooms')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='chat_rooms')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('buyer', 'seller')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.buyer.username} ↔ {self.seller.shop_name}"


class ChatMessage(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.username}: {self.text[:30]}"


# ─── BILDIRISHNOMA ───────────────────────────────────────────────────
class Notification(models.Model):
    class NType(models.TextChoices):
        ORDER = 'order', 'Zakaz'
        MESSAGE = 'message', 'Xabar'
        PROMO = 'promo', 'Aksiya'
        SYSTEM = 'system', 'Tizim'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    ntype = models.CharField(max_length=20, choices=NType.choices, default=NType.SYSTEM)
    title = models.CharField(max_length=200)
    text = models.TextField(blank=True)
    link = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username}: {self.title}"


# ─── MAHSULOT RASMLARI ───────────────────────────────────────────────
class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/gallery/')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.product.name} — rasm {self.order}"


# ─── PROMO KOD ───────────────────────────────────────────────────────
class PromoCode(models.Model):
    code = models.CharField(max_length=20, unique=True)
    discount_percent = models.PositiveIntegerField(default=10)
    max_uses = models.PositiveIntegerField(default=100)
    used_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} — {self.discount_percent}%"

    @property
    def is_valid(self):
        if not self.is_active:
            return False
        if self.used_count >= self.max_uses:
            return False
        if self.valid_until and self.valid_until < timezone.now():
            return False
        return True
