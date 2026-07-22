from werkzeug.security import generate_password_hash
from database import get_db_connection, init_db

def seed_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if database is already seeded
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] > 0:
        cursor.execute("DELETE FROM applications;")
        cursor.execute("DELETE FROM internships;")
        cursor.execute("DELETE FROM students;")
        cursor.execute("DELETE FROM companies;")
        cursor.execute("DELETE FROM users;")

    # 1. Add Admin User
    admin_hash = generate_password_hash('admin123')
    cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)", 
                   ('admin@college.edu', admin_hash, 'admin'))

    # 2. Add Company Users & Profiles
    comp1_hash = generate_password_hash('company123')
    cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)", 
                   ('hr@techcorp.com', comp1_hash, 'company'))
    comp1_user_id = cursor.lastrowid
    cursor.execute('''
        INSERT INTO companies (user_id, company_name, industry, website, location, description, contact_email, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (comp1_user_id, 'TechCorp Systems', 'Software & Cloud Computing', 'https://techcorp.example.com', 
          'San Francisco, CA', 'Leading innovator in cloud computing, enterprise AI software, and full-stack web applications.', 
          'hr@techcorp.com', 'approved'))
    comp1_id = cursor.lastrowid

    comp2_hash = generate_password_hash('company123')
    cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)", 
                   ('careers@finedge.com', comp2_hash, 'company'))
    comp2_user_id = cursor.lastrowid
    cursor.execute('''
        INSERT INTO companies (user_id, company_name, industry, website, location, description, contact_email, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (comp2_user_id, 'FinEdge Solutions', 'Financial Technology', 'https://finedge.example.com', 
          'New York, NY', 'Next-generation algorithmic trading, wealth management platform, and decentralized analytics.', 
          'careers@finedge.com', 'approved'))
    comp2_id = cursor.lastrowid

    # 3. Add Student Users & Profiles
    stud1_hash = generate_password_hash('student123')
    cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)", 
                   ('alex@student.edu', stud1_hash, 'student'))
    stud1_user_id = cursor.lastrowid
    cursor.execute('''
        INSERT INTO students (user_id, full_name, phone, college_id, department, gpa, skills, resume_filename, bio)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (stud1_user_id, 'Alex Johnson', '+1 (555) 234-5678', 'CS-2024-089', 'Computer Science & Engineering', 
          3.85, 'Python, JavaScript, Flask, React, SQL, Git', 'sample_resume_alex.pdf', 
          'Passionate Senior CS student interested in full-stack web engineering and API design.'))
    stud1_id = cursor.lastrowid

    stud2_hash = generate_password_hash('student123')
    cursor.execute("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)", 
                   ('maria@student.edu', stud2_hash, 'student'))
    stud2_user_id = cursor.lastrowid
    cursor.execute('''
        INSERT INTO students (user_id, full_name, phone, college_id, department, gpa, skills, resume_filename, bio)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (stud2_user_id, 'Maria Garcia', '+1 (555) 876-5432', 'DS-2024-112', 'Data Science & Analytics', 
          3.92, 'Python, Pandas, TensorFlow, SQL, Tableau, R', 'sample_resume_maria.pdf', 
          'Enthusiastic Data Science major specializing in predictive modeling and quantitative analysis.'))
    stud2_id = cursor.lastrowid

    # 4. Add Sample Internships
    cursor.execute('''
        INSERT INTO internships (company_id, title, description, requirements, location, stipend, type, deadline, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (comp1_id, 'Full-Stack Software Engineer Intern', 
          'Join TechCorp to build scalable web applications using Flask, React, and PostgreSQL. You will collaborate with senior engineers on real customer-facing products.',
          'Proficiency in Python/JS, understanding of REST APIs, basic database knowledge, strong problem-solving skills.',
          'San Francisco, CA (Hybrid)', '$4,500 / month', 'Full-time', '2026-08-30', 'active'))
    job1_id = cursor.lastrowid

    cursor.execute('''
        INSERT INTO internships (company_id, title, description, requirements, location, stipend, type, deadline, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (comp1_id, 'Cloud Infrastructure & DevOps Intern', 
          'Learn to automate infrastructure deployments, set up CI/CD pipelines, and manage Kubernetes clusters.',
          'Basic Linux command line, Docker fundamentals, interest in cloud architecture (AWS/GCP).',
          'Remote', '$4,000 / month', 'Remote', '2026-09-15', 'active'))
    job2_id = cursor.lastrowid

    cursor.execute('''
        INSERT INTO internships (company_id, title, description, requirements, location, stipend, type, deadline, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (comp2_id, 'Data Analyst & Quantitative Intern', 
          'Analyze market trends, optimize financial risk models, and present interactive visualization dashboards to leadership.',
          'Strong Python data stack (Pandas/NumPy), SQL proficiency, statistical knowledge.',
          'New York, NY', '$5,000 / month', 'Full-time', '2026-08-25', 'active'))
    job3_id = cursor.lastrowid

    cursor.execute('''
        INSERT INTO internships (company_id, title, description, requirements, location, stipend, type, deadline, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (comp2_id, 'UI/UX Product Design Intern', 
          'Design sleek financial web interfaces, create wireframes in Figma, and run usability tests.',
          'Figma/Adobe XD, portfolio of design projects, basic HTML/CSS knowledge.',
          'Remote', '$3,500 / month', 'Part-time', '2026-09-01', 'active'))
    job4_id = cursor.lastrowid

    # 5. Add Sample Applications
    cursor.execute('''
        INSERT INTO applications (internship_id, student_id, cover_letter, status, feedback)
        VALUES (?, ?, ?, ?, ?)
    ''', (job1_id, stud1_id, 
          'I am eager to apply my full-stack Python & JavaScript skills at TechCorp. I have built several projects using Flask and SQLite.',
          'shortlisted', 'Impression: Strong portfolio and solid GPA. Selected for technical interview round.'))

    cursor.execute('''
        INSERT INTO applications (internship_id, student_id, cover_letter, status, feedback)
        VALUES (?, ?, ?, ?, ?)
    ''', (job3_id, stud2_id, 
          'With a 3.92 GPA in Data Science and extensive experience in Python data analysis, I am very excited about FinEdge Solutions.',
          'accepted', 'Accepted! Offer letter sent via email.'))

    cursor.execute('''
        INSERT INTO applications (internship_id, student_id, cover_letter, status, feedback)
        VALUES (?, ?, ?, ?, ?)
    ''', (job3_id, stud1_id, 
          'I have strong SQL and Python skills and want to gain experience in FinTech data systems.',
          'reviewed', 'Under review by hiring team.'))

    conn.commit()
    conn.close()

if __name__ == '__main__':
    seed_database()
    print("Database seeded with sample demo data.")
