from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import random

app = Flask(__name__)
app.config['SECRET_KEY'] = 'newstartagri-premium-secret-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/images/products'

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='user')
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    orders = db.relationship('Order', backref='user', lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    original_price = db.Column(db.Float)
    category = db.Column(db.String(50), nullable=False)
    image_url = db.Column(db.String(200))
    stock = db.Column(db.Integer, default=0)
    featured = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    order_items = db.relationship('OrderItem', backref='product', lazy=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')
    shipping_address = db.Column(db.Text)
    payment_method = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    items = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)

class Blog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    excerpt = db.Column(db.String(300))
    image_url = db.Column(db.String(200))
    author = db.Column(db.String(100), default='NewstartAgri Team')
    category = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='new')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Routes
@app.route('/')
def index():
    featured_products = Product.query.filter_by(featured=True).limit(8).all()
    latest_products = Product.query.order_by(Product.created_at.desc()).limit(6).all()
    blogs = Blog.query.order_by(Blog.created_at.desc()).limit(3).all()
    
    # Add image URLs if not present
    for product in featured_products + latest_products:
        if not product.image_url:
            product.image_url = f"https://picsum.photos/400/300?random={product.id}"
    
    for blog in blogs:
        if not blog.image_url:
            blog.image_url = f"https://picsum.photos/400/250?random={blog.id+100}"
    
    return render_template('index.html', 
                         featured_products=featured_products,
                         latest_products=latest_products,
                         blogs=blogs)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/products')
def products():
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    
    query = Product.query
    
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(Product.name.contains(search))
    
    products = query.all()
    categories = db.session.query(Product.category).distinct().all()
    
    # Add image URLs if not present
    for product in products:
        if not product.image_url:
            product.image_url = f"https://picsum.photos/400/300?random={product.id}"
    
    return render_template('products.html', products=products, categories=categories)

@app.route('/product/<int:id>')
def product_detail(id):
    product = Product.query.get_or_404(id)
    related_products = Product.query.filter(Product.category == product.category, Product.id != product.id).limit(4).all()
    
    if not product.image_url:
        product.image_url = f"https://picsum.photos/600/400?random={product.id}"
    
    for related in related_products:
        if not related.image_url:
            related.image_url = f"https://picsum.photos/400/300?random={related.id}"
    
    return render_template('product_detail.html', product=product, related_products=related_products)

@app.route('/blogs')
def blogs():
    category = request.args.get('category', '')
    
    query = Blog.query
    if category:
        query = query.filter_by(category=category)
    
    blogs = query.order_by(Blog.created_at.desc()).all()
    categories = db.session.query(Blog.category).distinct().all()
    
    for blog in blogs:
        if not blog.image_url:
            blog.image_url = f"https://picsum.photos/400/250?random={blog.id+100}"
    
    return render_template('blogs.html', blogs=blogs, categories=categories)

@app.route('/blog/<int:id>')
def blog_detail(id):
    blog = Blog.query.get_or_404(id)
    recent_blogs = Blog.query.filter(Blog.id != id).order_by(Blog.created_at.desc()).limit(3).all()
    
    if not blog.image_url:
        blog.image_url = f"https://picsum.photos/800/400?random={blog.id+100}"
    
    for recent in recent_blogs:
        if not recent.image_url:
            recent.image_url = f"https://picsum.photos/400/250?random={recent.id+100}"
    
    return render_template('blog_detail.html', blog=blog, recent_blogs=recent_blogs)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        subject = request.form['subject']
        message = request.form['message']
        
        contact = Contact(name=name, email=email, subject=subject, message=message)
        db.session.add(contact)
        db.session.commit()
        
        flash('Your message has been sent successfully! We will get back to you soon.', 'success')
        return redirect(url_for('contact'))
    
    return render_template('contact.html')

@app.route('/cart')
def cart():
    cart = session.get('cart', {})
    cart_items = []
    total = 0
    subtotal = 0
    
    for product_id, quantity in cart.items():
        product = Product.query.get(product_id)
        if product:
            item_total = product.price * quantity
            subtotal += item_total
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'total': item_total
            })
    
    # Calculate shipping and total
    shipping = 10 if subtotal > 0 and subtotal < 100 else 0
    total = subtotal + shipping
    
    return render_template('cart.html', cart_items=cart_items, subtotal=subtotal, shipping=shipping, total=total)

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    cart = session.get('cart', {})
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    session['cart'] = cart
    flash('Product added to cart successfully!', 'success')
    return redirect(request.referrer or url_for('products'))

@app.route('/update_cart', methods=['POST'])
def update_cart():
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 0))
    
    cart = session.get('cart', {})
    
    if quantity <= 0:
        cart.pop(str(product_id), None)
        flash('Product removed from cart.', 'info')
    else:
        cart[str(product_id)] = quantity
        flash('Cart updated successfully!', 'success')
    
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    cart.pop(str(product_id), None)
    session['cart'] = cart
    flash('Product removed from cart.', 'info')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        flash('Please login to proceed with checkout', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        cart = session.get('cart', {})
        if not cart:
            flash('Your cart is empty', 'warning')
            return redirect(url_for('cart'))
        
        shipping_address = request.form['shipping_address']
        payment_method = request.form['payment_method']
        
        total = 0
        order = Order(
            user_id=session['user_id'], 
            total_amount=0,
            shipping_address=shipping_address,
            payment_method=payment_method
        )
        db.session.add(order)
        db.session.flush()
        
        for product_id, quantity in cart.items():
            product = Product.query.get(product_id)
            if product and product.stock >= quantity:
                item_total = product.price * quantity
                total += item_total
                
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product_id,
                    quantity=quantity,
                    price=product.price
                )
                db.session.add(order_item)
                
                product.stock -= quantity
            else:
                flash(f'Sorry, {product.name} is out of stock or quantity not available.', 'error')
                return redirect(url_for('cart'))
        
        order.total_amount = total
        db.session.commit()
        session['cart'] = {}
        
        flash('Order placed successfully! Thank you for your purchase.', 'success')
        return redirect(url_for('user_orders'))
    
    cart = session.get('cart', {})
    if not cart:
        return redirect(url_for('cart'))
    
    user = User.query.get(session['user_id'])
    return render_template('checkout.html', user=user)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['email'] = user.email
            
            flash('Login successful! Welcome back to NewstartAgri.', 'success')
            
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid email or password. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash('Passwords do not match. Please try again.', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please use a different email or login.', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken. Please choose a different username.', 'error')
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        user = User(username=username, email=email, password=hashed_password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Welcome to NewstartAgri. Please login to continue.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

# User Routes
@app.route('/user/dashboard')
def user_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).limit(5).all()
    total_orders = Order.query.filter_by(user_id=user.id).count()
    
    return render_template('user/dashboard.html', user=user, orders=orders, total_orders=total_orders)

@app.route('/user/orders')
def user_orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.created_at.desc()).all()
    return render_template('user/orders.html', orders=orders)

@app.route('/user/profile', methods=['GET', 'POST'])
def user_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.username = request.form['username']
        user.email = request.form['email']
        user.phone = request.form['phone']
        user.address = request.form['address']
        
        if request.form['password']:
            user.password = generate_password_hash(request.form['password'])
        
        db.session.commit()
        session['username'] = user.username
        session['email'] = user.email
        
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('user_profile'))
    
    return render_template('user/profile.html', user=user)

# Admin Routes
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_revenue = db.session.query(db.func.sum(Order.total_amount)).scalar() or 0
    
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    low_stock_products = Product.query.filter(Product.stock < 10).limit(5).all()
    
    return render_template('admin/dashboard.html', 
                         total_users=total_users,
                         total_products=total_products,
                         total_orders=total_orders,
                         total_revenue=total_revenue,
                         recent_orders=recent_orders,
                         low_stock_products=low_stock_products)

@app.route('/admin/products')
def admin_products():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    products = Product.query.all()
    return render_template('admin/products.html', products=products)

@app.route('/admin/add_product', methods=['GET', 'POST'])
@app.route('/admin/edit_product/<int:id>', methods=['GET', 'POST'])
def add_product(id=None):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    product = None
    if id:
        product = Product.query.get_or_404(id)
    
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        original_price = float(request.form['original_price']) if request.form['original_price'] else None
        category = request.form['category']
        stock = int(request.form['stock'])
        featured = 'featured' in request.form
        image_url = request.form['image_url']
        
        if product:
            # Edit existing product
            product.name = name
            product.description = description
            product.price = price
            product.original_price = original_price
            product.category = category
            product.stock = stock
            product.featured = featured
            if image_url:
                product.image_url = image_url
        else:
            # Add new product
            product = Product(
                name=name, 
                description=description, 
                price=price,
                original_price=original_price,
                category=category, 
                stock=stock,
                featured=featured,
                image_url=image_url
            )
            db.session.add(product)
        
        db.session.commit()
        
        flash('Product saved successfully!', 'success')
        return redirect(url_for('admin_products'))
    
    categories = ['Vegetables', 'Fruits', 'Grains', 'Dairy', 'Meat', 'Herbs', 'Organic', 'Seasonal']
    return render_template('admin/add_product.html', product=product, categories=categories)

@app.route('/admin/delete_product/<int:id>')
def delete_product(id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/users')
def admin_users():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/orders')
def admin_orders():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    orders = Order.query.all()
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/update_order_status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    order = Order.query.get_or_404(order_id)
    order.status = request.form['status']
    db.session.commit()
    
    flash('Order status updated successfully!', 'success')
    return redirect(url_for('admin_orders'))

@app.route('/admin/blogs')
def admin_blogs():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    blogs = Blog.query.all()
    return render_template('admin/blogs.html', blogs=blogs)

@app.route('/admin/add_blog', methods=['GET', 'POST'])
@app.route('/admin/edit_blog/<int:id>', methods=['GET', 'POST'])
def add_blog(id=None):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    blog = None
    if id:
        blog = Blog.query.get_or_404(id)
    
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        excerpt = request.form['excerpt']
        category = request.form['category']
        image_url = request.form['image_url']
        author = request.form['author']
        
        if blog:
            blog.title = title
            blog.content = content
            blog.excerpt = excerpt
            blog.category = category
            blog.author = author
            if image_url:
                blog.image_url = image_url
        else:
            blog = Blog(
                title=title,
                content=content,
                excerpt=excerpt,
                category=category,
                image_url=image_url,
                author=author
            )
            db.session.add(blog)
        
        db.session.commit()
        flash('Blog saved successfully!', 'success')
        return redirect(url_for('admin_blogs'))
    
    categories = ['Farming Tips', 'Organic Farming', 'Seasonal Guide', 'Product News', 'Health Benefits']
    return render_template('admin/add_blog.html', blog=blog, categories=categories)

@app.route('/admin/delete_blog/<int:id>')
def delete_blog(id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    blog = Blog.query.get_or_404(id)
    db.session.delete(blog)
    db.session.commit()
    
    flash('Blog deleted successfully!', 'success')
    return redirect(url_for('admin_blogs'))

@app.route('/admin/contacts')
def admin_contacts():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    contacts = Contact.query.order_by(Contact.created_at.desc()).all()
    return render_template('admin/contacts.html', contacts=contacts)

@app.route('/admin/update_contact_status/<int:contact_id>', methods=['POST'])
def update_contact_status(contact_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    contact = Contact.query.get_or_404(contact_id)
    contact.status = request.form['status']
    db.session.commit()
    
    flash('Contact status updated successfully!', 'success')
    return redirect(url_for('admin_contacts'))

# Initialize database and create sample data
def create_tables():
    with app.app_context():
        db.create_all()
        
        # Create admin user if not exists
        admin = User.query.filter_by(email='admin@newstartagri.com').first()
        if not admin:
            hashed_password = generate_password_hash('admin123')
            admin = User(username='admin', email='admin@newstartagri.com', 
                        password=hashed_password, role='admin')
            db.session.add(admin)
        
        # Create sample products if none exist
        if Product.query.count() == 0:
            sample_products = [
                Product(
                    name='Organic Tomatoes',
                    description='Fresh organic tomatoes grown without pesticides. Rich in vitamins and antioxidants.',
                    price=100,
                    original_price=200,
                    category='Vegetables',
                    image_url='https://picsum.photos/400/300?random=1',
                    stock=50,
                    featured=True
                ),
                Product(
                    name='Fresh Strawberries',
                    description='Sweet and juicy strawberries, perfect for desserts and smoothies.',
                    price=400,
                    original_price=500,
                    category='Fruits',
                    image_url='https://picsum.photos/400/300?random=2',
                    stock=30,
                    featured=True
                ),
                Product(
                    name='Organic Brown Rice',
                    description='High-quality organic brown rice, rich in fiber and nutrients.',
                    price=300,
                    category='Grains',
                    image_url='https://picsum.photos/400/300?random=3',
                    stock=100,
                    featured=True
                ),
                Product(
                    name='Fresh Milk',
                    description='Farm-fresh milk from grass-fed cows. Pasteurized and homogenized.',
                    price=120,
                    category='Dairy',
                    image_url='https://picsum.photos/400/300?random=4',
                    stock=25,
                    featured=True
                ),
                Product(
                    name='Organic Carrots',
                    description='Sweet and crunchy organic carrots, packed with beta-carotene.',
                    price=140,
                    category='Vegetables',
                    image_url='https://picsum.photos/400/300?random=5',
                    stock=75,
                    featured=False
                ),
                Product(
                    name='Avocados',
                    description='Creamy, nutrient-rich avocados perfect for salads and toast.',
                    price=350,
                    category='Fruits',
                    image_url='https://picsum.photos/400/300?random=6',
                    stock=20,
                    featured=False
                )
            ]
            db.session.add_all(sample_products)
        
        # Create sample blogs if none exist
        if Blog.query.count() == 0:
            sample_blogs = [
                Blog(
                    title='The Benefits of Organic Farming',
                    excerpt='Discover how organic farming practices benefit both your health and the environment.',
                    content='''<p>Organic farming is a method of crop and livestock production that involves much more than choosing not to use pesticides, fertilizers, genetically modified organisms, antibiotics, and growth hormones.</p>
                    
                    <h3>Health Benefits</h3>
                    <p>Organic produce contains fewer pesticides. Chemicals such as synthetic fungicides, herbicides, and insecticides are widely used in conventional agriculture and residues remain on the food we eat.</p>
                    
                    <h3>Environmental Benefits</h3>
                    <p>Organic farming practices reduce pollution, conserve water, reduce soil erosion, increase soil fertility, and use less energy. Farming without synthetic pesticides is also better for nearby birds and animals as well as people who live close to farms.</p>
                    
                    <h3>Better Taste</h3>
                    <p>Many people believe that organic food tastes better. The better taste is due to the well-balanced and nourished soil in which organic food is grown.</p>''',
                    category='Organic Farming',
                    image_url='https://picsum.photos/400/250?random=101',
                    author='Dr. Sarah Johnson'
                ),
                Blog(
                    title='Seasonal Vegetables for Winter',
                    excerpt='Learn which vegetables thrive in winter and how to incorporate them into your diet.',
                    content='''<p>Winter brings a unique set of vegetables that are not only delicious but also packed with nutrients to help you stay healthy during the colder months.</p>
                    
                    <h3>Winter Vegetable Guide</h3>
                    <ul>
                        <li><strong>Kale:</strong> Rich in vitamins A, K, and C</li>
                        <li><strong>Brussels Sprouts:</strong> High in fiber and antioxidants</li>
                        <li><strong>Winter Squash:</strong> Great source of vitamin A</li>
                        <li><strong>Carrots:</strong> Packed with beta-carotene</li>
                        <li><strong>Beets:</strong> Excellent for blood health</li>
                    </ul>
                    
                    <h3>Cooking Tips</h3>
                    <p>Roasting winter vegetables brings out their natural sweetness. Try tossing them with olive oil and herbs before roasting at 400°F for 20-30 minutes.</p>''',
                    category='Seasonal Guide',
                    image_url='https://picsum.photos/400/250?random=102',
                    author='Chef Michael Brown'
                ),
                Blog(
                    title='5 Tips for Starting Your Home Garden',
                    excerpt='Beginner-friendly guide to starting your own vegetable garden at home.',
                    content='''<p>Starting a home garden can be rewarding and provide you with fresh, organic vegetables right from your backyard.</p>
                    
                    <h3>1. Choose the Right Location</h3>
                    <p>Most vegetables need 6-8 hours of direct sunlight per day. Observe your yard throughout the day to find the sunniest spots.</p>
                    
                    <h3>2. Start with Good Soil</h3>
                    <p>Invest in quality soil enriched with compost. Healthy soil means healthy plants.</p>
                    
                    <h3>3. Select Easy-to-Grow Vegetables</h3>
                    <p>Begin with tomatoes, lettuce, radishes, and herbs. These are forgiving for beginners.</p>
                    
                    <h3>4. Water Properly</h3>
                    <p>Water deeply but less frequently to encourage strong root growth.</p>
                    
                    <h3>5. Be Patient</h3>
                    <p>Gardening takes time. Don't get discouraged by initial challenges.</p>''',
                    category='Farming Tips',
                    image_url='https://picsum.photos/400/250?random=103',
                    author='NewstartAgri Team'
                )
            ]
            db.session.add_all(sample_blogs)
        
        db.session.commit()

if __name__ == '__main__':
    create_tables()
    app.run(debug=True)