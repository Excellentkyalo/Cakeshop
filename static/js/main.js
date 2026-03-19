/* ========================================
   SWEET WHISK - MAIN JAVASCRIPT
   ======================================== */

// Initialize AOS Animation
if (typeof AOS !== 'undefined') {
    AOS.init({
        duration: 1000,
        once: true,
        offset: 100
    });
}

// Loading Screen
window.addEventListener('load', () => {
    const loader = document.getElementById('loader');
    if (loader) {
        setTimeout(() => {
            loader.style.opacity = '0';
            setTimeout(() => {
                loader.style.display = 'none';
            }, 500);
        }, 1000);
    }
});

// CSRF Token Helper
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

// Cart Functions
function addToCartAPI(productId, quantity = 1) {
    fetch("/api/add-to-cart/", {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken
        },
        body: JSON.stringify({ 
            product_id: productId, 
            quantity: quantity 
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            const cartCount = document.getElementById('cart-count');
            if (cartCount) {
                cartCount.innerText = data.cart_count;
            }
            showToast('Added to cart! 🍰');
        } else {
            showToast('Failed to add to cart', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showToast('Something went wrong', 'error');
    });
}

// Update Cart Quantity
function updateCartQuantity(productId, change) {
    fetch("/api/update-cart/", {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken
        },
        body: JSON.stringify({ 
            product_id: productId, 
            change: change 
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            location.reload();
        }
    });
}

// Remove from Cart
function removeFromCart(productId) {
    if (confirm('Remove this item from cart?')) {
        fetch("/api/remove-from-cart/", {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrftoken
            },
            body: JSON.stringify({ product_id: productId })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                location.reload();
            }
        });
    }
}

// Toast Notification
function showToast(message, type = 'success') {
    const toastContainer = document.createElement('div');
    toastContainer.className = 'position-fixed bottom-0 end-0 p-3';
    toastContainer.style.zIndex = '9999';
    
    const bgColor = type === 'success' ? 'bg-success' : 'bg-danger';
    
    toastContainer.innerHTML = `
        <div class="toast show align-items-center text-white ${bgColor} border-0" role="alert">
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    document.body.appendChild(toastContainer);
    
    setTimeout(() => {
        toastContainer.remove();
    }, 3000);
}

// Cart Panel Toggle
const cartBtn = document.getElementById('cart-btn');
const cartPanel = document.getElementById('cartPanel');
const closeCartBtn = document.getElementById('closeCart');

if (cartBtn && cartPanel) {
    cartBtn.addEventListener('click', (e) => {
        e.preventDefault();
        cartPanel.classList.add('active');
    });
}

if (closeCartBtn && cartPanel) {
    closeCartBtn.addEventListener('click', () => {
        cartPanel.classList.remove('active');
    });
}

// Close cart when clicking outside
document.addEventListener('click', (e) => {
    if (cartPanel && !cartPanel.contains(e.target) && 
        cartBtn && !cartBtn.contains(e.target)) {
        cartPanel.classList.remove('active');
    }
});

// Smooth Scroll
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Navbar Scroll Effect
window.addEventListener('scroll', () => {
    const navbar = document.querySelector('.navbar');
    if (navbar) {
        if (window.scrollY > 50) {
            navbar.style.background = 'rgba(255, 255, 255, 0.95)';
            navbar.style.boxShadow = '0 5px 20px rgba(0,0,0,0.1)';
        } else {
            navbar.style.background = 'rgba(255, 255, 255, 0.8)';
            navbar.style.boxShadow = 'none';
        }
    }
});

// Form Validation
const forms = document.querySelectorAll('form');
forms.forEach(form => {
    form.addEventListener('submit', (e) => {
        const inputs = form.querySelectorAll('input[required], textarea[required]');
        let isValid = true;
        
        inputs.forEach(input => {
            if (!input.value.trim()) {
                isValid = false;
                input.style.borderColor = 'var(--deep-pink)';
            } else {
                input.style.borderColor = 'rgba(93, 64, 55, 0.2)';
            }
        });
        
        if (!isValid) {
            e.preventDefault();
            showToast('Please fill in all required fields', 'error');
        }
    });
});

// Phone Number Formatting (M-Pesa)
const phoneInputs = document.querySelectorAll('input[name="phone"]');
phoneInputs.forEach(input => {
    input.addEventListener('input', (e) => {
        let value = e.target.value.replace(/\D/g, '');
        if (value.startsWith('0')) {
            value = '254' + value.substring(1);
        }
        if (!value.startsWith('254')) {
            value = '254' + value;
        }
        e.target.value = value.substring(0, 13);
    });
});

// Price Calculator for Custom Cake Builder
function updateCakePrice() {
    const basePrice = 10;
    const sizeRange = document.getElementById('sizeRange');
    const flavorRadios = document.getElementsByName('flavor');
    const toppings = document.querySelectorAll('input[type="checkbox"]:checked');
    
    if (!sizeRange) return;
    
    let flavorPrice = 10;
    flavorRadios.forEach(radio => {
        if (radio.checked) {
            const onchange = radio.getAttribute('onchange');
            if (onchange) {
                const match = onchange.match(/\d+/);
                if (match) flavorPrice = parseInt(match[0]);
            }
        }
    });
    
    let toppingsPrice = 0;
    toppings.forEach(topping => {
        const onchange = topping.getAttribute('onchange');
        if (onchange) {
            const match = onchange.match(/\d+/);
            if (match) toppingsPrice += parseInt(match[0]);
        }
    });
    
    const sizeVal = parseInt(sizeRange.value);
    const sizeMultiplier = (sizeVal - 4) / 2;
    const total = (flavorPrice * sizeMultiplier) + toppingsPrice;
    
    const totalEl = document.getElementById('totalPrice');
    if (totalEl) {
        totalEl.innerText = `$${total.toFixed(2)}`;
    }
}

// Initialize price calculator if exists
if (document.getElementById('sizeRange')) {
    updateCakePrice();
    document.getElementById('sizeRange').addEventListener('input', updateCakePrice);
    document.querySelectorAll('input[name="flavor"], input[type="checkbox"]').forEach(input => {
        input.addEventListener('change', updateCakePrice);
    });
}

// Add Custom Cake to Cart
function addCustomToCart() {
    const totalEl = document.getElementById('totalPrice');
    if (totalEl) {
        const total = parseFloat(totalEl.innerText.replace('$', ''));
        addToCartAPI('custom', 1);
        
        // Close modal
        const modalEl = document.getElementById('cakeBuilderModal');
        if (modalEl) {
            const modal = bootstrap.Modal.getInstance(modalEl);
            if (modal) modal.hide();
        }
        
        showToast('Custom cake added to cart! 🎂');
    }
}

// Search Functionality
const searchInput = document.getElementById('productSearch');
if (searchInput) {
    searchInput.addEventListener('input', (e) => {
        const searchTerm = e.target.value.toLowerCase();
        const products = document.querySelectorAll('.product-card');
        
        products.forEach(product => {
            const name = product.querySelector('h5, .product-name');
            if (name && name.innerText.toLowerCase().includes(searchTerm)) {
                product.style.display = 'block';
            } else {
                product.style.display = 'none';
            }
        });
    });
}

// Category Filter
const categoryFilters = document.querySelectorAll('.category-filter');
categoryFilters.forEach(filter => {
    filter.addEventListener('click', (e) => {
        e.preventDefault();
        const category = filter.getAttribute('data-category');
        const products = document.querySelectorAll('.product-card');
        
        products.forEach(product => {
            const productCategory = product.getAttribute('data-category');
            if (category === 'all' || productCategory === category) {
                product.style.display = 'block';
            } else {
                product.style.display = 'none';
            }
        });
        
        // Update active state
        categoryFilters.forEach(f => f.classList.remove('active'));
        filter.classList.add('active');
    });
});

// Wishlist Functionality
function toggleWishlist(productId) {
    const btn = event.target;
    btn.classList.toggle('active');
    
    fetch("/api/toggle-wishlist/", {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken
        },
        body: JSON.stringify({ product_id: productId })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showToast(data.message);
        }
    });
}

// Order Tracking
function trackOrder(orderId) {
    window.location.href = `/order/${orderId}/`;
}

// Print Order
function printOrder() {
    window.print();
}

// Console Welcome Message
console.log('%c🍰 Sweet Whisk Cake Shop', 'font-size: 20px; color: #FF8FA3; font-weight: bold;');
console.log('%cBuilt with ❤️ and Django', 'font-size: 14px; color: #5D4037;');