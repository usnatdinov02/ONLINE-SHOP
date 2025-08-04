from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, abort, escape
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect, generate_csrf
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os
import io
import base64
import uuid
import json
import secrets
import re
from functools import wraps

app = Flask(__name__)

# Generate a secure secret key
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecommerce.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Security configurations
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)
app.config['WTF_CSRF_TIME_LIMIT'] = 3600  # CSRF token expires in 1 hour

# Initialize security extensions
csrf = CSRFProtect(app)
limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["1000 per hour", "50 per minute"]
)

# Katalog yaratish
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Security middleware and functions
@app.before_request
def security_headers():
    """Add security headers to all responses"""
    pass

@app.after_request
def add_security_headers(response):
    """Add comprehensive security headers"""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com https://cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com https://cdnjs.cloudflare.com; "
        "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
        "img-src 'self' data: https: blob:; "
        "connect-src 'self'; "
        "frame-ancestors 'none';"
    )
    return response

def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

def sanitize_input(text):
    """Sanitize user input to prevent XSS"""
    if not text:
        return ""
    # Basic HTML entity encoding
    text = escape(text)
    # Remove potentially dangerous patterns
    text = re.sub(r'<script.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
    return text

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password_strength(password):
    """Validate password strength"""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    return True, "Password is strong"

@app.context_processor
def inject_csrf_token():
    """Inject CSRF token into all templates"""
    return dict(csrf_token=generate_csrf)

# Modellar
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    city = db.Column(db.String(50))
    country = db.Column(db.String(50))
    is_seller = db.Column(db.Boolean, default=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    products = db.relationship('Product', backref='seller', lazy=True)
    orders = db.relationship('Order', backref='customer', lazy=True)
    cart_items = db.relationship('CartItem', backref='user', lazy=True)
    reviews = db.relationship('Review', backref='reviewer', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    products = db.relationship('Product', backref='category', lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    original_price = db.Column(db.Float)
    stock = db.Column(db.Integer, default=0)
    sold_count = db.Column(db.Integer, default=0)
    views = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=0.0)
    review_count = db.Column(db.Integer, default=0)
    image_url = db.Column(db.String(300))
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'))
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='product', lazy=True)
    cart_items = db.relationship('CartItem', backref='product', lazy=True)
    reviews = db.relationship('Review', backref='product', lazy=True)

class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='pending')  # pending, confirmed, shipped, delivered, cancelled
    payment_method = db.Column(db.String(50))
    shipping_address = db.Column(db.Text)
    city = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5
    comment = db.Column(db.Text)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Wishlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Helper functions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}

def get_cart_count():
    if current_user.is_authenticated:
        return CartItem.query.filter_by(user_id=current_user.id).count()
    return 0

def calculate_cart_total():
    if current_user.is_authenticated:
        cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
        total = sum(item.product.price * item.quantity for item in cart_items)
        return total
    return 0

# Routes
@app.route('/')
def index():
    # Popular products
    popular_products = Product.query.filter_by(is_active=True).order_by(Product.sold_count.desc()).limit(8).all()
    # New products
    new_products = Product.query.filter_by(is_active=True).order_by(Product.created_at.desc()).limit(8).all()
    # Categories
    categories = Category.query.all()
    return render_template('index.html', 
                         popular_products=popular_products, 
                         new_products=new_products,
                         categories=categories,
                         cart_count=get_cart_count())

@app.route('/register', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def register():
    if request.method == 'POST':
        # Sanitize inputs
        username = sanitize_input(request.form.get('username', '').strip())
        email = sanitize_input(request.form.get('email', '').strip().lower())
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        first_name = sanitize_input(request.form.get('first_name', '').strip())
        last_name = sanitize_input(request.form.get('last_name', '').strip())
        
        # Comprehensive validation
        errors = []
        
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters long')
        elif not re.match(r'^[a-zA-Z0-9_]+$', username):
            errors.append('Username can only contain letters, numbers, and underscores')
        
        if not email:
            errors.append('Email is required')
        elif not validate_email(email):
            errors.append('Please provide a valid email address')
        
        if not password:
            errors.append('Password is required')
        else:
            is_strong, message = validate_password_strength(password)
            if not is_strong:
                errors.append(message)
        
        if password != confirm_password:
            errors.append('Passwords do not match')
        
        if not first_name:
            errors.append('First name is required')
        if not last_name:
            errors.append('Last name is required')
        
        # Check if user exists
        if User.query.filter_by(username=username).first():
            errors.append('Username is already taken')
        if User.query.filter_by(email=email).first():
            errors.append('Email is already registered')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register.html', cart_count=get_cart_count())
        
        try:
            # Create new user
            user = User(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            db.session.rollback()
            flash('Registration failed. Please try again.', 'error')
            return render_template('register.html', cart_count=get_cart_count())
    
    return render_template('register.html', cart_count=get_cart_count())

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        # Sanitize inputs
        username_or_email = sanitize_input(request.form.get('username', '').strip().lower())
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))
        
        if not username_or_email or not password:
            flash('Please enter both username/email and password.', 'error')
            return render_template('login.html', cart_count=get_cart_count())
        
        # Try to find user by email or username
        user = User.query.filter(
            (User.email == username_or_email) | 
            (User.username == username_or_email)
        ).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            
            # Update last login time (if you have this field)
            # user.last_login = datetime.utcnow()
            # db.session.commit()
            
            flash('Welcome back!', 'success')
            next_page = request.args.get('next')
            
            # Validate next page to prevent open redirect
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            return redirect(url_for('index'))
        else:
            flash('Invalid username/email or password.', 'error')
            
    return render_template('login.html', cart_count=get_cart_count())

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Muvaffaqiyatli chiqildi!', 'info')
    return redirect(url_for('index'))

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', cart_count=get_cart_count())

@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.first_name = request.form.get('first_name')
        current_user.last_name = request.form.get('last_name')
        current_user.phone = request.form.get('phone')
        current_user.address = request.form.get('address')
        current_user.city = request.form.get('city')
        current_user.country = request.form.get('country')
        db.session.commit()
        flash('Profil yangilandi!', 'success')
        return redirect(url_for('profile'))
    return render_template('edit_profile.html', cart_count=get_cart_count())

@app.route('/products')
def products():
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category', type=int)
    search = request.args.get('search', '')
    query = Product.query.filter_by(is_active=True)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if search:
        query = query.filter(Product.name.contains(search))
    products = query.paginate(page=page, per_page=12)
    categories = Category.query.all()
    return render_template('products.html', 
                         products=products,
                         categories=categories,
                         current_category=category_id,
                         search=search,
                         cart_count=get_cart_count())

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    if not product.is_active:
        flash('Mahsulot topilmadi!', 'error')
        return redirect(url_for('products'))
    # Increment views
    product.views += 1
    db.session.commit()
    # Get reviews
    reviews = Review.query.filter_by(product_id=product_id).order_by(Review.created_at.desc()).all()
    # Check if in wishlist
    in_wishlist = False
    if current_user.is_authenticated:
        wishlist_item = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first()
        in_wishlist = wishlist_item is not None
    return render_template('product_detail.html', 
                         product=product,
                         reviews=reviews,
                         in_wishlist=in_wishlist,
                         cart_count=get_cart_count())

@app.route('/seller/dashboard')
@login_required
def seller_dashboard():
    if not current_user.is_seller:
        flash('Siz sotuvchi emassiz!', 'error')
        return redirect(url_for('index'))
    # Get seller stats
    total_products = Product.query.filter_by(seller_id=current_user.id).count()
    total_orders = Order.query.join(OrderItem).filter(OrderItem.product.has(seller_id=current_user.id)).count()
    total_sales = db.session.query(db.func.sum(Order.total_amount)).join(OrderItem).filter(
        OrderItem.product.has(seller_id=current_user.id)
    ).scalar() or 0
    recent_orders = Order.query.join(OrderItem).filter(
        OrderItem.product.has(seller_id=current_user.id)
    ).order_by(Order.created_at.desc()).limit(5).all()
    return render_template('seller_dashboard.html',
                         total_products=total_products,
                         total_orders=total_orders,
                         total_sales=total_sales,
                         recent_orders=recent_orders,
                         cart_count=get_cart_count())

@app.route('/seller/products')
@login_required
def seller_products():
    if not current_user.is_seller:
        flash('Siz sotuvchi emassiz!', 'error')
        return redirect(url_for('index'))
    page = request.args.get('page', 1, type=int)
    products = Product.query.filter_by(seller_id=current_user.id).paginate(page=page, per_page=10)
    return render_template('seller_products.html', products=products, cart_count=get_cart_count())

@app.route('/seller/add_product', methods=['GET', 'POST'])
@login_required
def add_product():
    if not current_user.is_seller:
        flash('Siz sotuvchi emassiz!', 'error')
        return redirect(url_for('index'))
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        original_price = float(request.form.get('original_price', price))
        stock = int(request.form.get('stock', 0))
        category_id = int(request.form.get('category_id'))
        # Create product
        product = Product(
            name=name,
            description=description,
            price=price,
            original_price=original_price,
            stock=stock,
            category_id=category_id,
            seller_id=current_user.id
        )
        db.session.add(product)
        db.session.commit()
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = f"product_{product.id}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                product.image_url = f"/static/uploads/{filename}"
                db.session.commit()
        flash('Mahsulot qo\'shildi!', 'success')
        return redirect(url_for('seller_products'))
    categories = Category.query.all()
    return render_template('add_product.html', categories=categories, cart_count=get_cart_count())

@app.route('/seller/edit_product/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    if product.seller_id != current_user.id and not current_user.is_admin:
        flash('Bu mahsulotni tahrirlash huquqingiz yo\'q!', 'error')
        return redirect(url_for('index'))
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.price = float(request.form.get('price'))
        product.original_price = float(request.form.get('original_price', product.price))
        product.stock = int(request.form.get('stock', product.stock))
        product.category_id = int(request.form.get('category_id'))
        product.is_active = bool(request.form.get('is_active'))
        db.session.commit()
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = f"product_{product.id}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                product.image_url = f"/static/uploads/{filename}"
                db.session.commit()
        flash('Mahsulot yangilandi!', 'success')
        return redirect(url_for('seller_products'))
    categories = Category.query.all()
    return render_template('edit_product.html', product=product, categories=categories, cart_count=get_cart_count())

@app.route('/cart')
@login_required
def cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total, cart_count=get_cart_count())

@app.route('/cart/add/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    if product.stock <= 0:
        flash('Mahsulot sotuvda yo\'q!', 'error')
        return redirect(url_for('product_detail', product_id=product_id))
    quantity = int(request.form.get('quantity', 1))
    # Check if already in cart
    cart_item = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if cart_item:
        if cart_item.quantity + quantity > product.stock:
            flash('Yetarli miqdorda mahsulot yo\'q!', 'error')
            return redirect(url_for('cart'))
        cart_item.quantity += quantity
    else:
        if quantity > product.stock:
            flash('Yetarli miqdorda mahsulot yo\'q!', 'error')
            return redirect(url_for('cart'))
        cart_item = CartItem(
            user_id=current_user.id,
            product_id=product_id,
            quantity=quantity
        )
        db.session.add(cart_item)
    db.session.commit()
    flash('Mahsulot savatchaga qo\'shildi!', 'success')
    return redirect(url_for('cart'))

@app.route('/cart/remove/<int:cart_item_id>')
@login_required
def remove_from_cart(cart_item_id):
    cart_item = CartItem.query.get_or_404(cart_item_id)
    if cart_item.user_id != current_user.id:
        flash('Bu mahsulot sizniki emas!', 'error')
        return redirect(url_for('cart'))
    db.session.delete(cart_item)
    db.session.commit()
    flash('Mahsulot savatchadan o\'chirildi!', 'success')
    return redirect(url_for('cart'))

@app.route('/cart/update/<int:cart_item_id>', methods=['POST'])
@login_required
def update_cart_item(cart_item_id):
    cart_item = CartItem.query.get_or_404(cart_item_id)
    if cart_item.user_id != current_user.id:
        flash('Bu mahsulot sizniki emas!', 'error')
        return redirect(url_for('cart'))
    quantity = int(request.form.get('quantity', 1))
    if quantity > cart_item.product.stock:
        flash('Yetarli miqdorda mahsulot yo\'q!', 'error')
        return redirect(url_for('cart'))
    if quantity <= 0:
        db.session.delete(cart_item)
    else:
        cart_item.quantity = quantity
    db.session.commit()
    flash('Savatcha yangilandi!', 'success')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not cart_items:
        flash('Savatchangiz bo\'sh!', 'error')
        return redirect(url_for('cart'))
    total = sum(item.product.price * item.quantity for item in cart_items)
    if request.method == 'POST':
        # Create order
        order = Order(
            user_id=current_user.id,
            total_amount=total,
            payment_method=request.form.get('payment_method'),
            shipping_address=request.form.get('shipping_address', current_user.address),
            city=request.form.get('city', current_user.city),
            phone=request.form.get('phone', current_user.phone),
            notes=request.form.get('notes', '')
        )
        db.session.add(order)
        db.session.flush()
        # Create order items
        for cart_item in cart_items:
            order_item = OrderItem(
                order_id=order.id,
                product_id=cart_item.product_id,
                quantity=cart_item.quantity,
                price=cart_item.product.price,
                total_price=cart_item.product.price * cart_item.quantity
            )
            db.session.add(order_item)
            # Update product stock and sold count
            product = cart_item.product
            product.stock -= cart_item.quantity
            product.sold_count += cart_item.quantity
        # Clear cart
        for cart_item in cart_items:
            db.session.delete(cart_item)
        db.session.commit()
        flash('Buyurtma qabul qilindi!', 'success')
        return redirect(url_for('order_detail', order_id=order.id))
    return render_template('checkout.html', 
                         cart_items=cart_items, 
                         total=total,
                         cart_count=get_cart_count())

@app.route('/orders')
@login_required
def orders():
    page = request.args.get('page', 1, type=int)
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('orders.html', orders=orders, cart_count=get_cart_count())

@app.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash('Bu buyurtma sizniki emas!', 'error')
        return redirect(url_for('orders'))
    return render_template('order_detail.html', order=order, cart_count=get_cart_count())

@app.route('/wishlist')
@login_required
def wishlist():
    wishlist_items = Wishlist.query.filter_by(user_id=current_user.id).all()
    return render_template('wishlist.html', wishlist_items=wishlist_items, cart_count=get_cart_count())

@app.route('/wishlist/add/<int:product_id>')
@login_required
def add_to_wishlist(product_id):
    product = Product.query.get_or_404(product_id)
    # Check if already in wishlist
    wishlist_item = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if not wishlist_item:
        wishlist_item = Wishlist(
            user_id=current_user.id,
            product_id=product_id
        )
        db.session.add(wishlist_item)
        db.session.commit()
        flash('Istaklar ro\'yxatiga qo\'shildi!', 'success')
    else:
        flash('Mahsulot allaqachon istaklar ro\'yxatida!', 'info')
    return redirect(url_for('product_detail', product_id=product_id))

@app.route('/wishlist/remove/<int:wishlist_id>')
@login_required
def remove_from_wishlist(wishlist_id):
    wishlist_item = Wishlist.query.get_or_404(wishlist_id)
    if wishlist_item.user_id != current_user.id:
        flash('Bu mahsulot sizniki emas!', 'error')
        return redirect(url_for('wishlist'))
    db.session.delete(wishlist_item)
    db.session.commit()
    flash('Mahsulot istaklar ro\'yxatidan o\'chirildi!', 'success')
    return redirect(url_for('wishlist'))

@app.route('/review/add/<int:product_id>', methods=['POST'])
@login_required
def add_review(product_id):
    product = Product.query.get_or_404(product_id)
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment', '')
    # Check if user already reviewed this product
    existing_review = Review.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing_review:
        existing_review.rating = rating
        existing_review.comment = comment
        existing_review.updated_at = datetime.utcnow()
    else:
        review = Review(
            user_id=current_user.id,
            product_id=product_id,
            rating=rating,
            comment=comment
        )
        db.session.add(review)
    # Update product rating
    reviews = Review.query.filter_by(product_id=product_id).all()
    if reviews:
        avg_rating = sum(r.rating for r in reviews) / len(reviews)
        product.rating = round(avg_rating, 1)
        product.review_count = len(reviews)
    db.session.commit()
    flash('Sharh qo\'shildi!', 'success')
    return redirect(url_for('product_detail', product_id=product_id))

# ADMIN PANEL ROUTES
@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    # Stats
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_revenue = db.session.query(db.func.sum(Order.total_amount)).scalar() or 0
    # Recent orders
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    return render_template('admin_dashboard.html',
                         total_users=total_users,
                         total_products=total_products,
                         total_orders=total_orders,
                         total_revenue=total_revenue,
                         recent_orders=recent_orders,
                         cart_count=get_cart_count())

@app.route('/admin/users')
@login_required
def admin_users():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    page = request.args.get('page', 1, type=int)
    users = User.query.paginate(page=page, per_page=20)
    return render_template('admin_users.html', users=users, cart_count=get_cart_count())

@app.route('/admin/products')
@login_required
def admin_products():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    page = request.args.get('page', 1, type=int)
    products = Product.query.paginate(page=page, per_page=20)
    return render_template('admin_products.html', products=products, cart_count=get_cart_count())

@app.route('/admin/orders')
@login_required
def admin_orders():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    page = request.args.get('page', 1, type=int)
    orders = Order.query.order_by(Order.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin_orders.html', orders=orders, cart_count=get_cart_count())

@app.route('/admin/categories')
@login_required
def admin_categories():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    categories = Category.query.all()
    return render_template('admin_categories.html', categories=categories, cart_count=get_cart_count())

@app.route('/admin/add_category', methods=['POST'])
@login_required
def admin_add_category():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    name = request.form.get('name')
    description = request.form.get('description')
    category = Category(name=name, description=description)
    db.session.add(category)
    db.session.commit()
    flash('Kategoriya qo\'shildi!', 'success')
    return redirect(url_for('admin_categories'))

# Admin product management routes
@app.route('/admin/add_product', methods=['GET', 'POST'])
@login_required
def admin_add_product():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        original_price = float(request.form.get('original_price', price))
        stock = int(request.form.get('stock', 0))
        category_id = int(request.form.get('category_id'))
        seller_id = int(request.form.get('seller_id'))
        # Create product
        product = Product(
            name=name,
            description=description,
            price=price,
            original_price=original_price,
            stock=stock,
            category_id=category_id,
            seller_id=seller_id
        )
        db.session.add(product)
        db.session.commit()
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = f"product_{product.id}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                product.image_url = f"/static/uploads/{filename}"
                db.session.commit()
        flash('Mahsulot qo\'shildi!', 'success')
        return redirect(url_for('admin_products'))
    categories = Category.query.all()
    sellers = User.query.filter_by(is_seller=True).all()
    return render_template('admin_add_product.html', categories=categories, sellers=sellers, cart_count=get_cart_count())

@app.route('/admin/edit_product/<int:product_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_product(product_id):
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.price = float(request.form.get('price'))
        product.original_price = float(request.form.get('original_price', product.price))
        product.stock = int(request.form.get('stock', product.stock))
        product.category_id = int(request.form.get('category_id'))
        product.seller_id = int(request.form.get('seller_id'))
        product.is_active = bool(request.form.get('is_active'))
        db.session.commit()
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = f"product_{product.id}_{secure_filename(file.filename)}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                product.image_url = f"/static/uploads/{filename}"
                db.session.commit()
        flash('Mahsulot yangilandi!', 'success')
        return redirect(url_for('admin_products'))
    categories = Category.query.all()
    sellers = User.query.filter_by(is_seller=True).all()
    return render_template('admin_edit_product.html', product=product, categories=categories, sellers=sellers, cart_count=get_cart_count())

@app.route('/admin/delete_product/<int:product_id>', methods=['POST'])
@login_required
def admin_delete_product(product_id):
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash('Mahsulot o\'chirildi!', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('O\'zingizni o\'chira olmaysiz!', 'error')
        return redirect(url_for('admin_users'))
    db.session.delete(user)
    db.session.commit()
    flash('Foydalanuvchi o\'chirildi!', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/change_order_status/<int:order_id>', methods=['POST'])
@login_required
def admin_change_order_status(order_id):
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    order = Order.query.get_or_404(order_id)
    status = request.form.get('status')
    if status in ['pending', 'confirmed', 'shipped', 'delivered', 'cancelled']:
        order.status = status
        db.session.commit()
        flash('Buyurtma holati yangilandi!', 'success')
    return redirect(url_for('admin_orders'))

@app.route('/admin/settings', methods=['GET', 'POST'])
@login_required
def admin_settings():
    if not current_user.is_admin:
        flash('Ruxsat yo\'q!', 'error')
        return redirect(url_for('index'))
    
    # Get all settings from database
    settings = {}
    setting_keys = ['site_name', 'site_description', 'currency', 'tax_rate', 'shipping_cost', 'default_language']
    
    for key in setting_keys:
        setting = Setting.query.filter_by(key=key).first()
        if setting:
            settings[key] = setting.value
        else:
            # Default values
            if key == 'site_name':
                settings[key] = 'Uzum Market'
            elif key == 'site_description':
                settings[key] = 'O\'zbekistonning eng keng tarqalgan onlayn do\'kon'
            elif key == 'currency':
                settings[key] = 'so\'m'
            elif key == 'tax_rate':
                settings[key] = '0.1'
            elif key == 'shipping_cost':
                settings[key] = '5000'
            elif key == 'default_language':
                settings[key] = 'uz'
    
    if request.method == 'POST':
        # Update settings
        for key in setting_keys:
            value = request.form.get(key)
            if value is not None:
                setting = Setting.query.filter_by(key=key).first()
                if setting:
                    setting.value = value
                else:
                    new_setting = Setting(key=key, value=value)
                    db.session.add(new_setting)
        db.session.commit()
        flash('Sozlamalar saqlandi!', 'success')
        return redirect(url_for('admin_settings'))
    
    return render_template('admin_settings.html', settings=settings, cart_count=get_cart_count())

class Setting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)

@app.route('/search')
def search():
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('index'))
    products = Product.query.filter(
        Product.name.contains(query) | Product.description.contains(query)
    ).filter_by(is_active=True).all()
    return render_template('search_results.html', 
                         products=products, 
                         query=query,
                         cart_count=get_cart_count())

@app.route('/contact')
def contact():
    return render_template('contact.html', cart_count=get_cart_count())

@app.route('/api/cart/count')
@login_required
def api_cart_count():
    count = CartItem.query.filter_by(user_id=current_user.id).count()
    return jsonify({'count': count})

@app.route('/api/product/<int:product_id>/stock')
def api_product_stock(product_id):
    product = Product.query.get_or_404(product_id)
    return jsonify({'stock': product.stock, 'available': product.stock > 0})

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html', cart_count=get_cart_count()), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html', cart_count=get_cart_count()), 500

# Templates
def create_templates():
    templates_dir = 'templates'
    static_dir = 'static'
    os.makedirs(templates_dir, exist_ok=True)
    os.makedirs(static_dir, exist_ok=True)
    os.makedirs(os.path.join(static_dir, 'css'), exist_ok=True)
    os.makedirs(os.path.join(static_dir, 'js'), exist_ok=True)
    
    # Base template
    base_html = '''<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Online Dokon{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .product-card { transition: transform 0.3s; }
        .product-card:hover { transform: translateY(-5px); }
        .navbar-brand { font-weight: bold; }
        .footer { background-color: #f8f9fa; margin-top: 50px; }
        .rating-stars { color: #ffc107; }
    </style>
</head>
<body>
    <!-- Navbar -->
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container">
            <a class="navbar-brand" href="{{ url_for('index') }}">
                <i class="fas fa-shopping-cart"></i> Dokon
            </a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse" id="navbarNav">
                <ul class="navbar-nav me-auto">
                    <li class="nav-item">
                        <a class="nav-link" href="{{ url_for('index') }}">Bosh sahifa</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{{ url_for('products') }}">Mahsulotlar</a>
                    </li>
                </ul>
                <ul class="navbar-nav">
                    {% if current_user.is_authenticated %}
                        <li class="nav-item">
                            <a class="nav-link" href="{{ url_for('cart') }}">
                                <i class="fas fa-shopping-cart"></i>
                                Savatcha 
                                {% if cart_count > 0 %}
                                    <span class="badge bg-danger">{{ cart_count }}</span>
                                {% endif %}
                            </a>
                        </li>
                        <li class="nav-item dropdown">
                            <a class="nav-link dropdown-toggle" href="#" id="navbarDropdown" role="button" data-bs-toggle="dropdown">
                                <i class="fas fa-user"></i> {{ current_user.username }}
                            </a>
                            <ul class="dropdown-menu">
                                <li><a class="dropdown-item" href="{{ url_for('profile') }}">Profil</a></li>
                                <li><a class="dropdown-item" href="{{ url_for('orders') }}">Buyurtmalar</a></li>
                                <li><a class="dropdown-item" href="{{ url_for('wishlist') }}">Istaklar</a></li>
                                {% if current_user.is_seller %}
                                    <li><hr class="dropdown-divider"></li>
                                    <li><a class="dropdown-item" href="{{ url_for('seller_dashboard') }}">Sotuvchi paneli</a></li>
                                {% endif %}
                                {% if current_user.is_admin %}
                                    <li><hr class="dropdown-divider"></li>
                                    <li><a class="dropdown-item" href="{{ url_for('admin_dashboard') }}">Admin panel</a></li>
                                {% endif %}
                                <li><hr class="dropdown-divider"></li>
                                <li><a class="dropdown-item" href="{{ url_for('logout') }}">Chiqish</a></li>
                            </ul>
                        </li>
                    {% else %}
                        <li class="nav-item">
                            <a class="nav-link" href="{{ url_for('login') }}">Kirish</a>
                        </li>
                        <li class="nav-item">
                            <a class="nav-link" href="{{ url_for('register') }}">Ro'yxatdan o'tish</a>
                        </li>
                    {% endif %}
                </ul>
            </div>
        </div>
    </nav>
    <!-- Flash messages -->
    <div class="container mt-3">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category == 'error' else category }} alert-dismissible fade show">
                        {{ message }}
                        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                    </div>
                {% endfor %}
            {% endif %}
        {% endwith %}
    </div>
    <!-- Main content -->
    <main>
        {% block content %}{% endblock %}
    </main>
    <!-- Footer -->
    <footer class="footer mt-auto py-4">
        <div class="container">
            <div class="row">
                <div class="col-md-4">
                    <h5>Dokon</h5>
                    <p>Eng yaxshi onlayn do'kon tajribasi</p>
                </div>
                <div class="col-md-4">
                    <h5>Havolalar</h5>
                    <ul class="list-unstyled">
                        <li><a href="{{ url_for('index') }}">Bosh sahifa</a></li>
                        <li><a href="{{ url_for('products') }}">Mahsulotlar</a></li>
                        <li><a href="{{ url_for('contact') }}">Aloqa</a></li>
                    </ul>
                </div>
                <div class="col-md-4">
                    <h5>Aloqa</h5>
                    <p><i class="fas fa-phone"></i> +998 90 123 45 67</p>
                    <p><i class="fas fa-envelope"></i> info@dokon.uz</p>
                </div>
            </div>
            <hr>
            <div class="text-center">
                <p>&copy; 2024 Online Dokon. Barcha huquqlar himoyalangan.</p>
            </div>
        </div>
    </footer>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // Auto-hide alerts
        setTimeout(function() {
            var alerts = document.querySelectorAll('.alert');
            alerts.forEach(function(alert) {
                var bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            });
        }, 5000);
    </script>
    {% block scripts %}{% endblock %}
</body>
</html>
    '''
    with open(os.path.join(templates_dir, 'base.html'), 'w', encoding='utf-8') as f:
        f.write(base_html)
    
    # Admin Dashboard template
    admin_dashboard_html = '''{% extends "base.html" %}
{% block title %}Admin Panel - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <h2>Admin Panel</h2>
    
    <div class="row">
        <div class="col-md-3">
            <div class="card text-white bg-primary">
                <div class="card-body">
                    <h5 class="card-title">Foydalanuvchilar</h5>
                    <p class="card-text display-4">{{ total_users }}</p>
                    <a href="{{ url_for('admin_users') }}" class="btn btn-light">Batafsil</a>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-white bg-success">
                <div class="card-body">
                    <h5 class="card-title">Mahsulotlar</h5>
                    <p class="card-text display-4">{{ total_products }}</p>
                    <a href="{{ url_for('admin_products') }}" class="btn btn-light">Batafsil</a>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-white bg-info">
                <div class="card-body">
                    <h5 class="card-title">Buyurtmalar</h5>
                    <p class="card-text display-4">{{ total_orders }}</p>
                    <a href="{{ url_for('admin_orders') }}" class="btn btn-light">Batafsil</a>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-white bg-warning">
                <div class="card-body">
                    <h5 class="card-title">Sotilgan pul</h5>
                    <p class="card-text display-4">{{ "{:,.0f}".format(total_revenue) }} so'm</p>
                    <a href="{{ url_for('admin_orders') }}" class="btn btn-light">Batafsil</a>
                </div>
            </div>
        </div>
    </div>
    
    <div class="row mt-4">
        <div class="col-md-12">
            <div class="card">
                <div class="card-header">
                    <h5>So'nggi buyurtmalar</h5>
                </div>
                <div class="card-body">
                    {% if recent_orders %}
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>Foydalanuvchi</th>
                                    <th>Jami</th>
                                    <th>Status</th>
                                    <th>Sana</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for order in recent_orders %}
                                <tr>
                                    <td>#{{ order.id }}</td>
                                    <td>{{ order.customer.username }}</td>
                                    <td>{{ "{:,.0f}".format(order.total_amount) }} so'm</td>
                                    <td>
                                        {% if order.status == 'pending' %}
                                            <span class="badge bg-warning">Kutilmoqda</span>
                                        {% elif order.status == 'confirmed' %}
                                            <span class="badge bg-info">Tasdiqlangan</span>
                                        {% elif order.status == 'shipped' %}
                                            <span class="badge bg-primary">Jo'natilgan</span>
                                        {% elif order.status == 'delivered' %}
                                            <span class="badge bg-success">Yetkazib berilgan</span>
                                        {% elif order.status == 'cancelled' %}
                                            <span class="badge bg-danger">Bekor qilingan</span>
                                        {% endif %}
                                    </td>
                                    <td>{{ order.created_at.strftime('%Y-%m-%d') }}</td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    {% else %}
                        <p>Hech qanday buyurtma yo'q</p>
                    {% endif %}
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'admin_dashboard.html'), 'w', encoding='utf-8') as f:
        f.write(admin_dashboard_html)
    
    # Admin Users template
    admin_users_html = '''{% extends "base.html" %}
{% block title %}Foydalanuvchilar - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Foydalanuvchilar</h2>
    </div>
    
    {% if users.items %}
        <div class="table-responsive">
            <table class="table table-striped">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Foydalanuvchi nomi</th>
                        <th>Email</th>
                        <th>Ism</th>
                        <th>Familiya</th>
                        <th>Rol</th>
                        <th>Ish vaqti</th>
                        <th>Amallar</th>
                    </tr>
                </thead>
                <tbody>
                    {% for user in users.items %}
                    <tr>
                        <td>{{ user.id }}</td>
                        <td>{{ user.username }}</td>
                        <td>{{ user.email }}</td>
                        <td>{{ user.first_name or '-' }}</td>
                        <td>{{ user.last_name or '-' }}</td>
                        <td>
                            {% if user.is_admin %}
                                <span class="badge bg-danger">Admin</span>
                            {% elif user.is_seller %}
                                <span class="badge bg-success">Sotuvchi</span>
                            {% else %}
                                <span class="badge bg-secondary">Foydalanuvchi</span>
                            {% endif %}
                        </td>
                        <td>{{ user.created_at.strftime('%Y-%m-%d') }}</td>
                        <td>
                            {% if user.id != current_user.id %}
                                <form method="POST" action="{{ url_for('admin_delete_user', user_id=user.id) }}" class="d-inline" onsubmit="return confirm('Haqiqatan o\'chirmoqchimisiz?')">
                                    <button type="submit" class="btn btn-sm btn-danger">
                                        <i class="fas fa-trash"></i>
                                    </button>
                                </form>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <!-- Pagination -->
        {% if users.pages > 1 %}
        <nav aria-label="Page navigation">
            <ul class="pagination justify-content-center">
                {% if users.has_prev %}
                    <li class="page-item">
                        <a class="page-link" href="{{ url_for('admin_users', page=users.prev_num) }}">Oldingi</a>
                    </li>
                {% endif %}
                {% for page_num in users.iter_pages() %}
                    {% if page_num %}
                        {% if page_num != users.page %}
                            <li class="page-item">
                                <a class="page-link" href="{{ url_for('admin_users', page=page_num) }}">{{ page_num }}</a>
                            </li>
                        {% else %}
                            <li class="page-item active">
                                <span class="page-link">{{ page_num }}</span>
                            </li>
                        {% endif %}
                    {% else %}
                        <li class="page-item disabled">
                            <span class="page-link">...</span>
                        </li>
                    {% endif %}
                {% endfor %}
                {% if users.has_next %}
                    <li class="page-item">
                        <a class="page-link" href="{{ url_for('admin_users', page=users.next_num) }}">Keyingi</a>
                    </li>
                {% endif %}
            </ul>
        </nav>
        {% endif %}
    {% else %}
        <p>Hech qanday foydalanuvchi yo'q</p>
    {% endif %}
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'admin_users.html'), 'w', encoding='utf-8') as f:
        f.write(admin_users_html)
    
    # Admin Products template
    admin_products_html = '''{% extends "base.html" %}
{% block title %}Mahsulotlar - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Mahsulotlar</h2>
        <a href="{{ url_for('admin_add_product') }}" class="btn btn-success">
            <i class="fas fa-plus"></i> Yangi mahsulot qo'shish
        </a>
    </div>
    
    {% if products.items %}
        <div class="table-responsive">
            <table class="table table-striped">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Nomi</th>
                        <th>Kategoriya</th>
                        <th>Sotuvchi</th>
                        <th>Narx</th>
                        <th>Ostida</th>
                        <th>Sotilgan</th>
                        <th>Status</th>
                        <th>Amallar</th>
                    </tr>
                </thead>
                <tbody>
                    {% for product in products.items %}
                    <tr>
                        <td>{{ product.id }}</td>
                        <td>{{ product.name[:50] }}{% if product.name|length > 50 %}...{% endif %}</td>
                        <td>{{ product.category.name }}</td>
                        <td>{{ product.seller.username }}</td>
                        <td>{{ "{:,.0f}".format(product.price) }} so'm</td>
                        <td>{{ product.stock }}</td>
                        <td>{{ product.sold_count }}</td>
                        <td>
                            {% if product.is_active %}
                                <span class="badge bg-success">Faol</span>
                            {% else %}
                                <span class="badge bg-danger">Faol emas</span>
                            {% endif %}
                        </td>
                        <td>
                            <a href="{{ url_for('admin_edit_product', product_id=product.id) }}" class="btn btn-sm btn-primary">
                                <i class="fas fa-edit"></i>
                            </a>
                            <form method="POST" action="{{ url_for('admin_delete_product', product_id=product.id) }}" class="d-inline" onsubmit="return confirm('Haqiqatan o\'chirmoqchimisiz?')">
                                <button type="submit" class="btn btn-sm btn-danger">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </form>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <!-- Pagination -->
        {% if products.pages > 1 %}
        <nav aria-label="Page navigation">
            <ul class="pagination justify-content-center">
                {% if products.has_prev %}
                    <li class="page-item">
                        <a class="page-link" href="{{ url_for('admin_products', page=products.prev_num) }}">Oldingi</a>
                    </li>
                {% endif %}
                {% for page_num in products.iter_pages() %}
                    {% if page_num %}
                        {% if page_num != products.page %}
                            <li class="page-item">
                                <a class="page-link" href="{{ url_for('admin_products', page=page_num) }}">{{ page_num }}</a>
                            </li>
                        {% else %}
                            <li class="page-item active">
                                <span class="page-link">{{ page_num }}</span>
                            </li>
                        {% endif %}
                    {% else %}
                        <li class="page-item disabled">
                            <span class="page-link">...</span>
                        </li>
                    {% endif %}
                {% endfor %}
                {% if products.has_next %}
                    <li class="page-item">
                        <a class="page-link" href="{{ url_for('admin_products', page=products.next_num) }}">Keyingi</a>
                    </li>
                {% endif %}
            </ul>
        </nav>
        {% endif %}
    {% else %}
        <p>Hech qanday mahsulot yo'q</p>
    {% endif %}
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'admin_products.html'), 'w', encoding='utf-8') as f:
        f.write(admin_products_html)
    
    # Admin Orders template
    admin_orders_html = '''{% extends "base.html" %}
{% block title %}Buyurtmalar - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h2>Buyurtmalar</h2>
    </div>
    
    {% if orders.items %}
        <div class="table-responsive">
            <table class="table table-striped">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Foydalanuvchi</th>
                        <th>Jami</th>
                        <th>Status</th>
                        <th>Sana</th>
                        <th>Amallar</th>
                    </tr>
                </thead>
                <tbody>
                    {% for order in orders.items %}
                    <tr>
                        <td>#{{ order.id }}</td>
                        <td>{{ order.customer.username }}</td>
                        <td>{{ "{:,.0f}".format(order.total_amount) }} so'm</td>
                        <td>
                            <form method="POST" action="{{ url_for('admin_change_order_status', order_id=order.id) }}" class="d-inline">
                                <select name="status" class="form-select form-select-sm" onchange="this.form.submit()">
                                    <option value="pending" {% if order.status == 'pending' %}selected{% endif %}>Kutilmoqda</option>
                                    <option value="confirmed" {% if order.status == 'confirmed' %}selected{% endif %}>Tasdiqlangan</option>
                                    <option value="shipped" {% if order.status == 'shipped' %}selected{% endif %}>Jo'natilgan</option>
                                    <option value="delivered" {% if order.status == 'delivered' %}selected{% endif %}>Yetkazib berilgan</option>
                                    <option value="cancelled" {% if order.status == 'cancelled' %}selected{% endif %}>Bekor qilingan</option>
                                </select>
                            </form>
                        </td>
                        <td>{{ order.created_at.strftime('%Y-%m-%d') }}</td>
                        <td>
                            <a href="{{ url_for('order_detail', order_id=order.id) }}" class="btn btn-sm btn-primary">
                                <i class="fas fa-eye"></i>
                            </a>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <!-- Pagination -->
        {% if orders.pages > 1 %}
        <nav aria-label="Page navigation">
            <ul class="pagination justify-content-center">
                {% if orders.has_prev %}
                    <li class="page-item">
                        <a class="page-link" href="{{ url_for('admin_orders', page=orders.prev_num) }}">Oldingi</a>
                    </li>
                {% endif %}
                {% for page_num in orders.iter_pages() %}
                    {% if page_num %}
                        {% if page_num != orders.page %}
                            <li class="page-item">
                                <a class="page-link" href="{{ url_for('admin_orders', page=page_num) }}">{{ page_num }}</a>
                            </li>
                        {% else %}
                            <li class="page-item active">
                                <span class="page-link">{{ page_num }}</span>
                            </li>
                        {% endif %}
                    {% else %}
                        <li class="page-item disabled">
                            <span class="page-link">...</span>
                        </li>
                    {% endif %}
                {% endfor %}
                {% if orders.has_next %}
                    <li class="page-item">
                        <a class="page-link" href="{{ url_for('admin_orders', page=orders.next_num) }}">Keyingi</a>
                    </li>
                {% endif %}
            </ul>
        </nav>
        {% endif %}
    {% else %}
        <p>Hech qanday buyurtma yo'q</p>
    {% endif %}
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'admin_orders.html'), 'w', encoding='utf-8') as f:
        f.write(admin_orders_html)
    
    # Admin Add Product template
    admin_add_product_html = '''{% extends "base.html" %}
{% block title %}Yangi mahsulot qo'shish - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <h2>Yangi mahsulot qo'shish</h2>
    
    <div class="card">
        <div class="card-body">
            <form method="POST" enctype="multipart/form-data">
                <div class="mb-3">
                    <label for="name" class="form-label">Nomi</label>
                    <input type="text" class="form-control" id="name" name="name" required>
                </div>
                <div class="mb-3">
                    <label for="description" class="form-label">Tavsif</label>
                    <textarea class="form-control" id="description" name="description" rows="3"></textarea>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="price" class="form-label">Narx</label>
                        <input type="number" class="form-control" id="price" name="price" step="0.01" required>
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="original_price" class="form-label">Asl narx</label>
                        <input type="number" class="form-control" id="original_price" name="original_price" step="0.01">
                    </div>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="stock" class="form-label">Ostida</label>
                        <input type="number" class="form-control" id="stock" name="stock" value="0" required>
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="category_id" class="form-label">Kategoriya</label>
                        <select class="form-select" id="category_id" name="category_id" required>
                            <option value="">Kategoriya tanlang</option>
                            {% for category in categories %}
                                <option value="{{ category.id }}">{{ category.name }}</option>
                            {% endfor %}
                        </select>
                    </div>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="seller_id" class="form-label">Sotuvchi</label>
                        <select class="form-select" id="seller_id" name="seller_id" required>
                            <option value="">Sotuvchi tanlang</option>
                            {% for seller in sellers %}
                                <option value="{{ seller.id }}">{{ seller.username }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="image" class="form-label">Rasm</label>
                        <input class="form-control" type="file" id="image" name="image">
                    </div>
                </div>
                <div class="mb-3 form-check">
                    <input type="checkbox" class="form-check-input" id="is_active" name="is_active" checked>
                    <label class="form-check-label" for="is_active">Faol</label>
                </div>
                <button type="submit" class="btn btn-primary">Qo'shish</button>
                <a href="{{ url_for('admin_products') }}" class="btn btn-secondary">Bekor qilish</a>
            </form>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'admin_add_product.html'), 'w', encoding='utf-8') as f:
        f.write(admin_add_product_html)
    
    # Admin Edit Product template
    admin_edit_product_html = '''{% extends "base.html" %}
{% block title %}Mahsulotni tahrirlash - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <h2>Mahsulotni tahrirlash</h2>
    
    <div class="card">
        <div class="card-body">
            <form method="POST" enctype="multipart/form-data">
                <div class="mb-3">
                    <label for="name" class="form-label">Nomi</label>
                    <input type="text" class="form-control" id="name" name="name" value="{{ product.name }}" required>
                </div>
                <div class="mb-3">
                    <label for="description" class="form-label">Tavsif</label>
                    <textarea class="form-control" id="description" name="description" rows="3">{{ product.description }}</textarea>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="price" class="form-label">Narx</label>
                        <input type="number" class="form-control" id="price" name="price" step="0.01" value="{{ product.price }}" required>
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="original_price" class="form-label">Asl narx</label>
                        <input type="number" class="form-control" id="original_price" name="original_price" step="0.01" value="{{ product.original_price or product.price }}">
                    </div>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="stock" class="form-label">Ostida</label>
                        <input type="number" class="form-control" id="stock" name="stock" value="{{ product.stock }}" required>
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="category_id" class="form-label">Kategoriya</label>
                        <select class="form-select" id="category_id" name="category_id" required>
                            <option value="">Kategoriya tanlang</option>
                            {% for category in categories %}
                                <option value="{{ category.id }}" {% if product.category_id == category.id %}selected{% endif %}>
                                    {{ category.name }}
                                </option>
                            {% endfor %}
                        </select>
                    </div>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="seller_id" class="form-label">Sotuvchi</label>
                        <select class="form-select" id="seller_id" name="seller_id" required>
                            <option value="">Sotuvchi tanlang</option>
                            {% for seller in sellers %}
                                <option value="{{ seller.id }}" {% if product.seller_id == seller.id %}selected{% endif %}>
                                    {{ seller.username }}
                                </option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="image" class="form-label">Rasm (yangilamoqchi bo'lsangiz)</label>
                        <input class="form-control" type="file" id="image" name="image">
                    </div>
                </div>
                <div class="mb-3 form-check">
                    <input type="checkbox" class="form-check-input" id="is_active" name="is_active" {% if product.is_active %}checked{% endif %}>
                    <label class="form-check-label" for="is_active">Faol</label>
                </div>
                <button type="submit" class="btn btn-primary">Saqlash</button>
                <a href="{{ url_for('admin_products') }}" class="btn btn-secondary">Bekor qilish</a>
            </form>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'admin_edit_product.html'), 'w', encoding='utf-8') as f:
        f.write(admin_edit_product_html)
    
    # Admin Settings template
    admin_settings_html = '''{% extends "base.html" %}
{% block title %}Sozlamalar - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <h2>Sozlamalar</h2>
    
    <div class="card">
        <div class="card-body">
            <form method="POST">
                <div class="mb-3">
                    <label for="site_name" class="form-label">Sayt nomi</label>
                    <input type="text" class="form-control" id="site_name" name="site_name" value="{{ settings.site_name }}">
                </div>
                <div class="mb-3">
                    <label for="site_description" class="form-label">Sayt tavsifi</label>
                    <textarea class="form-control" id="site_description" name="site_description" rows="3">{{ settings.site_description }}</textarea>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="currency" class="form-label">Valyuta</label>
                        <input type="text" class="form-control" id="currency" name="currency" value="{{ settings.currency }}">
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="default_language" class="form-label">Standart til</label>
                        <select class="form-select" id="default_language" name="default_language">
                            <option value="uz" {% if settings.default_language == 'uz' %}selected{% endif %}>O'zbek</option>
                            <option value="ru" {% if settings.default_language == 'ru' %}selected{% endif %}>Rus</option>
                        </select>
                    </div>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="tax_rate" class="form-label">Soliq stavkasi (%)</label>
                        <input type="number" class="form-control" id="tax_rate" name="tax_rate" step="0.01" value="{{ settings.tax_rate }}">
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="shipping_cost" class="form-label">Yetkazib berish narxi</label>
                        <input type="number" class="form-control" id="shipping_cost" name="shipping_cost" value="{{ settings.shipping_cost }}">
                    </div>
                </div>
                <button type="submit" class="btn btn-primary">Saqlash</button>
            </form>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'admin_settings.html'), 'w', encoding='utf-8') as f:
        f.write(admin_settings_html)
    
    # Login template
    login_html = '''{% extends "base.html" %}
{% block title %}Kirish - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-5">
    <div class="row justify-content-center">
        <div class="col-md-6">
            <div class="card">
                <div class="card-header">
                    <h3 class="text-center">Kirish</h3>
                </div>
                <div class="card-body">
                    <form method="POST">
                        <div class="mb-3">
                            <label for="email" class="form-label">Email</label>
                            <input type="email" class="form-control" id="email" name="email" required>
                        </div>
                        <div class="mb-3">
                            <label for="password" class="form-label">Parol</label>
                            <input type="password" class="form-control" id="password" name="password" required>
                        </div>
                        <div class="mb-3 form-check">
                            <input type="checkbox" class="form-check-input" id="remember" name="remember">
                            <label class="form-check-label" for="remember">Eslab qolish</label>
                        </div>
                        <button type="submit" class="btn btn-primary w-100">Kirish</button>
                    </form>
                    <div class="text-center mt-3">
                        <p>Hisobingiz yo'qmi? <a href="{{ url_for('register') }}">Ro'yxatdan o'tish</a></p>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'login.html'), 'w', encoding='utf-8') as f:
        f.write(login_html)
    
    # Register template
    register_html = '''{% extends "base.html" %}
{% block title %}Ro'yxatdan o'tish - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-5">
    <div class="row justify-content-center">
        <div class="col-md-6">
            <div class="card">
                <div class="card-header">
                    <h3 class="text-center">Ro'yxatdan o'tish</h3>
                </div>
                <div class="card-body">
                    <form method="POST">
                        <div class="row">
                            <div class="col-md-6 mb-3">
                                <label for="first_name" class="form-label">Ism</label>
                                <input type="text" class="form-control" id="first_name" name="first_name" required>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label for="last_name" class="form-label">Familiya</label>
                                <input type="text" class="form-control" id="last_name" name="last_name" required>
                            </div>
                        </div>
                        <div class="mb-3">
                            <label for="username" class="form-label">Foydalanuvchi nomi</label>
                            <input type="text" class="form-control" id="username" name="username" required>
                        </div>
                        <div class="mb-3">
                            <label for="email" class="form-label">Email</label>
                            <input type="email" class="form-control" id="email" name="email" required>
                        </div>
                        <div class="mb-3">
                            <label for="password" class="form-label">Parol</label>
                            <input type="password" class="form-control" id="password" name="password" required>
                        </div>
                        <div class="mb-3">
                            <label for="confirm_password" class="form-label">Parolni tasdiqlang</label>
                            <input type="password" class="form-control" id="confirm_password" name="confirm_password" required>
                        </div>
                        <button type="submit" class="btn btn-primary w-100">Ro'yxatdan o'tish</button>
                    </form>
                    <div class="text-center mt-3">
                        <p>Hisobingiz bormi? <a href="{{ url_for('login') }}">Kirish</a></p>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'register.html'), 'w', encoding='utf-8') as f:
        f.write(register_html)
    
    # Checkout template
    checkout_html = '''{% extends "base.html" %}
{% block title %}Buyurtma berish - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <h2>Buyurtma berish</h2>
    <div class="row">
        <div class="col-md-8">
            <form method="POST">
                <div class="card mb-4">
                    <div class="card-header">
                        <h5>Yetkazib berish manzili</h5>
                    </div>
                    <div class="card-body">
                        <div class="mb-3">
                            <label for="shipping_address" class="form-label">Manzil</label>
                            <input type="text" class="form-control" id="shipping_address" name="shipping_address" value="{{ current_user.address or '' }}" required>
                        </div>
                        <div class="mb-3">
                            <label for="city" class="form-label">Shahar</label>
                            <input type="text" class="form-control" id="city" name="city" value="{{ current_user.city or '' }}" required>
                        </div>
                        <div class="mb-3">
                            <label for="phone" class="form-label">Telefon</label>
                            <input type="text" class="form-control" id="phone" name="phone" value="{{ current_user.phone or '' }}" required>
                        </div>
                        <div class="mb-3">
                            <label for="first_name" class="form-label">Ism</label>
                            <input type="text" class="form-control" id="first_name" name="first_name" value="{{ current_user.first_name or '' }}" required>
                        </div>
                        <div class="mb-3">
                            <label for="last_name" class="form-label">Familiya</label>
                            <input type="text" class="form-control" id="last_name" name="last_name" value="{{ current_user.last_name or '' }}" required>
                        </div>
                    </div>
                </div>
                
                <div class="card mb-4">
                    <div class="card-header">
                        <h5>To'lov usuli</h5>
                    </div>
                    <div class="card-body">
                        <div class="form-check">
                            <input class="form-check-input" type="radio" name="payment_method" id="cash" value="naqd" checked>
                            <label class="form-check-label" for="cash">
                                Naqd pul
                            </label>
                        </div>
                        <div class="form-check">
                            <input class="form-check-input" type="radio" name="payment_method" id="card" value="karta">
                            <label class="form-check-label" for="card">
                                Bank kartasi
                            </label>
                        </div>
                    </div>
                </div>
                
                <div class="card mb-4">
                    <div class="card-header">
                        <h5>Izoh</h5>
                    </div>
                    <div class="card-body">
                        <div class="mb-3">
                            <label for="notes" class="form-label">Buyurtmaga izoh qo'shish</label>
                            <textarea class="form-control" id="notes" name="notes" rows="3"></textarea>
                        </div>
                    </div>
                </div>
                
                <button type="submit" class="btn btn-success btn-lg">Buyurtma berish</button>
                <a href="{{ url_for('cart') }}" class="btn btn-secondary">Orqaga</a>
            </form>
        </div>
        <div class="col-md-4">
            <div class="card">
                <div class="card-header">
                    <h5>Buyurtma xulosasi</h5>
                </div>
                <div class="card-body">
                    <h6>Buyurtma mahsulotlari:</h6>
                    {% for item in cart_items %}
                    <div class="d-flex justify-content-between">
                        <span>{{ item.product.name }} x {{ item.quantity }}</span>
                        <span>{{ "{:,.0f}".format(item.product.price * item.quantity) }} so'm</span>
                    </div>
                    {% endfor %}
                    <hr>
                    <div class="d-flex justify-content-between">
                        <strong>Jami:</strong>
                        <strong>{{ "{:,.0f}".format(total) }} so'm</strong>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'checkout.html'), 'w', encoding='utf-8') as f:
        f.write(checkout_html)
    
    # Contact template
    contact_html = '''{% extends "base.html" %}
{% block title %}Aloqa - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <div class="row">
        <div class="col-md-8 mx-auto">
            <div class="card">
                <div class="card-header">
                    <h3>Biz bilan aloqada bo'ling</h3>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-6">
                            <h5><i class="fas fa-map-marker-alt"></i> Manzil</h5>
                            <p>Toshkent shahri, Yunusobod tumani</p>
                            <h5><i class="fas fa-phone"></i> Telefon</h5>
                            <p>+998 90 123 45 67</p>
                            <h5><i class="fas fa-envelope"></i> Email</h5>
                            <p>info@dokon.uz</p>
                        </div>
                        <div class="col-md-6">
                            <h5>Ish vaqti</h5>
                            <p>Dushanba - Juma: 9:00 - 18:00</p>
                            <p>Shanba: 10:00 - 16:00</p>
                            <p>Yakshanba: Dam olish kuni</p>
                        </div>
                    </div>
                    <hr>
                    <h5>Xabar yuborish</h5>
                    <form>
                        <div class="mb-3">
                            <label for="name" class="form-label">Ismingiz</label>
                            <input type="text" class="form-control" id="name">
                        </div>
                        <div class="mb-3">
                            <label for="email" class="form-label">Email</label>
                            <input type="email" class="form-control" id="email">
                        </div>
                        <div class="mb-3">
                            <label for="message" class="form-label">Xabar</label>
                            <textarea class="form-control" id="message" rows="4"></textarea>
                        </div>
                        <button type="submit" class="btn btn-primary">Yuborish</button>
                    </form>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'contact.html'), 'w', encoding='utf-8') as f:
        f.write(contact_html)
    
    # 404 template
    error404_html = '''{% extends "base.html" %}
{% block title %}Sahifa topilmadi - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-5">
    <div class="row">
        <div class="col-md-8 mx-auto text-center">
            <h1 class="display-1">404</h1>
            <h2>Sahifa topilmadi</h2>
            <p class="lead">Kechirasiz, siz qidirayotgan sahifa mavjud emas.</p>
            <a href="{{ url_for('index') }}" class="btn btn-primary">Bosh sahifaga qaytish</a>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, '404.html'), 'w', encoding='utf-8') as f:
        f.write(error404_html)
    
    # 500 template
    error500_html = '''{% extends "base.html" %}
{% block title %}Server xatosi - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-5">
    <div class="row">
        <div class="col-md-8 mx-auto text-center">
            <h1 class="display-1">500</h1>
            <h2>Server xatosi</h2>
            <p class="lead">Kechirasiz, serverda xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko'ring.</p>
            <a href="{{ url_for('index') }}" class="btn btn-primary">Bosh sahifaga qaytish</a>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, '500.html'), 'w', encoding='utf-8') as f:
        f.write(error500_html)
    
    # Profile template
    profile_html = '''{% extends "base.html" %}
{% block title %}Profil - Online Dokon{% endblock %}
{% block content %}
<div class="container mt-4">
    <div class="row">
        <div class="col-md-8 mx-auto">
            <div class="card">
                <div class="card-header">
                    <h3>Profil</h3>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-6">
                            <p><strong>Foydalanuvchi nomi:</strong> {{ current_user.username }}</p>
                            <p><strong>Email:</strong> {{ current_user.email }}</p>
                            <p><strong>Ism:</strong> {{ current_user.first_name or 'Ko\'rsatilmagan' }}</p>
                            <p><strong>Familiya:</strong> {{ current_user.last_name or 'Ko\'rsatilmagan' }}</p>
                        </div>
                        <div class="col-md-6">
                            <p><strong>Telefon:</strong> {{ current_user.phone or 'Ko\'rsatilmagan' }}</p>
                            <p><strong>Manzil:</strong> {{ current_user.address or 'Ko\'rsatilmagan' }}</p>
                            <p><strong>Shahar:</strong> {{ current_user.city or 'Ko\'rsatilmagan' }}</p>
                            <p><strong>Davlat:</strong> {{ current_user.country or 'Ko\'rsatilmagan' }}</p>
                        </div>
                    </div>
                    <a href="{{ url_for('edit_profile') }}" class="btn btn-primary">Tahrirlash</a>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
    '''
    with open(os.path.join(templates_dir, 'profile.html'), 'w', encoding='utf-8') as f:
        f.write(profile_html)

if __name__ == '__main__':
    with app.app_context():
        # Create database tables
        db.create_all()
        
        # Create sample categories if none exist
        if Category.query.count() == 0:
            categories = [
                Category(name="Elektronika", description="Telefonlar, kompyuterlar va boshqa elektronika"),
                Category(name="Kiyim", description="Erkaklar va ayollar kiyimi"),
                Category(name="Uy-ro'zg'or buyumlari", description="Uy uchun kerakli buyumlar"),
                Category(name="Sport va o'yin-kulgi", description="Sport anjomlari va o'yinlar")
            ]
            for category in categories:
                db.session.add(category)
            db.session.commit()
        
        # Create admin user if none exist
        if User.query.count() == 0:
            admin = User(
                username="admin",
                email="admin@dokon.uz",
                first_name="Admin",
                last_name="User",
                is_admin=True,
                is_seller=True
            )
            admin.set_password("admin123")
            db.session.add(admin)
            db.session.commit()
            
            # Create sample seller
            seller = User(
                username="seller",
                email="seller@dokon.uz",
                first_name="Seller",
                last_name="User",
                is_seller=True
            )
            seller.set_password("seller123")
            db.session.add(seller)
            db.session.commit()
            
            # Create sample products
            if Product.query.count() == 0:
                products = [
                    Product(
                        name="Smartfon iPhone 14",
                        description="Yangi avlod iPhone smartfoni, 128GB xotira",
                        price=12000000,
                        original_price=13000000,
                        stock=10,
                        category_id=1,
                        seller_id=seller.id
                    ),
                    Product(
                        name="Noutbuk Lenovo ThinkPad",
                        description="Professional ish uchun mo'ljallangan noutbuk",
                        price=8500000,
                        stock=5,
                        category_id=1,
                        seller_id=seller.id
                    ),
                    Product(
                        name="Erkaklar koylagi",
                        description="Menga yoqarli erkaklar koylagi, M hajm",
                        price=350000,
                        stock=20,
                        category_id=2,
                        seller_id=seller.id
                    )
                ]
                for product in products:
                    db.session.add(product)
                db.session.commit()
    
    # Create templates
    create_templates()
    app.run(debug=True, host='127.0.0.1', port=5000)
