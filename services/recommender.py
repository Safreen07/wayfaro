# services/recommender.py
import googlemaps
import os

gmaps = googlemaps.Client(key=os.getenv("ROUTES_API_KEY"))

def recommend_places(places_list, preference=None, top_n=10, user_location=None, custom_location="Mangalore", travel_mode="driving"):
    """
    Returns top N recommended places:
    - Sort by 'closest' or 'highest rated'
    - Compute distances using Google Distance Matrix
    """
    def parse_distance(d):
        if not d or "km" not in d: return float("inf")
        return float(d.replace(" km","").strip())

    origin = None
    if custom_location:
        try:
            geocode = gmaps.geocode(custom_location)
            if geocode:
                loc = geocode[0]["geometry"]["location"]
                origin = (loc["lat"], loc["lng"])
        except: origin = None
    elif user_location:
        origin = user_location

    # Fetch actual distances if origin available
    if origin:
        destinations = [(p.get("lat"), p.get("lng")) for p in places_list if p.get("lat") and p.get("lng")]
        if destinations:
            try:
                matrix = gmaps.distance_matrix(origins=[origin], destinations=destinations, mode=travel_mode)
                elements = matrix["rows"][0].get("elements", [])
                for i, elem in enumerate(elements):
                    if i < len(places_list) and elem.get("status") == "OK":
                        places_list[i]["distance"] = elem["distance"]["text"]
                        places_list[i]["duration"] = elem["duration"]["text"]
            except Exception as e:
                print("Distance matrix error:", e)

    # Sort
    if preference and preference.lower() == "closest":
        places_list.sort(key=lambda x: parse_distance(x.get("distance")))
    else:
        places_list.sort(key=lambda x: (-float(x.get("rating",0)), parse_distance(x.get("distance"))))

    return places_list[:top_n]
