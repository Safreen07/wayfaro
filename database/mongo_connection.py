import os
from firebase_admin import credentials, initialize_app, get_app
from firebase_admin import firestore  # or whatever db you use

def get_db():
    cred_path = os.path.join(os.path.dirname(__file__), "travelassistantapp-c856c-firebase-adminsdk-fbsvc-afb6704270.json")
    
    if not os.path.exists(cred_path):
        raise FileNotFoundError(f"Firebase credentials file not found at {cred_path}")
    
    cred = credentials.Certificate(cred_path)
    
    # Initialize app only if it hasn't been initialized yet
    try:
        app = get_app()
    except ValueError:
        app = initialize_app(cred)
    
    # Return Firestore client (or your DB reference)
    db = firestore.client(app)
    return db
