import requests
import wikipedia

def get_historical_info(place_name):
    """
    Fetch historical information about a place from Wikipedia
    """
    try:
        # Try to get a summary from Wikipedia
        summary = wikipedia.summary(place_name, sentences=3)
        return summary
    except wikipedia.exceptions.DisambiguationError as e:
        # If there's a disambiguation, try the first option
        try:
            summary = wikipedia.summary(e.options[0], sentences=3)
            return summary
        except:
            return f"I found information about {place_name} but couldn't retrieve a concise summary."
    except wikipedia.exceptions.PageError:
        return f"Sorry, I couldn't find detailed information about {place_name} on Wikipedia."
    except:
        return f"Sorry, I encountered an error while searching for information about {place_name}."
