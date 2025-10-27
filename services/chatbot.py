# services/chatbot.py
import os
import google.generativeai as genai
import requests
from dotenv import load_dotenv

load_dotenv()

# API keys
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
GOOGLE_PLACES_API_KEY = os.getenv("GOOGLE_API_KEY")

# ✅ Get nearby places from Google Places API
def get_nearby_places(lat, lng, place_type="restaurant", radius=2000):
    try:
        url = (
            f"https://maps.googleapis.com/maps/api/place/nearbysearch/json?"
            f"location={lat},{lng}&radius={radius}&type={place_type}&key={GOOGLE_PLACES_API_KEY}"
        )
        response = requests.get(url)
        data = response.json()

        if data.get("status") != "OK":
            print(f"Google Places API Error: {data.get('status')}")
            return []

        results = []
        for place in data.get("results", [])[:5]:  # limit to 5
            name = place.get("name", "Unknown")
            rating = place.get("rating", "N/A")
            address = place.get("vicinity", "Address not available")
            results.append(f"{name} (⭐ {rating}) — {address}")
        return results
    except Exception as e:
        print(f"Error fetching places: {e}")
        return []

# ✅ Ask Gemini with places context
def ask_gemini(user_message, lat=None, lng=None):
    try:
        context = ""
        if lat and lng:
            user_msg_lower = user_message.lower()
            
            if any(word in user_msg_lower for word in ["restaurant", "food", "eat", "dining", "meal"]):
                places = get_nearby_places(lat, lng, "restaurant")
                if places:
                    context = "🍽️ Nearby Restaurants:\n" + "\n".join(places)
                    
            elif any(word in user_msg_lower for word in ["cafe", "coffee", "tea"]):
                places = get_nearby_places(lat, lng, "cafe")
                if places:
                    context = "☕ Nearby Cafes:\n" + "\n".join(places)
                    
            elif any(word in user_msg_lower for word in ["temple", "hindu"]):
                places = get_nearby_places(lat, lng, "hindu_temple")
                if places:
                    context = "🛕 Nearby Temples:\n" + "\n".join(places)
                    
            elif any(word in user_msg_lower for word in ["church", "christian"]):
                places = get_nearby_places(lat, lng, "church")
                if places:
                    context = "⛪ Nearby Churches:\n" + "\n".join(places)
                    
            elif any(word in user_msg_lower for word in ["mosque", "islam"]):
                places = get_nearby_places(lat, lng, "mosque")
                if places:
                    context = "🕌 Nearby Mosques:\n" + "\n".join(places)
                    
            elif any(word in user_msg_lower for word in ["hotel", "accommodation", "stay", "lodging"]):
                places = get_nearby_places(lat, lng, "lodging")
                if places:
                    context = "🏨 Nearby Hotels:\n" + "\n".join(places)
                    
            elif any(word in user_msg_lower for word in ["atm", "bank", "cash"]):
                places = get_nearby_places(lat, lng, "atm")
                if places:
                    context = "🏧 Nearby ATMs:\n" + "\n".join(places)
                    
            elif any(word in user_msg_lower for word in ["hospital", "clinic", "doctor"]):
                places = get_nearby_places(lat, lng, "hospital")
                if places:
                    context = "🏥 Nearby Hospitals:\n" + "\n".join(places)

        # ✅ ADD THIS SHORT PROMPT HERE:
        prompt = f"""
        User asked: "{user_message}"
        
        {f"Nearby places data:\n{context}" if context else ""}
        
        Respond in 1-2 short sentences. Be casual and friendly. Keep it very brief and to the point.
        No long explanations or enthusiastic language.
        """

        model = genai.GenerativeModel("models/gemini-2.0-flash")
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        return "Sorry, having trouble right now. Try again!"