// ========================================
// Uzum Market - Main JavaScript File
// Enhanced Interactivity and AJAX Functions
// ========================================

// Global Variables
let cartCount = 0;
let wishlistItems = [];

// DOM Ready Function
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    loadCartCount();
    setupLazyLoading();
    setupInfiniteScroll();
    initializeSearchSuggestions();
});

// Initialize Application
function initializeApp() {
    // Check for dark mode preference
    if (localStorage.getItem('darkMode') === 'enabled') {
        enableDarkMode();
    }
    
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Check for notification permission
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
}

// Setup Event Listeners
function setupEventListeners() {
    // Search form submission
    const searchForm = document.querySelector('.search-form');
    if (searchForm) {
        searchForm.addEventListener('submit', handleSearch);
    }
    
    // Mobile menu toggle
    const mobileMenuToggle = document.querySelector('.navbar-toggler');
    if (mobileMenuToggle) {
        mobileMenuToggle.addEventListener('click', toggleMobileMenu);
    }
    
    // Quantity controls
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('quantity-btn')) {
            handleQuantityChange(e);
        }
    });
    
    // Price range filter
    const priceRange = document.querySelector('#priceRange');
    if (priceRange) {
        priceRange.addEventListener('input', updatePriceFilter);
    }
    
    // Category filters
    const categoryFilters = document.querySelectorAll('.category-filter');
    categoryFilters.forEach(filter => {
        filter.addEventListener('change', applyFilters);
    });
    
    // Sort dropdown
    const sortSelect = document.querySelector('#sortSelect');
    if (sortSelect) {
        sortSelect.addEventListener('change', applySorting);
    }
    
    // Newsletter subscription
    const newsletterForm = document.querySelector('.newsletter-form');
    if (newsletterForm) {
        newsletterForm.addEventListener('submit', subscribeNewsletter);
    }
    
    // Contact form
    const contactForm = document.querySelector('#contactForm');
    if (contactForm) {
        contactForm.addEventListener('submit', submitContactForm);
    }
    
    // Review submission
    const reviewForm = document.querySelector('#reviewForm');
    if (reviewForm) {
        reviewForm.addEventListener('submit', submitReview);
    }
    
    // Image upload preview
    const imageInputs = document.querySelectorAll('input[type="file"]');
    imageInputs.forEach(input => {
        input.addEventListener('change', previewImage);
    });
    
    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });
}

// Cart Functions
async function addToCart(productId, quantity = 1) {
    try {
        showLoading();
        
        const response = await fetch(`/cart/add/${productId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: JSON.stringify({quantity: quantity})
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Product added to cart!', 'success');
            updateCartCount();
            updateCartSidebar();
            animateCartIcon();
        } else {
            showNotification(data.message || 'Error adding to cart', 'error');
        }
    } catch (error) {
        console.error('Error adding to cart:', error);
        showNotification('Network error. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

async function removeFromCart(cartItemId) {
    try {
        showLoading();
        
        const response = await fetch(`/cart/remove/${cartItemId}`, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Item removed from cart', 'success');
            updateCartCount();
            updateCartSidebar();
            // Remove item from DOM
            const cartItem = document.querySelector(`[data-cart-item="${cartItemId}"]`);
            if (cartItem) {
                cartItem.remove();
            }
        } else {
            showNotification(data.message || 'Error removing item', 'error');
        }
    } catch (error) {
        console.error('Error removing from cart:', error);
        showNotification('Network error. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

async function updateCartQuantity(cartItemId, quantity) {
    try {
        const response = await fetch(`/cart/update/${cartItemId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: JSON.stringify({quantity: quantity})
        });
        
        const data = await response.json();
        
        if (data.success) {
            updateCartCount();
            updateCartTotal();
        } else {
            showNotification(data.message || 'Error updating quantity', 'error');
        }
    } catch (error) {
        console.error('Error updating quantity:', error);
        showNotification('Network error. Please try again.', 'error');
    }
}

async function loadCartCount() {
    try {
        const response = await fetch('/api/cart/count');
        const data = await response.json();
        updateCartBadge(data.count);
        cartCount = data.count;
    } catch (error) {
        console.error('Error loading cart count:', error);
    }
}

function updateCartBadge(count) {
    const cartBadge = document.querySelector('.cart-badge');
    if (cartBadge) {
        cartBadge.textContent = count;
        cartBadge.style.display = count > 0 ? 'inline' : 'none';
    }
}

function animateCartIcon() {
    const cartIcon = document.querySelector('.fa-shopping-cart');
    if (cartIcon) {
        cartIcon.classList.add('animate__animated', 'animate__bounce');
        setTimeout(() => {
            cartIcon.classList.remove('animate__animated', 'animate__bounce');
        }, 1000);
    }
}

// Wishlist Functions
async function toggleWishlist(productId) {
    try {
        const response = await fetch(`/wishlist/add/${productId}`, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification(data.message, 'success');
            
            // Update wishlist button state
            const wishlistBtn = document.querySelector(`[onclick="toggleWishlist(${productId})"]`);
            if (wishlistBtn) {
                const icon = wishlistBtn.querySelector('i');
                if (data.added) {
                    icon.classList.add('text-danger');
                    wishlistBtn.classList.add('active');
                } else {
                    icon.classList.remove('text-danger');
                    wishlistBtn.classList.remove('active');
                }
            }
        } else {
            showNotification(data.message || 'Error updating wishlist', 'error');
        }
    } catch (error) {
        console.error('Error updating wishlist:', error);
        showNotification('Network error. Please try again.', 'error');
    }
}

// Search Functions
function handleSearch(e) {
    e.preventDefault();
    const formData = new FormData(e.target);
    const query = formData.get('q');
    
    if (query.trim()) {
        // Add to search history
        addToSearchHistory(query);
        
        // Perform search
        window.location.href = `/search?q=${encodeURIComponent(query)}`;
    }
}

function initializeSearchSuggestions() {
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        let debounceTimer;
        
        searchInput.addEventListener('input', function() {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => {
                showSearchSuggestions(this.value);
            }, 300);
        });
        
        searchInput.addEventListener('focus', function() {
            if (this.value.trim()) {
                showSearchSuggestions(this.value);
            }
        });
        
        document.addEventListener('click', function(e) {
            if (!e.target.closest('.search-container')) {
                hideSearchSuggestions();
            }
        });
    }
}

async function showSearchSuggestions(query) {
    if (query.length < 2) {
        hideSearchSuggestions();
        return;
    }
    
    try {
        const response = await fetch(`/api/search/suggestions?q=${encodeURIComponent(query)}`);
        const data = await response.json();
        
        if (data.suggestions && data.suggestions.length > 0) {
            displaySearchSuggestions(data.suggestions);
        } else {
            hideSearchSuggestions();
        }
    } catch (error) {
        console.error('Error fetching suggestions:', error);
        hideSearchSuggestions();
    }
}

function displaySearchSuggestions(suggestions) {
    let suggestionsContainer = document.querySelector('.search-suggestions');
    
    if (!suggestionsContainer) {
        suggestionsContainer = document.createElement('div');
        suggestionsContainer.className = 'search-suggestions';
        document.querySelector('.search-container').appendChild(suggestionsContainer);
    }
    
    suggestionsContainer.innerHTML = suggestions.map(suggestion => 
        `<div class="suggestion-item" onclick="selectSuggestion('${suggestion}')">${suggestion}</div>`
    ).join('');
    
    suggestionsContainer.style.display = 'block';
}

function hideSearchSuggestions() {
    const suggestionsContainer = document.querySelector('.search-suggestions');
    if (suggestionsContainer) {
        suggestionsContainer.style.display = 'none';
    }
}

function selectSuggestion(suggestion) {
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        searchInput.value = suggestion;
        hideSearchSuggestions();
        document.querySelector('.search-form').submit();
    }
}

function addToSearchHistory(query) {
    let history = JSON.parse(localStorage.getItem('searchHistory') || '[]');
    history = history.filter(item => item !== query);
    history.unshift(query);
    history = history.slice(0, 10); // Keep only last 10 searches
    localStorage.setItem('searchHistory', JSON.stringify(history));
}

// Filter and Sort Functions
function applyFilters() {
    const filters = {};
    
    // Category filters
    const selectedCategories = Array.from(document.querySelectorAll('.category-filter:checked'))
        .map(checkbox => checkbox.value);
    if (selectedCategories.length > 0) {
        filters.categories = selectedCategories;
    }
    
    // Price range
    const priceRange = document.querySelector('#priceRange');
    if (priceRange) {
        filters.maxPrice = priceRange.value;
    }
    
    // Rating filter
    const ratingFilter = document.querySelector('#ratingFilter');
    if (ratingFilter && ratingFilter.value) {
        filters.minRating = ratingFilter.value;
    }
    
    // Brand filter
    const brandFilter = document.querySelector('#brandFilter');
    if (brandFilter && brandFilter.value) {
        filters.brand = brandFilter.value;
    }
    
    // Update URL with filters
    const url = new URL(window.location);
    Object.keys(filters).forEach(key => {
        if (Array.isArray(filters[key])) {
            url.searchParams.delete(key);
            filters[key].forEach(value => url.searchParams.append(key, value));
        } else {
            url.searchParams.set(key, filters[key]);
        }
    });
    
    window.location.href = url.toString();
}

function applySorting() {
    const sortSelect = document.querySelector('#sortSelect');
    if (sortSelect) {
        const url = new URL(window.location);
        url.searchParams.set('sort', sortSelect.value);
        window.location.href = url.toString();
    }
}

function updatePriceFilter() {
    const priceRange = document.querySelector('#priceRange');
    const priceDisplay = document.querySelector('#priceDisplay');
    
    if (priceRange && priceDisplay) {
        priceDisplay.textContent = `$0 - $${priceRange.value}`;
    }
}

// Notification System
function showNotification(message, type = 'info', duration = 5000) {
    const notification = document.createElement('div');
    notification.className = `notification alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show`;
    notification.innerHTML = `
        <i class="fas fa-${getNotificationIcon(type)} me-2"></i>
        ${message}
        <button type="button" class="btn-close" onclick="this.parentElement.remove()"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto remove after duration
    setTimeout(() => {
        if (notification.parentElement) {
            notification.remove();
        }
    }, duration);
    
    // Browser notification for important messages
    if (type === 'success' && 'Notification' in window && Notification.permission === 'granted') {
        new Notification('Uzum Market', {
            body: message,
            icon: '/static/images/logo.png'
        });
    }
}

function getNotificationIcon(type) {
    switch (type) {
        case 'success': return 'check-circle';
        case 'error': return 'exclamation-circle';
        case 'warning': return 'exclamation-triangle';
        default: return 'info-circle';
    }
}

// Loading Functions
function showLoading(target = null) {
    if (target) {
        const spinner = document.createElement('div');
        spinner.className = 'loading-spinner';
        spinner.innerHTML = '<div class="spinner-border text-primary" role="status"></div>';
        target.appendChild(spinner);
    } else {
        // Show global loading
        const loader = document.querySelector('.global-loader');
        if (loader) {
            loader.style.display = 'flex';
        }
    }
}

function hideLoading(target = null) {
    if (target) {
        const spinner = target.querySelector('.loading-spinner');
        if (spinner) {
            spinner.remove();
        }
    } else {
        // Hide global loading
        const loader = document.querySelector('.global-loader');
        if (loader) {
            loader.style.display = 'none';
        }
    }
}

// Lazy Loading
function setupLazyLoading() {
    const images = document.querySelectorAll('img[data-src]');
    
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    imageObserver.unobserve(img);
                }
            });
        });
        
        images.forEach(img => imageObserver.observe(img));
    } else {
        // Fallback for older browsers
        images.forEach(img => {
            img.src = img.dataset.src;
            img.classList.remove('lazy');
        });
    }
}

// Infinite Scroll
function setupInfiniteScroll() {
    const productContainer = document.querySelector('.product-container');
    if (!productContainer) return;
    
    let loading = false;
    let page = 2;
    
    window.addEventListener('scroll', () => {
        if (loading) return;
        
        if (window.innerHeight + window.scrollY >= document.body.offsetHeight - 1000) {
            loading = true;
            loadMoreProducts(page++).then(() => {
                loading = false;
            });
        }
    });
}

async function loadMoreProducts(page) {
    try {
        const url = new URL(window.location);
        url.searchParams.set('page', page);
        url.searchParams.set('ajax', '1');
        
        const response = await fetch(url.toString());
        const data = await response.json();
        
        if (data.products && data.products.length > 0) {
            const productContainer = document.querySelector('.product-container');
            productContainer.insertAdjacentHTML('beforeend', data.html);
            
            // Reinitialize lazy loading for new images
            setupLazyLoading();
        }
    } catch (error) {
        console.error('Error loading more products:', error);
    }
}

// Form Handling
async function subscribeNewsletter(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const email = formData.get('email');
    
    try {
        showLoading(e.target);
        
        const response = await fetch('/api/newsletter/subscribe', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: JSON.stringify({email: email})
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Thank you for subscribing!', 'success');
            e.target.reset();
        } else {
            showNotification(data.message || 'Subscription failed', 'error');
        }
    } catch (error) {
        console.error('Error subscribing:', error);
        showNotification('Network error. Please try again.', 'error');
    } finally {
        hideLoading(e.target);
    }
}

async function submitContactForm(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    
    try {
        showLoading(e.target);
        
        const response = await fetch('/api/contact', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Message sent successfully!', 'success');
            e.target.reset();
        } else {
            showNotification(data.message || 'Failed to send message', 'error');
        }
    } catch (error) {
        console.error('Error sending message:', error);
        showNotification('Network error. Please try again.', 'error');
    } finally {
        hideLoading(e.target);
    }
}

async function submitReview(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    
    try {
        showLoading(e.target);
        
        const response = await fetch(e.target.action, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Review submitted successfully!', 'success');
            e.target.reset();
            location.reload(); // Reload to show new review
        } else {
            showNotification(data.message || 'Failed to submit review', 'error');
        }
    } catch (error) {
        console.error('Error submitting review:', error);
        showNotification('Network error. Please try again.', 'error');
    } finally {
        hideLoading(e.target);
    }
}

// Image Upload Preview
function previewImage(e) {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            const preview = document.querySelector('.image-preview');
            if (preview) {
                preview.src = e.target.result;
                preview.style.display = 'block';
            }
        };
        reader.readAsDataURL(file);
    }
}

// Utility Functions
function formatPrice(price) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(price);
}

function formatDate(date) {
    return new Intl.DateTimeFormat('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    }).format(new Date(date));
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Dark Mode Functions
function toggleDarkMode() {
    const body = document.body;
    if (body.classList.contains('dark-mode')) {
        disableDarkMode();
    } else {
        enableDarkMode();
    }
}

function enableDarkMode() {
    document.body.classList.add('dark-mode');
    localStorage.setItem('darkMode', 'enabled');
}

function disableDarkMode() {
    document.body.classList.remove('dark-mode');
    localStorage.setItem('darkMode', 'disabled');
}

// Star Rating
function initializeStarRating() {
    const starContainers = document.querySelectorAll('.star-rating');
    
    starContainers.forEach(container => {
        const stars = container.querySelectorAll('.star');
        const input = container.querySelector('input[type="hidden"]');
        
        stars.forEach((star, index) => {
            star.addEventListener('click', () => {
                const rating = index + 1;
                if (input) input.value = rating;
                
                stars.forEach((s, i) => {
                    if (i < rating) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });
            });
            
            star.addEventListener('mouseover', () => {
                stars.forEach((s, i) => {
                    if (i <= index) {
                        s.classList.add('hover');
                    } else {
                        s.classList.remove('hover');
                    }
                });
            });
        });
        
        container.addEventListener('mouseleave', () => {
            stars.forEach(s => s.classList.remove('hover'));
        });
    });
}

// Initialize star rating on page load
document.addEventListener('DOMContentLoaded', initializeStarRating);

// Export functions for global use
window.addToCart = addToCart;
window.removeFromCart = removeFromCart;
window.updateCartQuantity = updateCartQuantity;
window.toggleWishlist = toggleWishlist;
window.showNotification = showNotification;
window.selectSuggestion = selectSuggestion;
window.toggleDarkMode = toggleDarkMode;