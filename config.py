import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Detect Vercel Serverless environment
IS_VERCEL = os.environ.get('VERCEL') == '1' or os.environ.get('VERCEL_ENV') is not None

if IS_VERCEL:
    DATABASE_PATH = '/tmp/internship_system.db'
    UPLOAD_FOLDER = '/tmp/uploads/resumes'
else:
    DATABASE_PATH = os.path.join(BASE_DIR, 'internship_system.db')
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads', 'resumes')

MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}
SECRET_KEY = os.environ.get('SECRET_KEY', 'college-internship-secret-key-super-secure')

# Ensure upload directory exists safely
try:
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
except Exception:
    pass
