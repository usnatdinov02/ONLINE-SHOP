#!/usr/bin/env python3
"""
Database initialization script for Uzum Market
Creates tables and populates with sample data
"""

from app import app, db, User, Category, Product
from werkzeug.security import generate_password_hash
import random

def init_database():
    """Initialize database with tables and sample data"""
    with app.app_context():
        # Drop all tables and recreate
        db.drop_all()
        db.create_all()
        
        # Create admin user
        admin = User(
            username='admin',
            email='admin@uzummarket.uz',
            first_name='Admin',
            last_name='User',
            is_admin=True
        )
        admin.set_password('Admin123!')
        db.session.add(admin)
        
        # Create sample regular user
        user = User(
            username='john_doe',
            email='john@example.com',
            first_name='John',
            last_name='Doe',
            phone='+998901234567',
            address='123 Main Street',
            city='Tashkent',
            country='Uzbekistan'
        )
        user.set_password('User123!')
        db.session.add(user)
        
        # Create categories
        categories_data = [
            {'name': 'Electronics', 'description': 'Latest gadgets and electronics', 'image_url': 'https://via.placeholder.com/300x200/007cc7/ffffff?text=Electronics'},
            {'name': 'Fashion', 'description': 'Trendy clothing and accessories', 'image_url': 'https://via.placeholder.com/300x200/ff6b00/ffffff?text=Fashion'},
            {'name': 'Home & Garden', 'description': 'Everything for your home', 'image_url': 'https://via.placeholder.com/300x200/28a745/ffffff?text=Home'},
            {'name': 'Sports & Fitness', 'description': 'Sports equipment and fitness gear', 'image_url': 'https://via.placeholder.com/300x200/dc3545/ffffff?text=Sports'},
            {'name': 'Books & Media', 'description': 'Books, movies, and music', 'image_url': 'https://via.placeholder.com/300x200/6f42c1/ffffff?text=Books'},
            {'name': 'Beauty & Health', 'description': 'Beauty products and health items', 'image_url': 'https://via.placeholder.com/300x200/fd7e14/ffffff?text=Beauty'},
            {'name': 'Toys & Games', 'description': 'Fun toys and games for all ages', 'image_url': 'https://via.placeholder.com/300x200/20c997/ffffff?text=Toys'},
            {'name': 'Food & Beverages', 'description': 'Fresh food and beverages', 'image_url': 'https://via.placeholder.com/300x200/ffc107/ffffff?text=Food'},
        ]
        
        categories = []
        for cat_data in categories_data:
            category = Category(**cat_data)
            categories.append(category)
            db.session.add(category)
        
        db.session.commit()
        
        # Create sample products
        products_data = [
            # Electronics
            {
                'name': 'iPhone 15 Pro',
                'description': 'Latest Apple iPhone with advanced camera system and A17 Pro chip',
                'price': 999.99,
                'original_price': 1199.99,
                'stock': 50,
                'category_id': categories[0].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/007cc7/ffffff?text=iPhone+15',
                'rating': 4.8,
                'review_count': 234
            },
            {
                'name': 'Samsung Galaxy S24',
                'description': 'Powerful Android smartphone with excellent camera',
                'price': 899.99,
                'original_price': 999.99,
                'stock': 75,
                'category_id': categories[0].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/007cc7/ffffff?text=Galaxy+S24',
                'rating': 4.6,
                'review_count': 156
            },
            {
                'name': 'MacBook Air M3',
                'description': 'Ultra-thin laptop with Apple M3 chip and all-day battery',
                'price': 1299.99,
                'stock': 25,
                'category_id': categories[0].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/007cc7/ffffff?text=MacBook+Air',
                'rating': 4.9,
                'review_count': 89
            },
            
            # Fashion
            {
                'name': 'Designer Jeans',
                'description': 'Premium quality denim jeans with modern fit',
                'price': 89.99,
                'original_price': 119.99,
                'stock': 100,
                'category_id': categories[1].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/ff6b00/ffffff?text=Designer+Jeans',
                'rating': 4.4,
                'review_count': 67
            },
            {
                'name': 'Leather Jacket',
                'description': 'Genuine leather jacket for style and comfort',
                'price': 199.99,
                'stock': 40,
                'category_id': categories[1].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/ff6b00/ffffff?text=Leather+Jacket',
                'rating': 4.7,
                'review_count': 43
            },
            
            # Home & Garden
            {
                'name': 'Smart Home Hub',
                'description': 'Control all your smart devices from one place',
                'price': 149.99,
                'stock': 60,
                'category_id': categories[2].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/28a745/ffffff?text=Smart+Hub',
                'rating': 4.5,
                'review_count': 112
            },
            {
                'name': 'Coffee Maker Pro',
                'description': 'Professional grade coffee maker for perfect brew',
                'price': 249.99,
                'original_price': 299.99,
                'stock': 35,
                'category_id': categories[2].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/28a745/ffffff?text=Coffee+Maker',
                'rating': 4.6,
                'review_count': 78
            },
            
            # Sports & Fitness
            {
                'name': 'Yoga Mat Premium',
                'description': 'Non-slip premium yoga mat for all exercises',
                'price': 39.99,
                'stock': 80,
                'category_id': categories[3].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/dc3545/ffffff?text=Yoga+Mat',
                'rating': 4.3,
                'review_count': 145
            },
            {
                'name': 'Fitness Tracker',
                'description': 'Advanced fitness tracker with heart rate monitor',
                'price': 129.99,
                'original_price': 159.99,
                'stock': 65,
                'category_id': categories[3].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/dc3545/ffffff?text=Fitness+Tracker',
                'rating': 4.4,
                'review_count': 203
            },
            
            # Books & Media
            {
                'name': 'Programming Python',
                'description': 'Comprehensive guide to Python programming',
                'price': 49.99,
                'stock': 120,
                'category_id': categories[4].id,
                'seller_id': admin.id,
                'image_url': 'https://via.placeholder.com/400x300/6f42c1/ffffff?text=Python+Book',
                'rating': 4.8,
                'review_count': 567
            }
        ]
        
        for product_data in products_data:
            product = Product(**product_data)
            # Add some random sold count for popularity
            product.sold_count = random.randint(10, 200)
            product.views = random.randint(100, 1000)
            db.session.add(product)
        
        db.session.commit()
        
        print("✅ Database initialized successfully!")
        print("📊 Sample data created:")
        print(f"   - {len(categories_data)} categories")
        print(f"   - {len(products_data)} products")
        print("👤 Admin credentials:")
        print("   - Username: admin")
        print("   - Email: admin@uzummarket.uz")
        print("   - Password: Admin123!")
        print("👤 Test user credentials:")
        print("   - Username: john_doe")
        print("   - Email: john@example.com")
        print("   - Password: User123!")

if __name__ == '__main__':
    init_database()