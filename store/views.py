# store/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum, Count, Avg
from .models import Product, Category, Order, OrderItem
from .mpesa import stk_push
import json
from datetime import datetime, timedelta

# ========================================
# HELPER FUNCTIONS
# ========================================

def get_cart(request):
    """Get cart from session"""
    cart = request.session.get('cart', {})
    return cart

def get_cart_count(request):
    """Get total items in cart"""
    cart = get_cart(request)
    return sum(cart.values())

def get_cart_total(request):
    """Get total price of cart"""
    cart = get_cart(request)
    total = 0
    for product_id, qty in cart.items():
        try:
            product = Product.objects.get(id=product_id)
            total += float(product.price) * qty
        except:
            pass
    return total

def is_superuser(user):
    """Check if user is superuser"""
    return user.is_superuser

# ========================================
# PAGE VIEWS
# ========================================

def home(request):
    """Homepage"""
    featured_products = Product.objects.filter(is_featured=True)[:4]
    return render(request, 'store/index.html', {
        'featured_products': featured_products
    })

def shop(request):
    """Shop/Products Page"""
    products = Product.objects.filter(is_available=True).order_by('-created_at')
    categories = Category.objects.all()
    category_id = request.GET.get('category')
    
    if category_id:
        products = products.filter(category_id=category_id)
    
    return render(request, 'store/shop.html', {
        'products': products,
        'categories': categories
    })

def cart_view(request):
    """Cart Page"""
    cart = get_cart(request)
    cart_items = []
    total = 0
    
    for product_id, qty in cart.items():
        try:
            product = get_object_or_404(Product, id=product_id)
            subtotal = float(product.price) * qty
            total += subtotal
            cart_items.append({
                'product': product,
                'qty': qty,
                'subtotal': round(subtotal, 2)
            })
        except:
            pass
    
    return render(request, 'store/cart.html', {
        'cart_items': cart_items,
        'total': round(total, 2)
    })

# ========================================
# CART API VIEWS
# ========================================

@csrf_exempt
def add_to_cart(request):
    """Add item to cart (AJAX)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = str(data.get('product_id'))
            qty = int(data.get('quantity', 1))
            
            cart = request.session.get('cart', {})
            
            if product_id in cart:
                cart[product_id] += qty
            else:
                cart[product_id] = qty
            
            request.session['cart'] = cart
            request.session.modified = True
            
            return JsonResponse({
                'status': 'success',
                'cart_count': get_cart_count(request)
            })
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'status': 'error'}, status=405)

@csrf_exempt
def update_cart(request):
    """Update cart quantity (AJAX)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = str(data.get('product_id'))
            change = int(data.get('change', 0))
            
            cart = request.session.get('cart', {})
            
            if product_id in cart:
                cart[product_id] += change
                if cart[product_id] <= 0:
                    del cart[product_id]
            
            request.session['cart'] = cart
            request.session.modified = True
            
            return JsonResponse({
                'status': 'success',
                'cart_count': get_cart_count(request)
            })
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'status': 'error'}, status=405)

@csrf_exempt
def remove_from_cart(request):
    """Remove item from cart (AJAX)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = str(data.get('product_id'))
            
            cart = request.session.get('cart', {})
            
            if product_id in cart:
                del cart[product_id]
            
            request.session['cart'] = cart
            request.session.modified = True
            
            return JsonResponse({
                'status': 'success',
                'cart_count': get_cart_count(request)
            })
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=400)
    
    return JsonResponse({'status': 'error'}, status=405)

# ========================================
# CHECKOUT & PAYMENT
# ========================================

def checkout(request):
    """Checkout Page"""
    if request.method == 'POST':
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        email = request.POST.get('email')
        address = request.POST.get('address')
        
        # Format phone number
        if phone.startswith('0'):
            phone = '254' + phone[1:]
        
        cart = get_cart(request)
        if not cart:
            messages.error(request, 'Your cart is empty')
            return redirect('cart')
        
        # Calculate total
        total_price = 0
        for product_id, qty in cart.items():
            try:
                product = Product.objects.get(id=product_id)
                total_price += float(product.price) * qty
            except:
                pass
        
        # Create order
        order = Order.objects.create(
            name=name,
            phone=phone,
            email=email,
            address=address,
            total_price=total_price,
            status='Pending'
        )
        
        # Create order items
        for product_id, qty in cart.items():
            try:
                product = Product.objects.get(id=product_id)
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    price=product.price
                )
            except:
                pass
        
        # Trigger M-Pesa
        try:
            response = stk_push(
                phone=phone,
                amount=int(total_price),
                account_reference=f"Order-{order.id}",
                transaction_desc="Cake Payment"
            )
            
            if "ResponseCode" in response and response["ResponseCode"] == "0":
                return render(request, 'store/waiting_payment.html', {'order': order})
            else:
                messages.error(request, 'M-Pesa request failed. Please try again.')
                return redirect('checkout')
        except Exception as e:
            messages.error(request, f'Payment error: {str(e)}')
            return redirect('checkout')
    
    cart_total = get_cart_total(request)
    return render(request, 'store/checkout.html', {'total': cart_total})

@csrf_exempt
def mpesa_callback(request):
    """M-Pesa Callback Handler"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            result_code = data.get('Body', {}).get('stkCallback', {}).get('ResultCode', 1)
            
            if result_code == 0:
                # Payment successful
                order = Order.objects.filter(status='Pending').order_by('-created_at').first()
                if order:
                    order.status = 'Paid'
                    order.mpesa_receipt = data.get('Body', {}).get('stkCallback', {}).get('CheckoutRequestID', '')
                    order.save()
                    
                    # Send email
                    try:
                        send_order_email(order)
                    except:
                        pass
            
            return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
        except Exception as e:
            return JsonResponse({"ResultCode": 1, "ResultDesc": str(e)})
    
    return JsonResponse({"error": "Invalid method"}, status=405)

def order_success(request, order_id):
    """Order Success Page"""
    return render(request, 'store/success.html', {'order_id': order_id})

# ========================================
# USER AUTHENTICATION
# ========================================

def register_view(request):
    """User Registration"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        
        if password != password2:
            messages.error(request, 'Passwords do not match')
            return redirect('register')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered')
            return redirect('register')
        
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=name.split()[0] if ' ' in name else name,
            last_name=' '.join(name.split()[1:]) if ' ' in name else ''
        )
        user.save()
        
        login(request, user)
        messages.success(request, 'Account created successfully!')
        return redirect('dashboard')
    
    return render(request, 'store/register.html')

def login_view(request):
    """User Login"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid email or password')
    
    return render(request, 'store/login.html')

def logout_view(request):
    """User Logout"""
    logout(request)
    return redirect('home')

def dashboard_view(request):
    """User Dashboard"""
    if not request.user.is_authenticated:
        return redirect('login')
    
    orders = Order.objects.filter(email=request.user.email).order_by('-created_at')
    
    # User Statistics
    total_orders = orders.count()
    total_spent = orders.filter(status='Paid').aggregate(Sum('total_price'))['total_price__sum'] or 0
    pending_orders = orders.filter(status='Pending').count()
    
    context = {
        'orders': orders,
        'total_orders': total_orders,
        'total_spent': total_spent,
        'pending_orders': pending_orders,
    }
    
    return render(request, 'store/dashboard.html', context)

def order_detail_view(request, order_id):
    """Order Detail Page"""
    if not request.user.is_authenticated:
        return redirect('login')
    
    order = get_object_or_404(Order, id=order_id, email=request.user.email)
    return render(request, 'store/order_detail.html', {'order': order})

# ========================================
# ADMIN DASHBOARD VIEWS
# ========================================

@login_required
@user_passes_test(is_superuser)
def admin_dashboard(request):
    """Admin Dashboard - Sales Analytics"""
    
    # Total Statistics
    total_orders = Order.objects.count()
    total_revenue = Order.objects.filter(status='Paid').aggregate(Sum('total_price'))['total_price__sum'] or 0
    total_products = Product.objects.count()
    total_customers = Order.objects.values('email').distinct().count()
    
    # Stock Statistics
    in_stock = Product.objects.filter(stock_status='in_stock').count()
    out_of_stock = Product.objects.filter(stock_status='out_of_stock').count()
    low_stock_products = Product.objects.filter(stock_status='low_stock')[:5]
    
    # Recent Orders
    recent_orders = Order.objects.select_related().prefetch_related('items').order_by('-created_at')[:10]
    
    # Sales by Status
    pending_orders = Order.objects.filter(status='Pending').count()
    paid_orders = Order.objects.filter(status='Paid').count()
    failed_orders = Order.objects.filter(status='Failed').count()
    
    # Top Selling Products
    top_products = Product.objects.annotate(
        total_sold=Count('orderitem')
    ).order_by('-total_sold')[:5]
    
    # Revenue Last 7 Days
    today = datetime.now()
    last_7_days = today - timedelta(days=7)
    revenue_7_days = Order.objects.filter(
        status='Paid',
        created_at__gte=last_7_days
    ).aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    # Monthly Revenue
    current_month = today.month
    current_year = today.year
    monthly_revenue = Order.objects.filter(
        status='Paid',
        created_at__month=current_month,
        created_at__year=current_year
    ).aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    # Average Order Value
    avg_order = Order.objects.filter(status='Paid').aggregate(Avg('total_price'))['total_price__avg'] or 0
    
    context = {
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'total_products': total_products,
        'total_customers': total_customers,
        'in_stock': in_stock,
        'out_of_stock': out_of_stock,
        'low_stock_products': low_stock_products,
        'recent_orders': recent_orders,
        'pending_orders': pending_orders,
        'paid_orders': paid_orders,
        'failed_orders': failed_orders,
        'top_products': top_products,
        'revenue_7_days': revenue_7_days,
        'monthly_revenue': monthly_revenue,
        'avg_order_value': round(avg_order, 2),
        'now': today,
        'django_version': '5.0',
    }
    
    return render(request, 'store/admin_dashboard.html', context)

@login_required
@user_passes_test(is_superuser)
def admin_orders(request):
    """Admin - View All Orders"""
    orders = Order.objects.select_related().prefetch_related('items').order_by('-created_at')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        orders = orders.filter(status=status)
    
    return render(request, 'store/admin_orders.html', {'orders': orders})

@login_required
@user_passes_test(is_superuser)
def admin_products(request):
    """Admin - Manage Products"""
    products = Product.objects.select_related('category').all()
    categories = Category.objects.all()
    return render(request, 'store/admin_products.html', {
        'products': products,
        'categories': categories
    })

@login_required
@user_passes_test(is_superuser)
def admin_inventory(request):
    """Admin Inventory Management"""
    products = Product.objects.select_related('category').all().order_by('-created_at')
    
    # Statistics
    total_products = products.count()
    in_stock = products.filter(stock_status='in_stock').count()
    low_stock = products.filter(stock_status='low_stock').count()
    out_of_stock = products.filter(stock_status='out_of_stock').count()
    
    # Low stock products (for alerts)
    low_stock_products = products.filter(stock_status='low_stock')
    
    context = {
        'products': products,
        'total_products': total_products,
        'in_stock': in_stock,
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
        'low_stock_products': low_stock_products,
    }
    
    return render(request, 'store/admin_inventory.html', context)

@login_required
@user_passes_test(is_superuser)
def update_order_status(request, order_id):
    """Admin - Update Order Status"""
    if request.method == 'POST':
        order = get_object_or_404(Order, id=order_id)
        status = request.POST.get('status')
        order.status = status
        order.save()
        messages.success(request, f'Order #{order_id} status updated to {status}')
    return redirect('admin_orders')

@login_required
@user_passes_test(is_superuser)
def update_stock(request, product_id):
    """Update product stock quantity"""
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        stock_quantity = int(request.POST.get('stock_quantity', 0))
        product.stock_quantity = stock_quantity
        product.save()  # This will auto-update stock_status
        messages.success(request, f'{product.name} stock updated to {stock_quantity}')
    return redirect('admin_inventory')

@login_required
@user_passes_test(is_superuser)
def toggle_availability(request, product_id):
    """Toggle product availability"""
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        product.is_available = not product.is_available
        product.save()
        
        if product.is_available:
            messages.success(request, f'{product.name} is now available')
        else:
            messages.success(request, f'{product.name} is now hidden')
    
    return redirect('admin_inventory')

# ========================================
# EMAIL FUNCTION
# ========================================

def send_order_email(order):
    """Send order confirmation email"""
    try:
        subject = f'Order Confirmation - Sweet Whisk #{order.id}'
        html_message = render_to_string('store/emails/order_confirmation.html', {'order': order})
        plain_message = f"Thank you for your order #{order.id}. Total: ${order.total_price}"
        
        send_mail(
            subject,
            plain_message,
            settings.DEFAULT_FROM_EMAIL,
            [order.email],
            html_message=html_message,
            fail_silently=False,
        )
    except Exception as e:
        print(f"Email error: {e}")