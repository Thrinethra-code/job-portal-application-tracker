from app import app
from models import db, User

email = input("Enter your registered email: ")

with app.app_context():
    user = User.query.filter_by(email=email).first()

    if user:
        user.is_admin = True
        db.session.commit()
        print(f"{user.name} is now an Admin!")
    else:
        print("User not found. Check your registered email.")