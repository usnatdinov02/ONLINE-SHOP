# 🛒 Uzum Market - Complete E-commerce Platform

A fully functional and secure online shopping website inspired by Uzum Market with a beautiful Alibaba-inspired yellow theme design.

![Uzum Market](https://via.placeholder.com/800x400/ff6b00/ffffff?text=Uzum+Market+-+Online+Shopping)

## ✨ Features

### 🏪 **Complete E-commerce Functionality**
- **Product Management**: Full CRUD operations for products with image uploads
- **Shopping Cart**: Add, remove, update quantities with real-time updates
- **Secure Checkout**: Complete order processing with delivery information
- **Order Management**: Track orders from placement to delivery
- **User Reviews**: Rate and review products with verification
- **Wishlist**: Save favorite products for later

### 👨‍💼 **Secure Admin Panel**
- **Protected Access**: Secure authentication with admin-only access
- **Dashboard Analytics**: Sales charts, user statistics, and revenue tracking
- **Product Management**: Add, edit, delete products with image gallery
- **Order Management**: View and update order statuses
- **User Management**: Manage user accounts and permissions
- **Category Management**: Organize products into categories
- **Settings Control**: Configure site-wide settings

### 🔐 **Advanced Security Features**
- **CSRF Protection**: Cross-Site Request Forgery protection
- **XSS Prevention**: Input sanitization and output encoding
- **Rate Limiting**: Prevent brute force attacks and spam
- **Secure Sessions**: HTTP-only, secure cookies with CSRF tokens
- **Password Security**: Strong password requirements and hashing
- **SQL Injection Protection**: Parameterized queries and ORM usage
- **Security Headers**: Comprehensive security headers implementation

### 🎨 **Modern UI/UX Design**
- **Responsive Design**: Mobile-first approach, works on all devices
- **Alibaba-Inspired Theme**: Beautiful yellow color scheme with modern aesthetics
- **Interactive Elements**: Smooth animations, hover effects, and transitions
- **Product Sliders**: Swiper.js integration for beautiful product showcases
- **Search Functionality**: Real-time search with autocomplete suggestions
- **Loading States**: User-friendly loading indicators and progress bars

### 🚀 **Technical Excellence**
- **Flask Backend**: Robust Python web framework
- **SQLAlchemy ORM**: Database abstraction and relationship management
- **Bootstrap 5**: Modern CSS framework for responsive design
- **JavaScript ES6+**: Modern JavaScript with async/await patterns
- **Chart.js**: Beautiful charts and analytics visualization
- **Font Awesome**: Comprehensive icon library

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)
- Git

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd uzum-market
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the database**
   ```bash
   python init_db.py
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Access the application**
   - Website: http://localhost:5000
   - Admin Panel: http://localhost:5000/admin

## 🔑 Default Credentials

### Admin Account
- **Username**: `admin`
- **Email**: `admin@uzummarket.uz`
- **Password**: `Admin123!`

### Test User Account
- **Username**: `john_doe`
- **Email**: `john@example.com`
- **Password**: `User123!`

## 📁 Project Structure

```
uzum-market/
├── app.py                 # Main Flask application
├── init_db.py            # Database initialization script
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── static/               # Static assets
│   ├── css/
│   │   └── style.css     # Custom CSS with yellow theme
│   ├── js/
│   │   └── main.js       # JavaScript functionality
│   ├── images/           # Site images
│   └── uploads/          # User uploaded files
└── templates/            # HTML templates
    ├── base.html         # Base template with navigation
    ├── index.html        # Homepage with sliders
    ├── login.html        # User login page
    ├── register.html     # User registration page
    ├── admin_dashboard.html # Admin dashboard
    └── ...               # Other templates
```

## 🔒 Security Features

### Authentication & Authorization
- **Secure Password Hashing**: Using Werkzeug's secure password hashing
- **Session Management**: Secure session handling with Flask-Login
- **Admin Protection**: Admin routes protected with decorators
- **CSRF Protection**: All forms protected against CSRF attacks

### Input Validation & Sanitization
- **XSS Prevention**: All user inputs sanitized and escaped
- **SQL Injection Protection**: Using SQLAlchemy ORM
- **File Upload Security**: Secure filename handling and type validation
- **Form Validation**: Comprehensive client and server-side validation

### Security Headers
```python
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: (comprehensive CSP policy)
```

### Rate Limiting
- **Login Attempts**: 10 attempts per minute
- **Registration**: 5 attempts per minute
- **General API**: 1000 requests per hour, 50 per minute

## 🎨 Design Features

### Color Scheme (Alibaba-Inspired)
- **Primary Yellow**: `#ff6b00`
- **Secondary Yellow**: `#ffc107`
- **Light Yellow**: `#fff3cd`
- **Accent Colors**: Strategic use of complementary colors

### UI Components
- **Product Cards**: Hover effects, rating displays, price formatting
- **Navigation**: Sticky header with search and cart functionality
- **Forms**: Floating labels, validation feedback, loading states
- **Buttons**: Gradient backgrounds, hover animations
- **Modals**: Clean, accessible modal dialogs

### Responsive Design
- **Mobile-First**: Optimized for mobile devices
- **Breakpoints**: Bootstrap's responsive grid system
- **Touch-Friendly**: Large touch targets and intuitive gestures

## 🚀 API Endpoints

### Public Endpoints
- `GET /` - Homepage
- `GET /products` - Product listing
- `GET /product/<id>` - Product details
- `POST /register` - User registration
- `POST /login` - User login

### Protected User Endpoints
- `GET /cart` - Shopping cart
- `POST /cart/add/<id>` - Add to cart
- `GET /orders` - Order history
- `POST /checkout` - Place order

### Admin Endpoints
- `GET /admin` - Admin dashboard
- `GET /admin/products` - Manage products
- `POST /admin/add_product` - Add new product
- `GET /admin/orders` - Manage orders
- `GET /admin/users` - Manage users

## 📊 Database Schema

### Core Tables
- **Users**: User accounts with authentication
- **Categories**: Product categories
- **Products**: Product information with relationships
- **Orders**: Order management and tracking
- **Cart Items**: Shopping cart functionality
- **Reviews**: Product reviews and ratings

### Relationships
- User → Orders (One-to-Many)
- User → Cart Items (One-to-Many)
- User → Reviews (One-to-Many)
- Category → Products (One-to-Many)
- Product → Order Items (One-to-Many)
- Product → Reviews (One-to-Many)

## 🔧 Configuration

### Environment Variables
Create a `.env` file for production:
```env
SECRET_KEY=your-secret-key-here
DATABASE_URL=your-database-url
FLASK_ENV=production
MAIL_SERVER=your-mail-server
MAIL_USERNAME=your-email
MAIL_PASSWORD=your-password
```

### Production Deployment
1. **Use a production WSGI server** (Gunicorn included)
   ```bash
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

2. **Set up reverse proxy** (Nginx recommended)
3. **Configure SSL certificate** for HTTPS
4. **Use production database** (PostgreSQL recommended)
5. **Set up monitoring** and logging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

If you encounter any issues or have questions:

1. Check the [Issues](../../issues) page
2. Create a new issue with detailed information
3. Contact: support@uzummarket.uz

## 🙏 Acknowledgments

- **Uzum Market** for inspiration
- **Alibaba** for the design inspiration
- **Flask** community for excellent documentation
- **Bootstrap** for the responsive framework
- **Font Awesome** for the beautiful icons

---

**Made with ❤️ for the e-commerce community**

🌟 **Star this repository if you found it helpful!**