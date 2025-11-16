
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-me-to-a-secure-random-value'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///instance/imperial.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- Models ---
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(120))
    role = db.Column(db.String(20), default='client')  # 'admin', 'employee', 'client'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    company_name = db.Column(db.String(200))
    phone = db.Column(db.String(40))

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    position = db.Column(db.String(120))

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(40), default='new')  # new, in-progress, review, completed
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    assigned_to = db.Column(db.Integer, db.ForeignKey('employee.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=True)
    date = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    status = db.Column(db.String(40), default='pending')  # pending, confirmed, cancelled

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=True)
    amount = db.Column(db.Float)
    currency = db.Column(db.String(8), default='NGN')
    paid_at = db.Column(db.DateTime, default=datetime.utcnow)

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'))
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    rating = db.Column(db.Integer)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class BlogPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(250))
    slug = db.Column(db.String(250), unique=True)
    content = db.Column(db.Text)
    published = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class PortfolioItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    image = db.Column(db.String(500))

# --- Login loader ---
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---
@app.route('/')
def index():
    posts = BlogPost.query.filter_by(published=True).order_by(BlogPost.created_at.desc()).limit(3).all()
    portfolio = PortfolioItem.query.order_by(PortfolioItem.id.desc()).limit(6).all()
    return render_template('index.html', posts=posts, portfolio=portfolio)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form.get('role', 'client')
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'warning')
            return redirect(url_for('register'))
        user = User(email=email, name=name, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        # create profile rows for client/employee
        if role == 'client':
            client = Client(user_id=user.id, company_name=request.form.get('company',''), phone=request.form.get('phone',''))
            db.session.add(client)
        elif role == 'employee':
            employee = Employee(user_id=user.id, position=request.form.get('position','Staff'))
            db.session.add(employee)
        db.session.commit()
        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully.', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        clients = Client.query.all()
        employees = Employee.query.all()
        projects = Project.query.order_by(Project.created_at.desc()).all()
        bookings = Booking.query.order_by(Booking.date.desc()).all()
        return render_template('dashboard_admin.html', clients=clients, employees=employees, projects=projects, bookings=bookings)
    elif current_user.role == 'employee':
        emp = Employee.query.filter_by(user_id=current_user.id).first()
        projects = Project.query.filter_by(assigned_to=emp.id).all() if emp else []
        return render_template('dashboard_employee.html', projects=projects)
    else:
        client = Client.query.filter_by(user_id=current_user.id).first()
        projects = Project.query.filter_by(client_id=client.id).all() if client else []
        return render_template('dashboard_client.html', projects=projects)

# --- Project CRUD (simplified) ---
@app.route('/projects')
@login_required
def projects():
    if current_user.role == 'admin':
        projects = Project.query.all()
    elif current_user.role == 'employee':
        emp = Employee.query.filter_by(user_id=current_user.id).first()
        projects = Project.query.filter_by(assigned_to=emp.id).all() if emp else []
    else:
        client = Client.query.filter_by(user_id=current_user.id).first()
        projects = Project.query.filter_by(client_id=client.id).all() if client else []
    return render_template('projects.html', projects=projects)

@app.route('/project/new', methods=['GET','POST'])
@login_required
def project_new():
    if current_user.role not in ['admin','employee']:
        flash('Unauthorized', 'danger'); return redirect(url_for('projects'))
    if request.method == 'POST':
        title = request.form['title']
        desc = request.form.get('description','')
        client_id = request.form.get('client_id')
        assigned_to = request.form.get('assigned_to') or None
        p = Project(title=title, description=desc, client_id=client_id or None, assigned_to=assigned_to)
        db.session.add(p); db.session.commit()
        flash('Project created', 'success'); return redirect(url_for('projects'))
    clients = Client.query.all(); employees = Employee.query.all()
    return render_template('project_form.html', clients=clients, employees=employees)

@app.route('/project/<int:pid>')
@login_required
def project_detail(pid):
    p = Project.query.get_or_404(pid)
    feedbacks = Feedback.query.filter_by(project_id=pid).all()
    return render_template('project_detail.html', p=p, feedbacks=feedbacks)

@app.route('/project/<int:pid>/feedback', methods=['POST'])
@login_required
def project_feedback(pid):
    p = Project.query.get_or_404(pid)
    client = Client.query.filter_by(user_id=current_user.id).first()
    if not client:
        flash('Only clients can leave feedback', 'warning'); return redirect(url_for('project_detail', pid=pid))
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment','')
    fb = Feedback(project_id=pid, client_id=client.id, rating=rating, comment=comment)
    db.session.add(fb); db.session.commit()
    flash('Feedback submitted', 'success')
    return redirect(url_for('project_detail', pid=pid))

# --- Bookings ---
@app.route('/bookings')
@login_required
def bookings_view():
    if current_user.role == 'admin':
        bookings = Booking.query.order_by(Booking.date.desc()).all()
    else:
        client = Client.query.filter_by(user_id=current_user.id).first()
        bookings = Booking.query.filter_by(client_id=client.id).all() if client else []
    return render_template('bookings.html', bookings=bookings)

@app.route('/booking/new', methods=['GET','POST'])
@login_required
def booking_new():
    client = Client.query.filter_by(user_id=current_user.id).first()
    if request.method == 'POST':
        date = request.form.get('date')
        notes = request.form.get('notes','')
        b = Booking(client_id=client.id if client else None, date=datetime.fromisoformat(date) if date else None, notes=notes)
        db.session.add(b); db.session.commit()
        flash('Booking created', 'success'); return redirect(url_for('bookings_view'))
    return render_template('booking_form.html')

# --- Payments (simple records) ---
@app.route('/payments')
@login_required
def payments_view():
    if current_user.role == 'admin':
        payments = Payment.query.order_by(Payment.paid_at.desc()).all()
    else:
        client = Client.query.filter_by(user_id=current_user.id).first()
        payments = Payment.query.filter_by(client_id=client.id).all() if client else []
    return render_template('payments.html', payments=payments)

@app.route('/payment/new', methods=['POST'])
@login_required
def payment_new():
    client = Client.query.filter_by(user_id=current_user.id).first()
    amount = float(request.form.get('amount', 0))
    p = Payment(client_id=client.id if client else None, amount=amount)
    db.session.add(p); db.session.commit()
    flash('Payment recorded (simulated)', 'success')
    return redirect(url_for('payments_view'))

# --- Blog & Portfolio ---
@app.route('/blog')
def blog_list():
    posts = BlogPost.query.filter_by(published=True).order_by(BlogPost.created_at.desc()).all()
    return render_template('blog_list.html', posts=posts)

@app.route('/portfolio')
def portfolio_list():
    items = PortfolioItem.query.order_by(PortfolioItem.id.desc()).all()
    return render_template('portfolio.html', items=items)

# --- Admin simple APIs ---
@app.route('/api/stats')
@login_required
def api_stats():
    if current_user.role != 'admin': return jsonify({'error':'unauthorized'}), 403
    data = {
        'clients': Client.query.count(),
        'employees': Employee.query.count(),
        'projects': Project.query.count(),
        'bookings': Booking.query.count()
    }
    return jsonify(data)

# --- Utility route to init DB (run once) ---
@app.route('/init-db')
def init_db():
    db.create_all()
    # create an admin user if none exists
    if not User.query.filter_by(role='admin').first():
        admin = User(email='admin@imperial.local', name='Admin', role='admin')
        admin.set_password('adminpass')
        db.session.add(admin); db.session.commit()
    return 'DB initialized and admin created (email=admin@imperial.local, password=adminpass)'

if __name__ == '__main__':
    app.run(debug=True)
