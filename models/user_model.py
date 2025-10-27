from werkzeug.security import generate_password_hash, check_password_hash
from database.mongo_connection import get_db

db = get_db()

class User:
    def __init__(self, name, email, password):
        self.name = name
        self.email = email
        # Hash the password before storing
        self.password = generate_password_hash(password)

    def save_to_db(self):
        """Save a new user document to Firestore"""
        users_ref = db.collection("users")
        users_ref.add({
            "name": self.name,
            "email": self.email,
            "password": self.password,
            "user_image_url": None
        })

    @staticmethod
    def find_by_email(email):
        """Find a user by email in Firestore"""
        users_ref = db.collection("users")
        query = users_ref.where("email", "==", email).stream()

        for doc in query:
            user_data = doc.to_dict()
            user_data["id"] = doc.id  # Add document ID for reference
            return user_data

        return None  # If user not found

    @staticmethod
    def check_password(stored_password, entered_password):
        """Verify password using Werkzeug hash check"""
        return check_password_hash(stored_password, entered_password)