

# Step 1: Import necessary libraries and modules
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

# Step 2: Import forms and models
from forms import RegisterForm, LoginForm
from models import db, User, Student

import os

# Step 3: Initialize Flask app with instance-relative config
app = Flask(__name__, instance_relative_config=True)

# Step 4: Debug logs for development (Optional)
current_working_directory = os.getcwd()
static_folder_path = app.static_folder
print(f"DEBUG: Current working directory (os.getcwd()): {current_working_directory}")
print(f"DEBUG: Flask static folder (app.static_folder): {static_folder_path}")
print(f"DEBUG: Does static folder exist at app.static_folder? {os.path.isdir(static_folder_path)}")

css_file_path = os.path.join(static_folder_path, 'css', 'style.css')
image_file_path = os.path.join(static_folder_path, 'images', 'batman-logo.png')
print(f"DEBUG: Expected style.css path: {css_file_path}")
print(f"DEBUG: Does style.css exist at expected path? {os.path.exists(css_file_path)}")
print(f"DEBUG: Expected batman-logo.png path: {image_file_path}")
print(f"DEBUG: Does batman-logo.png exist at expected path? {os.path.exists(image_file_path)}")

# Step 5: Configuration settings for secret key and database URI
app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Step 6: Initialize database and login manager
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login' # redirect to login if unauthorized

# Step 7: User loader function required by Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Step 8: Define app routes

# Home route
@app.route('/')
def home():
 return render_template('home.html')
# About page
@app.route('/about')
def about():
    return render_template('about.html')

# Contact page
@app.route('/contact')
def contact():
    return render_template('contact.html')

# Register new user
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user: 
                    flash("Email already registered.") 
                    return redirect(url_for('register'))
        hashed_pw = generate_password_hash(form.password.data)
        user = User(email=form.email.data, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful!")
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)


# Login existing user
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))
        else:
            flash("Invalid email or password.")
    return render_template('login.html', form=form)

# Logout user
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))

# Display all students
@app.route('/students')
@login_required
def students():
    student_list = Student.query.all()
    return render_template('students.html', students=student_list)

# Add new student
@app.route('/add-student', methods=['POST'])
@login_required
def add_student():
    name = request.form['name']
    email = request.form['email']
    student = Student(full_name=name, email=email)
    db.session.add(student)
    db.session.commit()
    return redirect(url_for('students'))

# Delete a student
@app.route('/delete-student/<int:id>')
@login_required
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    return redirect(url_for('students'))

# Step 10: 404 Error Handler
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# Step 9: Run the application and create the database if not yet created
if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=True)


from flask import (
    Flask, render_template, redirect, url_for,
    request, flash
)

from flask_login import (
    LoginManager, login_user, login_required,
    logout_user, current_user
)

# ADMIN ONLY

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image, UnidentifiedImageError

from forms import RegisterForm, LoginForm
from models import db, User, Student

import os

# Step 1: Initialize Flask application
app = Flask(__name__, instance_relative_config=True)

# Step 2: Configuration
os.makedirs(app.instance_path, exist_ok=True)

app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = (
    'sqlite:///' + os.path.join(app.instance_path, 'app.db')
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(
    app.static_folder, 'uploads'
)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}
ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png'}

# Step 3: Initialize database
db.init_app(app)

# Step 4: Initialize Login Manager
login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Step 5: File Validation
def allowed_file(filename):
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Step 6: Home Routes
@app.route('/')
def home():
    return render_template('home.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


# Step 7: Registration
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()

    if form.validate_on_submit():
        print("Form submitted!")
        existing_user = User.query.filter_by(
            email=form.email.data
        ).first()
    
        if existing_user:
            flash("Email already registered.")
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(form.password.data)

        user = User(
            email=form.email.data,
            password=hashed_pw,
            role='viewer'
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration successful!")
        return redirect(url_for('login'))
    else:
            print("Validation failed.")

    return render_template('register.html', form=form)


# Step 8: Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(
            email=form.email.data
        ).first()

        if user and check_password_hash(
            user.password, form.password.data
        ):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))

        flash("Invalid email or password.")

    return render_template('login.html', form=form)


# Step 9: Logout
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))


# Step 10: Student List
@app.route('/students')
@login_required
def students():
    student_list = Student.query.order_by(
        Student.full_name
    ).all()

    return render_template(
        'students.html',
        students=student_list
    )


# Step 11: Add Student - Admin Only
@app.route('/add-student', methods=['POST'])
@login_required
def add_student():
    if current_user.role != 'admin':
        flash("Permission denied. Admin access required.")
        return redirect(url_for('students'))

    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()

    if not name or not email:
        flash("Please complete all student fields.")
        return redirect(url_for('students'))

    existing_student = Student.query.filter_by(
        email=email
    ).first()

    if existing_student:
        flash("Student email already exists.")
        return redirect(url_for('students'))

    student = Student(
        full_name=name,
        email=email
    )

    db.session.add(student)
    db.session.commit()
    flash("Student added successfully!")
    return redirect(url_for('students'))


# Step 12: Delete Student - Admin Only
@app.route('/delete-student/<int:id>', methods=['POST'])
@login_required
def delete_student(id):
    if current_user.role != 'admin':
        flash("Permission denied. Admin access required.")
        return redirect(url_for('students'))

    student = db.session.get(Student, id)

    if student is None:
        flash("Student not found.")
        return redirect(url_for('students'))

    db.session.delete(student)
    db.session.commit()
    flash("Student deleted successfully!")
    return redirect(url_for('students'))


# Step 13: Profile Management and Image Upload
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        display_name = request.form.get(
            'display_name', ''
        ).strip()

        if not display_name:
            flash("Display name cannot be empty.")
            return redirect(url_for('profile'))

        current_user.display_name = display_name
        uploaded_file = request.files.get('profile_image')

        if uploaded_file and uploaded_file.filename:
            filename = secure_filename(uploaded_file.filename)

            if not filename or not allowed_file(filename):
                flash("Only JPG, JPEG, and PNG files are allowed.")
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
                    'PNG': ('png',)
                }

                extension = filename.rsplit('.', 1)[1].lower()

                if (
                    image_format not in valid_formats
                    or extension not in valid_formats[image_format]
                ):
                    flash("Image content does not match its file extension.")
                    return redirect(url_for('profile'))

                uploaded_file.stream.seek(0)

                new_filename = (
                    f"user_{current_user.id}.{extension}"
                )

                save_path = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    new_filename
                )
                uploaded_file.save(save_path)
                current_user.image_filename = new_filename
            except (UnidentifiedImageError, OSError):
                flash("The uploaded file is not a valid image.")
                return redirect(url_for('profile'))

        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for('profile'))

    return render_template('profile.html')


# Step 14: 404 Error Handler
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


# Step 15: Database Creation and Migration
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
                    "ADD COLUMN role VARCHAR(20) DEFAULT 'viewer' "
                    "NOT NULL"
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


# Step 16: Run Application
if __name__ == '__main__':
    initialize_database()
    app.run(debug=True)
