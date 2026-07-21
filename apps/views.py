from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import TemplateView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import login
from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta
from .models import (
    Product, Order, OrderItem, Category, Review,
    SellerProfile, UserProfile, SearchHistory, PremiumPlan, PremiumPurchase
)


def _get_products_base():
    """Barcha mahsulotlar uchun asosiy queryset — reklama va premium tepada"""
    return Product.objects.select_related(
        'category', 'seller'
    ).prefetch_related('reviews').order_by(
        '-is_ad', '-seller__premium_plan', '-is_featured', '-created_at'
    )


# ─── LOGOUT ─────────────────────────────────────────────────────────
def logout_view(request):
    """Oddiy <a href> havola orqali chiqish uchun (Django 5 LogoutView faqat POST qabul qiladi)"""
    from django.contrib.auth import logout
    if request.user.is_authenticated:
        logout(request)
    return redirect('products')


# ─── REGISTER ───────────────────────────────────────────────────────
def register_view(request):
    if request.user.is_authenticated:
        return redirect('products')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        role = request.POST.get('role', 'buyer')

        error = None
        if not username or not password:
            error = "Login va parol kiritilishi shart"
        elif password != password2:
            error = "Parollar mos kelmadi"
        elif len(password) < 4:
            error = "Parol kamida 4 ta belgidan iborat bo'lishi kerak"
        elif User.objects.filter(username=username).exists():
            error = "Bu login allaqachon band"
        elif email and User.objects.filter(email=email).exists():
            error = "Bu email allaqachon ro'yxatdan o'tgan"

        if error:
            return render(request, 'auth/register.html', {
                'error': error, 'username': username, 'email': email,
                'first_name': first_name, 'last_name': last_name, 'phone': phone,
            })

        user = User.objects.create_user(
            username=username, email=email, password=password,
            first_name=first_name, last_name=last_name
        )

        # Profil
        avatar = request.FILES.get('avatar')
        UserProfile.objects.create(user=user, phone=phone, avatar=avatar)

        if role == 'seller':
            shop_name = request.POST.get('shop_name', username + " do'koni").strip()
            shop_phone = request.POST.get('shop_phone', phone).strip()
            location = request.POST.get('shop_location', '').strip()
            delivery_price = request.POST.get('delivery_price', 0) or 0
            SellerProfile.objects.create(
                user=user, shop_name=shop_name, phone=shop_phone,
                location=location, delivery_price=delivery_price
            )

        login(request, user)
        return redirect('products')

    return render(request, 'auth/register.html')


# ─── PRODUCTS LIST ──────────────────────────────────────────────────
class ProductListView(TemplateView):
    template_name = 'product/products.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Reklama va premium mahsulotlar eng tepada
        products = _get_products_base()

        q = self.request.GET.get('q', '')
        category_id = self.request.GET.get('category', '')
        condition = self.request.GET.get('condition', '')
        min_price = self.request.GET.get('min_price', '')
        max_price = self.request.GET.get('max_price', '')
        sort_by = self.request.GET.get('sort', '')

        if q:
            products = products.filter(
                Q(name__icontains=q) | Q(brand__icontains=q) | Q(description__icontains=q)
            )
        if category_id:
            products = products.filter(category_id=category_id)
        if condition:
            products = products.filter(condition=condition)
        if min_price:
            products = products.filter(price__gte=min_price)
        if max_price:
            products = products.filter(price__lte=max_price)

        if sort_by == 'price_asc':
            products = products.order_by('price')
        elif sort_by == 'price_desc':
            products = products.order_by('-price')
        elif sort_by == 'popular':
            products = products.order_by('-views_count')
        elif sort_by == 'top_rated':
            products = products.order_by('-is_featured')
        elif sort_by == 'sold':
            products = products.order_by('-sold_count')

        # Ad mahsulotlar (muddati o'tmagan)
        ad_products = _get_products_base().filter(
            is_ad=True
        ).filter(
            Q(ad_until__isnull=True) | Q(ad_until__gt=timezone.now())
        )[:4]

        sale_products = _get_products_base().filter(is_sale=True)[:6]

        wishlist_ids = set()
        if self.request.user.is_authenticated:
            from .models import Wishlist
            wishlist_ids = set(
                Wishlist.objects.filter(user=self.request.user).values_list('product_id', flat=True)
            )

        context.update({
            'products': products,
            'categories': Category.objects.all(),
            'top_categories': Category.objects.filter(is_top=True),
            'ad_products': ad_products,
            'sale_products': sale_products,
            'wishlist_ids': wishlist_ids,
        })
        return context


# ─── SEARCH ─────────────────────────────────────────────────────────
import json as _json

def search_api(request):
    """Real-time qidiruv uchun JSON API"""
    from django.http import JsonResponse
    q = request.GET.get('q', '').strip()
    if len(q) < 1:
        return JsonResponse({'results': [], 'q': q})

    products = _get_products_base().filter(
        Q(name__icontains=q) | Q(brand__icontains=q) |
        Q(model_name__icontains=q)
    )[:8]

    results = []
    for p in products:
        results.append({
            'id': p.id,
            'name': p.name,
            'brand': p.brand or '',
            'price': str(p.price),
            'old_price': str(p.old_price) if p.old_price else '',
            'image': p.image.url if p.image else '',
            'category': p.category.name if p.category else '',
            'is_sale': p.is_sale,
            'sale_label': p.sale_label or '',
            'discount': p.discount_percent or 0,
            'in_stock': p.in_stock,
            'condition': p.get_condition_display(),
        })

    return JsonResponse({'results': results, 'q': q, 'total': products.count()})


def search_view(request):
    q = request.GET.get('q', '').strip()
    products = []
    recent_searches = []

    if q:
        products = _get_products_base().filter(
            Q(name__icontains=q) | Q(brand__icontains=q) |
            Q(description__icontains=q) | Q(model_name__icontains=q) |
            Q(storage__icontains=q) | Q(color__icontains=q)
        )

        # Filtrlar
        condition = request.GET.get('condition', '')
        sort_by = request.GET.get('sort', '')
        category_id = request.GET.get('category', '')
        min_price = request.GET.get('min_price', '')
        max_price = request.GET.get('max_price', '')
        only_sale = request.GET.get('sale', '')
        only_stock = request.GET.get('in_stock', '')

        if condition: products = products.filter(condition=condition)
        if category_id: products = products.filter(category_id=category_id)
        if min_price: products = products.filter(price__gte=min_price)
        if max_price: products = products.filter(price__lte=max_price)
        if only_sale: products = products.filter(is_sale=True)
        if only_stock: products = products.filter(in_stock=True)

        if sort_by == 'price_asc': products = products.order_by('price')
        elif sort_by == 'price_desc': products = products.order_by('-price')
        elif sort_by == 'popular': products = products.order_by('-views_count')
        elif sort_by == 'sold': products = products.order_by('-sold_count')
        elif sort_by == 'newest': products = products.order_by('-created_at')

        # Tarixga saqlash
        if request.user.is_authenticated:
            SearchHistory.objects.create(user=request.user, query=q, results_count=products.count())
            recent_searches = SearchHistory.objects.filter(
                user=request.user
            ).values('query').annotate(c=Count('id')).order_by('-c')[:8]
        else:
            sk = request.session.session_key
            if not sk:
                request.session.create()
                sk = request.session.session_key
            SearchHistory.objects.create(session_key=sk, query=q, results_count=products.count())
    else:
        if request.user.is_authenticated:
            recent_searches = SearchHistory.objects.filter(
                user=request.user
            ).values('query').annotate(c=Count('id')).order_by('-c')[:10]

    popular_searches = SearchHistory.objects.values('query').annotate(
        c=Count('id')
    ).order_by('-c')[:12]

    top_sold = _get_products_base().filter(sold_count__gt=0).order_by('-sold_count')[:8]
    sale_products = _get_products_base().filter(is_sale=True)[:6]
    ad_products = _get_products_base().filter(is_ad=True).filter(
        Q(ad_until__isnull=True) | Q(ad_until__gt=timezone.now())
    )[:4]

    return render(request, 'product/search.html', {
        'q': q,
        'products': products,
        'recent_searches': recent_searches,
        'popular_searches': popular_searches,
        'top_sold': top_sold,
        'sale_products': sale_products,
        'ad_products': ad_products,
        'categories': Category.objects.all(),
    })


# ─── CART ────────────────────────────────────────────────────────────
class CartDetailView(LoginRequiredMixin, ListView):
    template_name = 'cart/shoping-cart.html'
    context_object_name = 'cart_items'
    login_url = '/login/'

    def get_queryset(self):
        cart = Order.objects.filter(user=self.request.user, is_status='pending').first()
        return cart.items.select_related('product').all() if cart else []

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart = Order.objects.filter(user=self.request.user, is_status='pending').first()
        context['cart'] = cart
        return context


@login_required(login_url='/login/')
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart, _ = Order.objects.get_or_create(user=request.user, is_status='pending')
    item, created = OrderItem.objects.get_or_create(order=cart, product=product, defaults={'count': 1})
    if not created:
        item.count += 1
        item.save()
    return redirect('cart_detail')


@login_required(login_url='/login/')
def remove_from_cart(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id, order__user=request.user, order__is_status='pending')
    item.delete()
    return redirect('cart_detail')


@login_required(login_url='/login/')
def update_cart_item(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id, order__user=request.user, order__is_status='pending')
    action = request.POST.get('action')
    if action == 'increase':
        item.count += 1
        item.save()
    elif action == 'decrease':
        if item.count > 1:
            item.count -= 1
            item.save()
        else:
            item.delete()
    return redirect('cart_detail')


# ─── CHECKOUT ────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def checkout_view(request):
    cart = Order.objects.filter(user=request.user, is_status='pending').first()
    if not cart or not cart.items.exists():
        return redirect('products')

    if request.method == 'POST':
        cart.phone = request.POST.get('phone')
        cart.address = request.POST.get('address')
        cart.payment_method = request.POST.get('payment_method')
        cart.description = request.POST.get('description', '')
        cart.is_status = 'confirmed'
        cart.save()

        # Sotilgan sonini oshirish
        for item in cart.items.all():
            item.product.sold_count += item.count
            item.product.save(update_fields=['sold_count'])

        return render(request, 'check/checkout.html', {'order': cart})

    return render(request, 'check/checkout.html', {'cart': cart})


# ─── REVIEW ──────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def add_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        rating = max(0, min(10, int(request.POST.get('rating', 5))))
        comment = request.POST.get('comment', '').strip()
        if comment:
            Review.objects.update_or_create(
                product=product, author=request.user,
                defaults={'rating': rating, 'comment': comment}
            )
    # Detail sahifaga redirect
    referer = request.META.get('HTTP_REFERER', '')
    if referer:
        return redirect(referer)
    return redirect('product_detail', pk=product_id)


# ─── SELLER DASHBOARD ────────────────────────────────────────────────
@login_required(login_url='/login/')
def seller_dashboard(request):
    try:
        seller = request.user.seller_profile
    except SellerProfile.DoesNotExist:
        return redirect('become_seller')

    products = Product.objects.filter(seller=seller).order_by('-created_at')
    orders = Order.objects.filter(
        items__product__seller=seller, is_status__in=['confirmed', 'processing', 'shipped', 'delivered']
    ).distinct().order_by('-created_at')[:20]
    premium_plans = PremiumPlan.objects.all()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            seller.shop_name = request.POST.get('shop_name', seller.shop_name)
            seller.phone = request.POST.get('phone', seller.phone)
            seller.location = request.POST.get('location', seller.location)
            seller.delivery_info = request.POST.get('delivery_info', seller.delivery_info)
            seller.delivery_price = request.POST.get('delivery_price') or 0
            seller.free_delivery_from = request.POST.get('free_delivery_from') or None
            if 'logo' in request.FILES:
                seller.logo = request.FILES['logo']
            seller.save()

        elif action == 'add_product':
            Product.objects.create(
                seller=seller,
                name=request.POST.get('name'),
                brand=request.POST.get('brand'),
                model_name=request.POST.get('model_name'),
                description=request.POST.get('description'),
                price=request.POST.get('price', 0),
                old_price=request.POST.get('old_price') or None,
                condition=request.POST.get('condition', 'new'),
                storage=request.POST.get('storage'),
                ram=request.POST.get('ram'),
                color=request.POST.get('color'),
                battery=request.POST.get('battery'),
                screen_size=request.POST.get('screen_size'),
                camera=request.POST.get('camera'),
                os=request.POST.get('os'),
                sim=request.POST.get('sim'),
                in_stock=request.POST.get('in_stock') == 'on',
                category_id=request.POST.get('category') or None,
                image=request.FILES.get('image'),
            )

        elif action == 'delete_product':
            Product.objects.filter(id=request.POST.get('product_id'), seller=seller).delete()

        elif action == 'buy_premium':
            plan_id = request.POST.get('plan_id')
            plan = get_object_or_404(PremiumPlan, id=plan_id)
            # Simulate payment success
            seller.premium_plan = plan.plan_type
            seller.premium_until = timezone.now() + timedelta(days=plan.duration_days)
            seller.save()
            PremiumPurchase.objects.create(seller=seller, plan=plan, amount=plan.price, is_paid=True)

        elif action == 'boost_product':
            # Mahsulotni reklamaga qo'yish
            pid = request.POST.get('product_id')
            days = int(request.POST.get('days', 7))
            Product.objects.filter(id=pid, seller=seller).update(
                is_ad=True,
                ad_until=timezone.now() + timedelta(days=days)
            )

        return redirect('seller_dashboard')

    return render(request, 'seller/dashboard.html', {
        'seller': seller,
        'products': products,
        'orders': orders,
        'categories': Category.objects.all(),
        'premium_plans': premium_plans,
        'total_sold': sum(p.sold_count for p in products),
        'total_views': sum(p.views_count for p in products),
    })


@login_required(login_url='/login/')
def become_seller(request):
    if hasattr(request.user, 'seller_profile'):
        return redirect('seller_dashboard')
    if request.method == 'POST':
        SellerProfile.objects.create(
            user=request.user,
            shop_name=request.POST.get('shop_name'),
            phone=request.POST.get('phone'),
            location=request.POST.get('location'),
            delivery_price=request.POST.get('delivery_price', 0) or 0,
        )
        return redirect('seller_dashboard')
    return render(request, 'seller/become_seller.html')


# ─── ADMIN ───────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def admin_dashboard_view(request):
    if not request.user.is_staff:
        return redirect('products')
    all_orders = Order.objects.exclude(is_status='pending').order_by('-created_at')
    total_sales = sum(o.total_order_price for o in all_orders if o.is_status == 'delivered')
    return render(request, 'dashboard/index.html', {
        'orders': all_orders,
        'total_sales': total_sales,
        'pending_count': Order.objects.filter(is_status='confirmed').count(),
        'products_count': Product.objects.count(),
    })


# ─── PROFIL ──────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def profile_view(request):
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)

    saved = False
    if request.method == 'POST':
        action = request.POST.get('action', '')

        if action == 'update_name':
            request.user.first_name = request.POST.get('first_name', '').strip()
            request.user.last_name = request.POST.get('last_name', '').strip()
            request.user.save()
            saved = True

        elif action == 'update_avatar':
            if 'avatar' in request.FILES:
                profile.avatar = request.FILES['avatar']
                profile.save()
            saved = True

        elif action == 'update_phone':
            profile.phone = request.POST.get('phone', '').strip()
            profile.save()
            saved = True

        elif action == 'update_location':
            profile.location = request.POST.get('location', '').strip()
            profile.save()
            saved = True

        elif action == 'update_lang':
            lang = request.POST.get('language', 'uz')
            if lang in ['uz', 'ru', 'en']:
                profile.language = lang
                profile.save()
            saved = True

        return redirect('/profile/?saved=1')

    saved = request.GET.get('saved') == '1'
    orders = list(Order.objects.filter(
        user=request.user
    ).exclude(is_status='pending').order_by('-created_at')[:10])

    cart = Order.objects.filter(user=request.user, is_status='pending').first()
    cart_items = list(cart.items.select_related('product').all()) if cart else []
    cart_count = sum(i.count for i in cart_items)
    delivered_count = Order.objects.filter(user=request.user, is_status='delivered').count()

    return render(request, 'auth/profile.html', {
        'profile': profile,
        'orders': orders,
        'cart_items': cart_items,
        'cart_count': cart_count,
        'delivered_count': delivered_count,
        'saved': saved,
    })


# ─── WISHLIST ────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def toggle_wishlist(request, product_id):
    from .models import Wishlist
    product = get_object_or_404(Product, id=product_id)
    obj, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        obj.delete()
    return redirect(request.META.get('HTTP_REFERER', 'products'))


@login_required(login_url='/login/')
def wishlist_view(request):
    from .models import Wishlist
    items = Wishlist.objects.filter(user=request.user).select_related('product', 'product__category', 'product__seller')
    return render(request, 'product/wishlist.html', {'items': items})


# ─── MAHSULOT DETAIL ─────────────────────────────────────────────────
def product_detail_page(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.views_count += 1
    product.save(update_fields=['views_count'])

    from .models import Wishlist, ProductImage
    in_wishlist = request.user.is_authenticated and Wishlist.objects.filter(user=request.user, product=product).exists()
    images = ProductImage.objects.filter(product=product)
    related = Product.objects.filter(category=product.category).exclude(pk=pk)[:6]

    return render(request, 'product/detail.html', {
        'product': product,
        'in_wishlist': in_wishlist,
        'images': images,
        'related': related,
    })


# ─── CHAT ────────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def chat_list(request):
    from .models import ChatRoom
    rooms = ChatRoom.objects.filter(buyer=request.user).select_related('seller', 'product')
    return render(request, 'chat/list.html', {'rooms': rooms})


@login_required(login_url='/login/')
def chat_room(request, room_id):
    from .models import ChatRoom, ChatMessage
    room = get_object_or_404(ChatRoom, id=room_id, buyer=request.user)
    room.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if text:
            ChatMessage.objects.create(room=room, sender=request.user, text=text)
        return redirect('chat_room', room_id=room_id)

    messages = room.messages.all()
    return render(request, 'chat/room.html', {'room': room, 'messages': messages})


@login_required(login_url='/login/')
def start_chat(request, product_id):
    from .models import ChatRoom
    product = get_object_or_404(Product, id=product_id)
    if not product.seller:
        return redirect('products')
    if product.seller.user == request.user:
        return redirect('products')

    room, _ = ChatRoom.objects.get_or_create(buyer=request.user, seller=product.seller, defaults={'product': product})
    return redirect('chat_room', room_id=room.id)


# ─── BILDIRISHNOMALAR ────────────────────────────────────────────────
@login_required(login_url='/login/')
def notifications_view(request):
    from .models import Notification
    notifs = request.user.notifications.all()[:30]
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'notif/list.html', {'notifs': notifs})


# ─── PAROL O'ZGARTIRISH ──────────────────────────────────────────────
@login_required(login_url='/login/')
def change_password(request):
    from django.contrib.auth import update_session_auth_hash
    error = None
    if request.method == 'POST':
        old_pass = request.POST.get('old_password', '')
        new_pass = request.POST.get('new_password', '')
        new_pass2 = request.POST.get('new_password2', '')

        if not request.user.check_password(old_pass):
            error = "Eski parol noto'g'ri"
        elif new_pass != new_pass2:
            error = "Yangi parollar mos kelmadi"
        elif len(new_pass) < 4:
            error = "Parol kamida 4 ta belgidan iborat bo'lishi kerak"
        else:
            request.user.set_password(new_pass)
            request.user.save()
            update_session_auth_hash(request, request.user)
            return redirect('/profile/?saved=1')

    return render(request, 'auth/change_password.html', {'error': error})


# ─── PROMO KOD ───────────────────────────────────────────────────────
@login_required(login_url='/login/')
def apply_promo(request):
    from django.http import JsonResponse
    from .models import PromoCode
    code = request.POST.get('code', '').strip().upper()
    try:
        promo = PromoCode.objects.get(code=code)
        if promo.is_valid:
            return JsonResponse({'ok': True, 'discount': promo.discount_percent, 'code': code})
        return JsonResponse({'ok': False, 'error': 'Promo kod muddati tugagan yoki ishlatilgan'})
    except PromoCode.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'Promo kod topilmadi'})


# ─── SELLER CHAT (seller tomonidan) ──────────────────────────────────
@login_required(login_url='/login/')
def seller_chat_list(request):
    from .models import ChatRoom
    try:
        seller = request.user.seller_profile
    except SellerProfile.DoesNotExist:
        return redirect('products')
    rooms = ChatRoom.objects.filter(seller=seller).select_related('buyer', 'product')
    return render(request, 'chat/seller_list.html', {'rooms': rooms})


@login_required(login_url='/login/')
def seller_chat_room(request, room_id):
    from .models import ChatRoom, ChatMessage
    try:
        seller = request.user.seller_profile
    except SellerProfile.DoesNotExist:
        return redirect('products')
    room = get_object_or_404(ChatRoom, id=room_id, seller=seller)
    room.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if text:
            ChatMessage.objects.create(room=room, sender=request.user, text=text)
        return redirect('seller_chat_room', room_id=room_id)

    messages = room.messages.all()
    return render(request, 'chat/room.html', {'room': room, 'messages': messages, 'is_seller': True})
