from flask import Flask, render_template, request, redirect, jsonify, url_for, session, flash
from models.user_model import User
from database.mongo_connection import get_db
from models.feedback_model import save_feedback, get_all_feedback
from services.google_places import (
    get_nearby_places, get_place_details, get_distance_and_time_routes,
    MANGALORE_LAT, MANGALORE_LNG, GOOGLE_API_KEY
)
from services.recommender import recommend_places
import wikipediaapi
import requests
from services.chatbot import ask_gemini
import os
from werkzeug.utils import secure_filename

db = get_db()
wiki_wiki = wikipediaapi.Wikipedia(
    language='en',
    user_agent="TravelAssistantApp/1.0 (joyline@example.com)"
)

app = Flask(__name__)
app.secret_key = "supersecretkey123"

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ------------------- HOME -------------------
@app.route("/")
def home():
    if 'user' in session:
        return render_template(
            "index.html",
            name=session['user'],
            email=session['email'],
            user_image_url=session.get('user_image_url'),
            google_maps_api_key=GOOGLE_API_KEY  # Add this line
        )
    else:
        return redirect(url_for('login'))

# ------------------- FEEDBACK -------------------
@app.route("/feedback", methods=["GET", "POST"])
def feedback():
    if 'user' not in session:
        flash("Please login to give or view feedback.", "error")
        return redirect(url_for('login'))
    
    if request.method == "POST":
        username = session['user']
        location = request.form.get("location")
        feedback_text = request.form.get("feedback")
        save_feedback(username, location, feedback_text)
        return redirect("/feedback")
    
    feedbacks = get_all_feedback()
    return render_template("feedback.html", feedbacks=feedbacks)

# ------------------- HELPER: GEOCODE -------------------
def geocode_location(location_name):
    """Convert custom location name to lat/lng using Google Geocoding API"""
    try:
        url = f"https://maps.googleapis.com/maps/api/geocode/json"
        params = {"address": location_name, "key": GOOGLE_API_KEY}
        resp = requests.get(url, params=params)
        data = resp.json()
        if data["status"] == "OK" and data["results"]:
            coords = data["results"][0]["geometry"]["location"]
            return coords["lat"], coords["lng"]
    except Exception as e:
        print("Geocoding error:", e)
    return MANGALORE_LAT, MANGALORE_LNG  # fallback

# ------------------- PLACES -------------------
@app.route("/places", methods=["GET", "POST"])
def places():
    if 'user' not in session:
        flash("Please login to explore places.", "error")
        return redirect(url_for('login'))
    
    if request.method == "GET":
        return render_template(
            "places.html",
            places=[],
            recommended=[],
            place_type=None,
            preference=None,
            mangalore_lat=MANGALORE_LAT,
            mangalore_lng=MANGALORE_LNG,
            google_maps_api_key=GOOGLE_API_KEY  # Add this line
        )
    
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form
    
    search_lat = data.get("lat")
    search_lng = data.get("lng")
    if not (search_lat and search_lng):
        search_lat, search_lng = MANGALORE_LAT, MANGALORE_LNG
    
    search_location = (float(search_lat), float(search_lng))
    
    user_lat = data.get("user_lat")
    user_lng = data.get("user_lng")
    if user_lat and user_lng and user_lat != 'null':
        distance_origin_location = (float(user_lat), float(user_lng))
    else:
        distance_origin_location = search_location
    
    place_type = data.get("type") or data.get("place_type")
    preference = data.get("preference")
    travel_mode = data.get("travel_mode", "DRIVE")
    
    if place_type == "custom":
        custom_type = data.get("custom_place_type")
        if custom_type and custom_type.strip():
            place_type = custom_type.strip().lower()
    
    results = get_nearby_places(
        place_type=place_type,
        lat=search_location[0],
        lng=search_location[1],
        radius=20000
    )
    
    places_with_distance = []
    seen_ids = set()
    
    for place in results.get("results", []):
        place_id = place["place_id"]
        if place_id in seen_ids:
            continue
        seen_ids.add(place_id)
        
        name = place.get("name", "Unknown")
        rating = place.get("rating", 0)
        location = place["geometry"]["location"]
        
        distance_info = get_distance_and_time_routes(
            user_lat=distance_origin_location[0],
            user_lng=distance_origin_location[1],
            place_lat=location["lat"],
            place_lng=location["lng"],
            mode=travel_mode
        )
        
        places_with_distance.append({
            "name": name,
            "rating": rating,
            "distance": distance_info.get("distance", "N/A"),
            "duration": distance_info.get("duration", "N/A"),
            "place_id": place_id,
            "type": place_type,
            "lat": location["lat"],
            "lng": location["lng"]
        })
    
    recommended = recommend_places(
        places_with_distance, preference, top_n=20,
        user_location=distance_origin_location,
        custom_location="Mangalore",
        travel_mode=travel_mode
    )
    
    if request.is_json:
        return jsonify({"places": places_with_distance, "recommended": recommended})
    
    return render_template(
        "places.html",
        places=places_with_distance,
        recommended=recommended,
        place_type=place_type,
        preference=preference,
        mangalore_lat=MANGALORE_LAT,
        mangalore_lng=MANGALORE_LNG,
        google_maps_api_key=GOOGLE_API_KEY  # Add this line
    )

# ------------------- NEW ROUTE: NEARBY MEDICAL PLACES -------------------
@app.route("/nearby_medical_places", methods=["POST"])
def nearby_medical_places():
    """Get nearby medical places for the map view"""
    if 'user' not in session:
        return jsonify({"error": "Please login first"}), 401
    
    data = request.get_json()
    lat = float(data.get("lat", MANGALORE_LAT))
    lng = float(data.get("lng", MANGALORE_LNG))
    place_type = data.get("place_type", "hospital")
    
    results = get_nearby_places(
        place_type=place_type,
        lat=lat,
        lng=lng,
        radius=5000  # 5km radius for medical places
    )
    
    places_list = []
    for place in results.get("results", []):
        location = place["geometry"]["location"]
        places_list.append({
            "name": place.get("name", "Unknown"),
            "rating": place.get("rating", 0),
            "address": place.get("vicinity", "Address not available"),
            "place_id": place["place_id"],
            "lat": location["lat"],
            "lng": location["lng"]
        })
    
    return jsonify({"places": places_list})

# ------------------- NEW ROUTE: WIKIPEDIA INFORMATION -------------------
@app.route("/wikipedia_info", methods=["POST"])
def wikipedia_info():
    """Get Wikipedia information for a place"""
    if 'user' not in session:
        return jsonify({"error": "Please login first"}), 401
    
    data = request.get_json()
    place_name = data.get("place_name", "")
    
    if not place_name:
        return jsonify({"summary": "No information available.", "url": ""})
    
    try:
        wiki_page = wiki_wiki.page(place_name)
        if wiki_page.exists():
            return jsonify({
                "summary": wiki_page.summary[:500] + "..." if len(wiki_page.summary) > 500 else wiki_page.summary,
                "url": wiki_page.fullurl
            })
        else:
            return jsonify({"summary": "No Wikipedia information found for this place.", "url": ""})
    except Exception as e:
        print("Wikipedia error:", e)
        return jsonify({"summary": "Error fetching Wikipedia information.", "url": ""})

# ------------------- NEW ROUTE: PLACE REVIEWS -------------------
@app.route("/place_reviews", methods=["POST"])
def place_reviews():
    """Get detailed reviews for a place"""
    if 'user' not in session:
        return jsonify({"error": "Please login first"}), 401
    
    data = request.get_json()
    place_id = data.get("place_id", "")
    
    if not place_id:
        return jsonify({"reviews": []})
    
    try:
        details = get_place_details(place_id)
        place_info = details.get("result", {})
        reviews = place_info.get("reviews", [])
        
        # Limit to 5 reviews
        limited_reviews = reviews[:5]
        
        return jsonify({"reviews": limited_reviews})
    except Exception as e:
        print("Reviews error:", e)
        return jsonify({"reviews": []})

# ------------------- PLACE DETAILS -------------------
@app.route("/place/<place_id>")
def place_details(place_id):
    if 'user' not in session:
        flash("Please login to view place details.", "error")
        return redirect(url_for('login'))
    
    details = get_place_details(place_id)
    place_info = details.get("result", {})
    name = place_info.get("name", "")
    description = "No information available."
    
    if name:
        wiki_page = wiki_wiki.page(name)
        if wiki_page.exists():
            description = wiki_page.summary[:400] + "..."
    
    return render_template(
        "place_details.html",
        details=place_info,
        wiki_summary=description,
        wiki_url=f"https://en.wikipedia.org/wiki/{name.replace(' ', '_')}" if name else None,
        festivals=[]
    )

# ------------------- SIGNUP -------------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        existing_user = User.find_by_email(email)
        if existing_user:
            flash("Email already registered. Please login.", "error")
            return redirect(url_for('login'))
        
        new_user = User(name, email, password)
        new_user.save_to_db()
        flash("Signup successful! Please login.", "success")
        return redirect(url_for('login'))
    
    return render_template('signup.html')

# ------------------- LOGIN -------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.find_by_email(email)
        if user and User.check_password(user['password'], password):
            session['user'] = user['name']
            session['email'] = user['email']
            session['user_image_url'] = user.get('user_image_url', None)
            return redirect(url_for('home'))
        else:
            flash("Invalid email or password.", "error")
            return redirect(url_for('login'))
    
    return render_template('login.html')

# ------------------- PROFILE -------------------
@app.route('/profile')
def profile():
    if 'user' in session:
        return render_template(
            'profile.html',
            name=session['user'],
            email=session['email'],
            user_image_url=session.get('user_image_url')
        )
    else:
        flash("You need to login first.", "error")
        return redirect(url_for('login'))

# ------------------- UPLOAD PROFILE PICTURE -------------------
@app.route('/upload_profile_picture', methods=['POST'])
def upload_profile_picture():
    if 'user' not in session:
        flash("You need to login to upload a picture.", "error")
        return redirect(url_for('login'))
    
    if 'profile_picture' not in request.files:
        flash('No file part', 'error')
        return redirect(url_for('profile'))
    
    file = request.files['profile_picture']
    if file.filename == '':
        flash('No selected file', 'error')
        return redirect(url_for('profile'))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        user_email_prefix = session['email'].split('@')[0]
        unique_filename = f"{user_email_prefix}_{filename}"
        
        # Save the file
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(file_path)
        image_url = url_for('static', filename=f'uploads/{unique_filename}')
        
        # Firestore update
        users_collection = db.collection('users')
        try:
            # Query the user document by email
            docs = users_collection.where('email', '==', session['email']).get()
            
            if docs:
                doc_id = docs[0].id
                users_collection.document(doc_id).update({
                    'user_image_url': image_url
                })
                # Update session
                session['user_image_url'] = image_url
                session.modified = True
                flash('Profile picture updated successfully!', 'success')
            else:
                flash('User not found in database.', 'error')
        except Exception as e:
            print("Firestore update error:", e)
            flash('Error updating profile picture in database.', 'error')
    else:
        flash('Invalid file type. Allowed types are png, jpg, jpeg, gif.', 'error')
    
    return redirect(url_for('profile'))


# ------------------- LOGOUT -------------------
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "logout")
    return redirect(url_for('login'))

# ------------------- CHATBOT -------------------
@app.route("/chatbot", methods=["POST"])
def chatbot():
    data = request.json
    user_message = data.get("message")
    lat = data.get("lat") or MANGALORE_LAT
    lng = data.get("lng") or MANGALORE_LNG
    bot_reply = ask_gemini(user_message, lat, lng)
    return jsonify({"reply": bot_reply})

# ------------------- DISTANCE INFO (AJAX) -------------------
@app.route("/distance_info", methods=["POST"])
def distance_info():
    data = request.json
    user_lat = data.get("user_lat")
    user_lng = data.get("user_lng")
    place_lat = data.get("place_lat")
    place_lng = data.get("place_lng")
    mode = data.get("mode", "DRIVE")
    
    if not all([user_lat, user_lng, place_lat, place_lng]):
        return jsonify({"distance": "N/A", "duration": "N/A"})
    
    distance_data = get_distance_and_time_routes(
        float(user_lat), float(user_lng),
        float(place_lat), float(place_lng),
        mode=mode
    )
    
    return jsonify({
        "distance": distance_data.get("distance", "N/A"),
        "duration": distance_data.get("duration", "N/A")
    })

# ------------------- RUN -------------------
if __name__ == "__main__":
    app.run(debug=True)