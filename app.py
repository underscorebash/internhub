import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

import config
from database import get_db_connection, init_db

# Explicit absolute paths for templates and static folders to fix Vercel deployment pathing
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')

app = Flask(__name__, 
            static_folder=STATIC_DIR, 
            template_folder=TEMPLATE_DIR, 
            static_url_path='/static')

app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['UPLOAD_FOLDER'] = config.UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH

# Initialize database schema on startup
try:
    init_db()
except Exception as e:
    print(f"Startup DB init error: {e}")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS

# --- Decorators for Auth & Role Control ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('login'))
            if session.get('role') not in allowed_roles:
                flash('Access denied. You do not have permission to view this page.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Helper to get current logged in user details
def get_current_user():
    if 'user_id' not in session:
        return None
    try:
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
        conn.close()
        return user
    except Exception:
        return None

# Context processor for templates
@app.context_processor
def inject_user():
    return dict(current_user=get_current_user(), user_role=session.get('role'))

# Explicit route for serving static files if reverse proxy bypasses default handler
@app.route('/static/<path:filename>')
def custom_static(filename):
    return send_from_directory(STATIC_DIR, filename)

# --- Public Routes ---
@app.route('/')
def index():
    conn = get_db_connection()
    
    # Query metrics
    active_jobs = conn.execute("SELECT COUNT(*) FROM internships WHERE status = 'active'").fetchone()[0]
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_companies = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    total_placements = conn.execute("SELECT COUNT(*) FROM applications WHERE status = 'accepted'").fetchone()[0]

    # Search & Filter Query Params
    search = request.args.get('search', '').strip()
    job_type = request.args.get('type', '').strip()
    location = request.args.get('location', '').strip()

    sql = '''
        SELECT i.*, c.company_name, c.industry, c.location as company_loc 
        FROM internships i
        JOIN companies c ON i.company_id = c.id
        WHERE i.status = 'active'
    '''
    params = []

    if search:
        sql += " AND (i.title LIKE ? OR i.description LIKE ? OR c.company_name LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
    if job_type:
        sql += " AND i.type = ?"
        params.append(job_type)
    if location:
        sql += " AND i.location LIKE ?"
        params.append(f"%{location}%")

    sql += " ORDER BY i.created_at DESC"
    internships = conn.execute(sql, params).fetchall()

    # Get student applied internship IDs if logged in
    applied_ids = []
    if session.get('role') == 'student':
        student = conn.execute("SELECT id FROM students WHERE user_id = ?", (session['user_id'],)).fetchone()
        if student:
            apps = conn.execute("SELECT internship_id FROM applications WHERE student_id = ?", (student['id'],)).fetchall()
            applied_ids = [a['internship_id'] for a in apps]

    conn.close()
    return render_template('index.html', 
                           internships=internships,
                           active_jobs=active_jobs,
                           total_students=total_students,
                           total_companies=total_companies,
                           total_placements=total_placements,
                           applied_ids=applied_ids,
                           search=search,
                           job_type=job_type,
                           location=location)

@app.route('/internship/<int:job_id>/json')
def get_internship_json(job_id):
    conn = get_db_connection()
    job = conn.execute('''
        SELECT i.*, c.company_name, c.industry, c.website, c.description as company_desc
        FROM internships i
        JOIN companies c ON i.company_id = c.id
        WHERE i.id = ?
    ''', (job_id,)).fetchone()
    conn.close()
    if not job:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(job))

# --- Auth Routes ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect_dashboard()

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Please fill in all required fields.', 'warning')
            return render_template('login.html')

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['email'] = user['email']
            session['role'] = user['role']
            flash(f"Welcome back! Logged in as {user['role'].capitalize()}.", "success")
            return redirect_dashboard()
        else:
            flash("Invalid email or password. Please try again.", "danger")

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect_dashboard()

    if request.method == 'POST':
        role = request.form.get('role', '').lower()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if role not in ['student', 'company']:
            flash('Invalid user role selected.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'warning')
            return render_template('register.html')

        conn = get_db_connection()
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            conn.close()
            flash('An account with this email address already exists.', 'danger')
            return render_template('register.html')

        password_hash = generate_password_hash(password)
        cursor = conn.cursor()

        try:
            cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)", 
                           (email, password_hash, role))
            user_id = cursor.lastrowid

            if role == 'student':
                full_name = request.form.get('full_name', '').strip()
                department = request.form.get('department', '').strip()
                college_id = request.form.get('college_id', '').strip()
                cursor.execute('''
                    INSERT INTO students (user_id, full_name, college_id, department)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, full_name, college_id, department))
            elif role == 'company':
                company_name = request.form.get('company_name', '').strip()
                industry = request.form.get('industry', '').strip()
                location = request.form.get('location', '').strip()
                cursor.execute('''
                    INSERT INTO companies (user_id, company_name, industry, location, contact_email)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user_id, company_name, industry, location, email))

            conn.commit()
            conn.close()

            session['user_id'] = user_id
            session['email'] = email
            session['role'] = role

            flash("Registration successful! Welcome to College Placement Portal.", "success")
            return redirect_dashboard()

        except Exception as e:
            conn.rollback()
            conn.close()
            flash(f"Error during registration: {str(e)}", "danger")

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

def redirect_dashboard():
    role = session.get('role')
    if role == 'student':
        return redirect(url_for('student_dashboard'))
    elif role == 'company':
        return redirect(url_for('company_dashboard'))
    elif role == 'admin':
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('index'))


# --- Student Dashboard & Endpoints ---
@app.route('/student/dashboard')
@role_required(['student'])
def student_dashboard():
    conn = get_db_connection()
    student = conn.execute("SELECT * FROM students WHERE user_id = ?", (session['user_id'],)).fetchone()
    
    # Get student's applications
    applications = conn.execute('''
        SELECT a.*, i.title, i.location, i.stipend, i.type, i.deadline, c.company_name
        FROM applications a
        JOIN internships i ON a.internship_id = i.id
        JOIN companies c ON i.company_id = c.id
        WHERE a.student_id = ?
        ORDER BY a.applied_at DESC
    ''', (student['id'],)).fetchall()

    # Get available internships
    internships = conn.execute('''
        SELECT i.*, c.company_name, c.industry
        FROM internships i
        JOIN companies c ON i.company_id = c.id
        WHERE i.status = 'active'
        ORDER BY i.created_at DESC
    ''').fetchall()

    applied_ids = [a['internship_id'] for a in applications]

    conn.close()
    return render_template('student_dashboard.html', 
                           student=student, 
                           applications=applications, 
                           internships=internships,
                           applied_ids=applied_ids)

@app.route('/student/profile', methods=['POST'])
@role_required(['student'])
def update_student_profile():
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    college_id = request.form.get('college_id', '').strip()
    department = request.form.get('department', '').strip()
    gpa = request.form.get('gpa', 0)
    skills = request.form.get('skills', '').strip()
    bio = request.form.get('bio', '').strip()

    try:
        gpa_val = float(gpa) if gpa else None
    except ValueError:
        gpa_val = None

    conn = get_db_connection()
    conn.execute('''
        UPDATE students
        SET full_name = ?, phone = ?, college_id = ?, department = ?, gpa = ?, skills = ?, bio = ?
        WHERE user_id = ?
    ''', (full_name, phone, college_id, department, gpa_val, skills, bio, session['user_id']))
    conn.commit()
    conn.close()

    flash('Profile updated successfully!', 'success')
    return redirect(url_for('student_dashboard'))

@app.route('/student/upload-resume', methods=['POST'])
@role_required(['student'])
def upload_resume():
    if 'resume' not in request.files:
        flash('No file selected.', 'warning')
        return redirect(url_for('student_dashboard'))

    file = request.files['resume']
    if file.filename == '':
        flash('No file selected.', 'warning')
        return redirect(url_for('student_dashboard'))

    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"resume_user_{session['user_id']}.{ext}"
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        conn = get_db_connection()
        conn.execute("UPDATE students SET resume_filename = ? WHERE user_id = ?", (filename, session['user_id']))
        conn.commit()
        conn.close()

        flash('Resume uploaded successfully!', 'success')
    else:
        flash('Invalid file format. Allowed types: PDF, DOC, DOCX.', 'danger')

    return redirect(url_for('student_dashboard'))

@app.route('/student/apply', methods=['POST'])
@role_required(['student'])
def apply_internship():
    internship_id = request.form.get('internship_id')
    cover_letter = request.form.get('cover_letter', '').strip()

    if not internship_id:
        flash('Invalid internship selection.', 'danger')
        return redirect(url_for('student_dashboard'))

    conn = get_db_connection()
    student = conn.execute("SELECT * FROM students WHERE user_id = ?", (session['user_id'],)).fetchone()
    
    if not student:
        conn.close()
        flash('Student profile not found.', 'danger')
        return redirect(url_for('student_dashboard'))

    # Check if student uploaded resume
    if not student['resume_filename']:
        conn.close()
        flash('Please upload your resume before applying for internships.', 'warning')
        return redirect(url_for('student_dashboard'))

    # Check if already applied
    existing = conn.execute('''
        SELECT id FROM applications WHERE internship_id = ? AND student_id = ?
    ''', (internship_id, student['id'])).fetchone()

    if existing:
        conn.close()
        flash('You have already applied for this internship.', 'info')
        return redirect(url_for('student_dashboard'))

    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO applications (internship_id, student_id, cover_letter, status)
        VALUES (?, ?, ?, 'pending')
    ''', (internship_id, student['id'], cover_letter))
    conn.commit()
    conn.close()

    flash('Application submitted successfully! Track status in your dashboard.', 'success')
    return redirect(url_for('student_dashboard'))


# --- Company Dashboard & Endpoints ---
@app.route('/company/dashboard')
@role_required(['company'])
def company_dashboard():
    conn = get_db_connection()
    company = conn.execute("SELECT * FROM companies WHERE user_id = ?", (session['user_id'],)).fetchone()

    if not company:
        conn.close()
        flash('Company profile error.', 'danger')
        return redirect(url_for('index'))

    # Internships posted by company
    internships = conn.execute('''
        SELECT i.*, 
               (SELECT COUNT(*) FROM applications a WHERE a.internship_id = i.id) as applicant_count
        FROM internships i
        WHERE i.company_id = ?
        ORDER BY i.created_at DESC
    ''', (company['id'],)).fetchall()

    # Applicants for company's internships
    applicants = conn.execute('''
        SELECT a.*, s.full_name, s.department, s.gpa, s.skills, s.resume_filename, s.phone, u.email as student_email,
               i.title as job_title
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN users u ON s.user_id = u.id
        JOIN internships i ON a.internship_id = i.id
        WHERE i.company_id = ?
        ORDER BY a.applied_at DESC
    ''', (company['id'],)).fetchall()

    conn.close()
    return render_template('company_dashboard.html', 
                           company=company, 
                           internships=internships, 
                           applicants=applicants)

@app.route('/company/profile', methods=['POST'])
@role_required(['company'])
def update_company_profile():
    company_name = request.form.get('company_name', '').strip()
    industry = request.form.get('industry', '').strip()
    website = request.form.get('website', '').strip()
    location = request.form.get('location', '').strip()
    contact_email = request.form.get('contact_email', '').strip()
    description = request.form.get('description', '').strip()

    conn = get_db_connection()
    conn.execute('''
        UPDATE companies
        SET company_name = ?, industry = ?, website = ?, location = ?, contact_email = ?, description = ?
        WHERE user_id = ?
    ''', (company_name, industry, website, location, contact_email, description, session['user_id']))
    conn.commit()
    conn.close()

    flash('Company profile updated!', 'success')
    return redirect(url_for('company_dashboard'))

@app.route('/company/internship/create', methods=['POST'])
@role_required(['company'])
def create_internship():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    requirements = request.form.get('requirements', '').strip()
    location = request.form.get('location', '').strip()
    stipend = request.form.get('stipend', '').strip()
    job_type = request.form.get('type', 'Full-time')
    deadline = request.form.get('deadline', '')

    if not title or not description or not location or not stipend or not deadline:
        flash('Please fill in all mandatory fields.', 'warning')
        return redirect(url_for('company_dashboard'))

    conn = get_db_connection()
    company = conn.execute("SELECT id FROM companies WHERE user_id = ?", (session['user_id'],)).fetchone()
    
    conn.execute('''
        INSERT INTO internships (company_id, title, description, requirements, location, stipend, type, deadline, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')
    ''', (company['id'], title, description, requirements, location, stipend, job_type, deadline))
    conn.commit()
    conn.close()

    flash('New internship listing posted successfully!', 'success')
    return redirect(url_for('company_dashboard'))

@app.route('/company/internship/toggle/<int:job_id>', methods=['POST'])
@role_required(['company'])
def toggle_internship(job_id):
    conn = get_db_connection()
    company = conn.execute("SELECT id FROM companies WHERE user_id = ?", (session['user_id'],)).fetchone()
    job = conn.execute("SELECT * FROM internships WHERE id = ? AND company_id = ?", (job_id, company['id'])).fetchone()

    if job:
        new_status = 'closed' if job['status'] == 'active' else 'active'
        conn.execute("UPDATE internships SET status = ? WHERE id = ?", (new_status, job_id))
        conn.commit()
        flash(f"Internship status updated to '{new_status}'.", 'success')
    conn.close()
    return redirect(url_for('company_dashboard'))

@app.route('/company/internship/delete/<int:job_id>', methods=['POST'])
@role_required(['company'])
def delete_internship(job_id):
    conn = get_db_connection()
    company = conn.execute("SELECT id FROM companies WHERE user_id = ?", (session['user_id'],)).fetchone()
    conn.execute("DELETE FROM internships WHERE id = ? AND company_id = ?", (job_id, company['id']))
    conn.commit()
    conn.close()
    flash('Internship listing deleted.', 'info')
    return redirect(url_for('company_dashboard'))

@app.route('/company/application/status', methods=['POST'])
@role_required(['company'])
def update_application_status():
    app_id = request.form.get('application_id')
    new_status = request.form.get('status')
    feedback = request.form.get('feedback', '').strip()

    if not app_id or new_status not in ['pending', 'reviewed', 'shortlisted', 'accepted', 'rejected']:
        flash('Invalid status update parameter.', 'danger')
        return redirect(url_for('company_dashboard'))

    conn = get_db_connection()
    company = conn.execute("SELECT id FROM companies WHERE user_id = ?", (session['user_id'],)).fetchone()
    
    # Ensure application belongs to an internship posted by this company
    app_item = conn.execute('''
        SELECT a.id 
        FROM applications a
        JOIN internships i ON a.internship_id = i.id
        WHERE a.id = ? AND i.company_id = ?
    ''', (app_id, company['id'])).fetchone()

    if app_item:
        conn.execute('''
            UPDATE applications
            SET status = ?, feedback = ?
            WHERE id = ?
        ''', (new_status, feedback, app_id))
        conn.commit()
        flash(f"Applicant status updated to '{new_status.capitalize()}'.", 'success')
    else:
        flash('Permission denied.', 'danger')

    conn.close()
    return redirect(url_for('company_dashboard'))


# --- Admin Dashboard & Endpoints ---
@app.route('/admin/dashboard')
@role_required(['admin'])
def admin_dashboard():
    conn = get_db_connection()
    
    # Summary Metrics
    student_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    company_count = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    job_count = conn.execute("SELECT COUNT(*) FROM internships").fetchone()[0]
    app_count = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]

    students = conn.execute('''
        SELECT s.*, u.email, u.created_at,
               (SELECT COUNT(*) FROM applications a WHERE a.student_id = s.id) as app_count
        FROM students s
        JOIN users u ON s.user_id = u.id
        ORDER BY s.id DESC
    ''').fetchall()

    companies = conn.execute('''
        SELECT c.*, u.email, u.created_at,
               (SELECT COUNT(*) FROM internships i WHERE i.company_id = c.id) as job_count
        FROM companies c
        JOIN users u ON c.user_id = u.id
        ORDER BY c.id DESC
    ''').fetchall()

    internships = conn.execute('''
        SELECT i.*, c.company_name,
               (SELECT COUNT(*) FROM applications a WHERE a.internship_id = i.id) as app_count
        FROM internships i
        JOIN companies c ON i.company_id = c.id
        ORDER BY i.created_at DESC
    ''').fetchall()

    applications = conn.execute('''
        SELECT a.*, s.full_name, c.company_name, i.title as job_title
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN internships i ON a.internship_id = i.id
        JOIN companies c ON i.company_id = c.id
        ORDER BY a.applied_at DESC
    ''').fetchall()

    conn.close()
    return render_template('admin_dashboard.html', 
                           student_count=student_count,
                           company_count=company_count,
                           job_count=job_count,
                           app_count=app_count,
                           students=students,
                           companies=companies,
                           internships=internships,
                           applications=applications)

@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@role_required(['admin'])
def admin_delete_user(user_id):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user:
        if user['role'] == 'admin':
            flash('Cannot delete admin account!', 'danger')
        else:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
            flash(f"User account ({user['email']}) deleted successfully.", 'success')
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/internship/delete/<int:job_id>', methods=['POST'])
@role_required(['admin'])
def admin_delete_internship(job_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM internships WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
    flash('Internship deleted by admin.', 'success')
    return redirect(url_for('admin_dashboard'))


# --- Resume File Downloader ---
@app.route('/download-resume/<filename>')
@login_required
def download_resume(filename):
    filename = secure_filename(filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        flash('Requested resume file does not exist.', 'danger')
        return redirect(request.referrer or url_for('index'))
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
