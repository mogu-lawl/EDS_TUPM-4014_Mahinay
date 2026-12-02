from functools import wraps
import os

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from PIL import Image, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from forms import LoginForm, RegisterForm
from models import Student, User, db

app = Flask(__name__, instance_relative_config=True)

os.makedirs(app.instance_path, exist_ok=True)

app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = (
    'sqlite:///' + os.path.join(app.instance_path, 'app.db')
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}
ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png'}

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def allowed_file(filename):
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def is_admin():
    return (
        current_user.is_authenticated
        and getattr(current_user, 'role', 'viewer') == 'admin'
    )


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not is_admin():
            flash("Permission denied. Admin access required.")
            return redirect(url_for('students'))
        return f(*args, **kwargs)

    return decorated_function


@app.route('/')
def home():
    return render_template('home.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash("Email already registered.")
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(form.password.data)
        user = User(
            email=form.email.data,
            password=hashed_pw,
            role='viewer',
        )
        db.session.add(user)
        db.session.commit()

        flash("Registration successful!")
        return redirect(url_for('login'))

    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))

        flash("Invalid email or password.")

    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))


@app.route('/students')
@login_required
def students():
    student_list = Student.query.order_by(Student.full_name).all()
    return render_template('students.html', students=student_list)


@app.route('/add-student', methods=['POST'])
@admin_required
def add_student():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()

    if not name or not email:
        flash("Please complete all student fields.")
        return redirect(url_for('students'))

    existing_student = Student.query.filter_by(email=email).first()
    if existing_student:
        flash("Student email already exists.")
        return redirect(url_for('students'))

    student = Student(full_name=name, email=email)
    db.session.add(student)
    db.session.commit()
    flash("Student added successfully!")
    return redirect(url_for('students'))


@app.route('/delete-student/<int:id>', methods=['POST'])
@admin_required
def delete_student(id):
    student = db.session.get(Student, id)
    if student is None:
        flash("Student not found.")
        return redirect(url_for('students'))

    db.session.delete(student)
    db.session.commit()
    flash("Student deleted successfully!")
    return redirect(url_for('students'))


@app.route('/admin')
@admin_required
def admin_dashboard():
    users = User.query.order_by(User.id).all()
    return render_template('admin.html', users=users)


@app.route('/admin/toggle-role/<int:user_id>', methods=['POST'])
@admin_required
def toggle_user_role(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        flash("User not found.")
        return redirect(url_for('admin_dashboard'))

    if user.id == current_user.id:
        flash("You cannot change your own role.")
        return redirect(url_for('admin_dashboard'))

    user.role = 'viewer' if user.role == 'admin' else 'admin'
    db.session.commit()
    flash(f"Updated {user.email} to '{user.role}'.")
    return redirect(url_for('admin_dashboard'))


@app.route('/profile', methods=['GET', 'POST'])
@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def profile():
    user = db.session.get(User, current_user.id)

    if request.method == 'POST':
        display_name = request.form.get('display_name', '').strip()
        if not display_name:
            flash("Display name cannot be empty.")
            return redirect(url_for('profile'))

        user.display_name = display_name
        uploaded_file = request.files.get('profile_image')

        if uploaded_file and uploaded_file.filename:
            safe_name = secure_filename(uploaded_file.filename)
            if not safe_name or not allowed_file(safe_name):
                flash("Only .jpg, .jpeg, and .png files are allowed.")
                return redirect(url_for('profile'))

            if uploaded_file.mimetype not in ALLOWED_MIME_TYPES:
                flash("Invalid image MIME type.")
                return redirect(url_for('profile'))

            try:
                uploaded_file.stream.seek(0)
                image = Image.open(uploaded_file.stream)
                image_format = image.format
                image.verify()

                valid_formats = {
                    'JPEG': ('jpg', 'jpeg'),
                    'PNG': ('png',),
                }
                extension = safe_name.rsplit('.', 1)[1].lower()

                if (
                    image_format not in valid_formats
                    or extension not in valid_formats[image_format]
                ):
                    flash("Image content does not match its file extension.")
                    return redirect(url_for('profile'))

                uploaded_file.stream.seek(0)
                stored_filename = secure_filename(
                    f"user_{user.id}_{safe_name}"
                )
                save_path = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    stored_filename,
                )
                uploaded_file.save(save_path)
                user.image_filename = stored_filename
            except (UnidentifiedImageError, OSError):
                flash("The uploaded file is not a valid image.")
                return redirect(url_for('profile'))

        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for('profile'))

    return render_template('profile.html', user=user)


@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


def initialize_database():
    with app.app_context():
        db.create_all()
        table_name = User.__tablename__
        columns = [
            row[1]
            for row in db.session.execute(
                db.text(f"PRAGMA table_info('{table_name}')")
            ).fetchall()
        ]
        if 'role' not in columns:
            db.session.execute(
                db.text(
                    f"ALTER TABLE {table_name} "
                    "ADD COLUMN role VARCHAR(20) DEFAULT 'viewer' NOT NULL"
                )
            )
        if 'display_name' not in columns:
            db.session.execute(
                db.text(
                    f"ALTER TABLE {table_name} "
                    "ADD COLUMN display_name VARCHAR(150)"
                )
            )
        if 'image_filename' not in columns:
            db.session.execute(
                db.text(
                    f"ALTER TABLE {table_name} "
                    "ADD COLUMN image_filename VARCHAR(255)"
                )
            )
        db.session.commit()


if __name__ == '__main__':
    initialize_database()
    app.run(debug=True)