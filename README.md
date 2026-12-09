# Cricket Accessories E-Commerce Website

A full-stack e-commerce website built with Django for selling cricket accessories and equipment.

## Features

### Frontend
- **Responsive Design**: Mobile-friendly interface using Bootstrap 5
- **Modern UI**: Clean, professional design with smooth navigation
- **Product Catalog**: Browse products by category with filtering and search
- **Product Details**: Detailed product pages with reviews and ratings
- **Shopping Cart**: Add to cart functionality with quantity management
- **User Authentication**: Registration, login, and profile management
- **Contact Form**: Get in touch with the store

### Backend
- **Django Framework**: Robust backend with MVC architecture
- **Admin Panel**: Complete website management through Django admin
- **Database**: MySQL database for data persistence
- **User Management**: Secure authentication and authorization
- **Order Management**: Complete order processing system
- **Payment Processing**: Multiple payment methods support
- **Review System**: Customer reviews and ratings

### Admin Features
- **Product Management**: Add, update, delete cricket accessories
- **Category Management**: Organize products by categories
- **Order Management**: View and manage customer orders
- **User Management**: Manage customer accounts
- **Inventory Management**: Track stock levels
- **Review Management**: Moderate customer reviews

## Technology Stack

- **Backend**: Django 4.2.7, Python
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Database**: MySQL
- **Image Processing**: Pillow
- **Authentication**: Django's built-in authentication system

## Installation

### Prerequisites
- Python 3.8+
- MySQL Server
- pip

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd cricket-accessories-store
   ```

2. **Create a virtual environment**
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

4. **Database Setup**
   - Create a MySQL database named `cricket_store`
   - Update database credentials in `cricket_store/settings.py`

5. **Run migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Collect static files**
   ```bash
   python manage.py collectstatic
   ```

8. **Run the development server**
   ```bash
   python manage.py runserver
   ```

9. **Access the application**
   - Website: http://127.0.0.1:8000/
   - Admin Panel: http://127.0.0.1:8000/admin/

## Project Structure

```
cricket-accessories-store/
├── cricket_store/          # Main Django project directory
│   ├── __init__.py
│   ├── settings.py         # Django settings
│   ├── urls.py            # Main URL configuration
│   ├── wsgi.py            # WSGI configuration
│   └── asgi.py            # ASGI configuration
├── store/                 # Store app (products, categories, orders)
│   ├── models.py          # Product, Category, Order models
│   ├── views.py           # Store views
│   ├── urls.py            # Store URLs
│   ├── forms.py           # Store forms
│   └── admin.py           # Store admin configuration
├── accounts/              # User accounts app
│   ├── models.py          # User profile model
│   ├── views.py           # Authentication views
│   ├── forms.py           # User forms
│   └── urls.py            # Accounts URLs
├── cart/                  # Shopping cart app
│   ├── models.py          # Cart models
│   ├── views.py           # Cart views
│   ├── cart.py            # Cart functionality
│   └── urls.py            # Cart URLs
├── orders/                # Order processing app
│   ├── views.py           # Order views
│   ├── forms.py           # Order forms
│   └── urls.py            # Order URLs
├── templates/             # HTML templates
│   ├── base.html          # Base template
│   ├── store/             # Store templates
│   ├── accounts/          # Account templates
│   ├── cart/              # Cart templates
│   └── orders/            # Order templates
├── static/                # Static files (CSS, JS, images)
├── media/                 # User uploaded files
├── manage.py              # Django management script
├── requirements.txt      # Python dependencies
└── README.md             # This file
```

## Usage

### Admin Panel
1. Access the admin panel at `/admin/`
2. Login with your superuser credentials
3. Add categories and products
4. Manage orders and customer accounts

### Website Features
- **Browse Products**: View products by category or search
- **Product Details**: View detailed information and reviews
- **Shopping Cart**: Add products to cart and manage quantities
- **Checkout**: Complete orders with multiple payment options
- **User Account**: Register, login, and manage profile
- **Order History**: View past orders and track status

## Database Models

### Store App
- **Category**: Product categories
- **Product**: Product information with images
- **Order**: Customer orders
- **OrderItem**: Individual order items
- **Payment**: Payment information
- **Review**: Customer reviews

### Accounts App
- **UserProfile**: Extended user information

### Cart App
- **Cart**: Shopping cart sessions
- **CartItem**: Individual cart items

## Features Implemented

✅ User Authentication (Register, Login, Logout)
✅ Product Catalog with Categories
✅ Shopping Cart Functionality
✅ Order Management System
✅ Admin Panel for Management
✅ Product Search and Filtering
✅ Customer Reviews and Ratings
✅ Responsive Design
✅ Payment Processing (Multiple Methods)
✅ Razorpay Integration
✅ Email Notifications
✅ Form Validation
✅ Error Handling

## Razorpay Payment Integration

The website now supports Razorpay as a payment method. Here's how to configure it:

### Setup Instructions:

1. **Get Razorpay API Keys:**
   - Sign up at [Razorpay](https://razorpay.com/)
   - Go to Settings → API Keys
   - Generate Test API Keys for development

2. **Update Configuration:**
   - Open `cricket_store/settings.py`
   - Replace the placeholder keys with your actual Razorpay keys:
   ```python
   RAZORPAY_KEY_ID = 'rzp_test_YOUR_ACTUAL_KEY_ID'
   RAZORPAY_KEY_SECRET = 'YOUR_ACTUAL_SECRET_KEY'
   ```

3. **Payment Flow:**
   - User selects "Razorpay" during checkout
   - Redirected to Razorpay payment page
   - Payment is processed securely
   - Automatic payment verification
   - Order confirmation upon successful payment

### Supported Payment Methods via Razorpay:
- Credit/Debit Cards
- Net Banking
- UPI
- Wallets (Paytm, PhonePe, etc.)
- EMI Options

### Security Features:
- Secure payment gateway integration
- Payment signature verification
- CSRF protection
- Order ID validation

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License.

## Support

For support and queries, please contact:
- Email: info@cricketstore.com
- Phone: +1 (555) 123-4567

---

**Note**: This is a college-level project demonstrating full-stack web development using Django. It includes all essential features of an e-commerce website and is suitable for educational purposes.
