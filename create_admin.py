from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # Check if user already exists
    existing_user = User.query.filter_by(email="admin@example.com").first()
    if existing_user:
        print("Admin user already exists!")
    else:
        user = User(
            email="admin@example.com",
            password_hash=generate_password_hash("Admin@123"),
            role="admin"
        )
        db.session.add(user)
        db.session.commit()
        print("Admin user created successfully!")
        print("Email: admin@example.com")
        print("Password: Admin@123")
    
