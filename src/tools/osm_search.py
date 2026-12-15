
import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from threading import Lock

from agents import function_tool


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_URL = "https://ovp.dresel.systems/api-as/interpreter"

_search_cache = {}
_request_lock = Lock()
_last_request_time = 0

CATEGORIES = {
    "school": ("amenity", "school"),
    "hospital": ("amenity", "hospital"),
    "restaurant": ("amenity", "restaurant"),
    "park": ("leisure", "park"),
}


def make_request(url, data=None):
    global _last_request_time

    request = Request(
        url,
        data=data,
        headers={
            "User-Agent": "StudyMateAI/1.0 (educational project)",
            "Accept": "application/json"
        }
    )

    with _request_lock:
        wait_time = 1.0 - (time.monotonic() - _last_request_time)

        if wait_time > 0:
            time.sleep(wait_time)

        with urlopen(request, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))

        _last_request_time = time.monotonic()

    return result


def find_location(query):
    params = urlencode({
        "q": query,
        "format": "jsonv2",
        "limit": 1
    })

    results = make_request(f"{NOMINATIM_URL}?{params}")

    if not results:
        return None

    return results[0]



def nearby_search_data(location, category):
    tag_key, tag_value = CATEGORIES[category]

    place = find_location(location)

    if not place:
        return {
            "location": location,
            "category": category,
            "center": None,
            "results": [],
            "error": f"Could not find location: {location}"
        }

    latitude = float(place["lat"])
    longitude = float(place["lon"])

    query = f"""
    [out:json][timeout:25];
    (
      node["{tag_key}"="{tag_value}"](around:2000,{latitude},{longitude});
      way["{tag_key}"="{tag_value}"](around:2000,{latitude},{longitude});
      relation["{tag_key}"="{tag_value}"](around:2000,{latitude},{longitude});
    );
    out center tags;
    """

    data = make_request(
        OVERPASS_URL,
        data=urlencode({"data": query}).encode("utf-8")
    )

    results = []

    for item in data.get("elements", []):
        tags = item.get("tags", {})
        name = tags.get("name", f"Unnamed {category}")

        coordinates = item.get("center", item)

        lat = coordinates.get("lat")
        lon = coordinates.get("lon")

        if lat is None or lon is None:
            continue

        lat = float(lat)
        lon = float(lon)

        results.append({
            "name": name,
            "category": category,
            "latitude": lat,
            "longitude": lon,
            "osm_type": item.get("type"),
            "osm_id": item.get("id"),
            "map_url": (
                f"https://www.openstreetmap.org/"
                f"?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"
            )
        })

        if len(results) >= 10:
            break

    return {
        "location": location,
        "category": category,
        "center": {
            "latitude": latitude,
            "longitude": longitude
        },
        "results": results,
        "attribution": "© OpenStreetMap contributors"
    }


def nearby_search(location, category):
    data = nearby_search_data(location, category)

    if data.get("error"):
        return data["error"]

    results = data["results"]

    if not results:
        return f"No nearby {category}s found around {location}."

    formatted = []

    for index, item in enumerate(results, start=1):
        formatted.append(
            f"{index}. {item['name']}\n"
            f"Type: {item['category']}\n"
            f"Latitude: {item['latitude']}\n"
            f"Longitude: {item['longitude']}\n"
            f"Map: {item['map_url']}"
        )

    return (
        f"Nearby {category}s around {location} "
        f"(within approximately 2 km):\n\n"
        + "\n\n".join(formatted)
        + "\n\nMap data © OpenStreetMap contributors."
    )


@function_tool
def osm_search(location: str, category: str = "") -> str:
    """
    Search for a place or address using OpenStreetMap.
    Optionally find nearby schools, hospitals, restaurants,
    or parks by providing a category.
    """

    query = location.strip()
    category = category.strip().lower()

    if not query:
        return "Please provide a location to search."

    if len(query) > 200:
        return "Please use a shorter location query."

    if category and category not in CATEGORIES:
        return (
            "Unsupported category. Choose school, hospital, "
            "restaurant, or park."
        )

    cache_key = f"{query.casefold()}|{category}"

    if cache_key in _search_cache:
        print(f"[OSM] Returning cached result: {query}")
        return _search_cache[cache_key]

    try:
        print(f"[OSM] Searching: {query} | Category: {category or 'location'}")

        if category:
            output = nearby_search(query, category)

        else:
            places = make_request(
                NOMINATIM_URL + "?" + urlencode({
                    "q": query,
                    "format": "jsonv2",
                    "limit": 5,
                    "addressdetails": 1
                })
            )

            if not places:
                return f"No OpenStreetMap results found for: {query}"

            results = []

            for index, place in enumerate(places, start=1):
                name = place.get("name") or place.get(
                    "display_name", "Unknown place"
                )
                address = place.get(
                    "display_name", "Address unavailable"
                )
                lat = place.get("lat", "Unknown")
                lon = place.get("lon", "Unknown")

                results.append(
                    f"{index}. {name}\n"
                    f"Address: {address}\n"
                    f"Latitude: {lat}\n"
                    f"Longitude: {lon}\n"
                    f"Map: https://www.openstreetmap.org/"
                    f"?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}"
                )

            output = (
                "OpenStreetMap location results:\n\n"
                + "\n\n".join(results)
                + "\n\nMap data © OpenStreetMap contributors."
            )

        _search_cache[cache_key] = output
        return output

    except HTTPError as error:
        return f"OpenStreetMap HTTP error: {error.code}"

    except URLError as error:
        return f"Could not connect to OpenStreetMap: {error.reason}"

    except Exception as error:
        return f"OSM search error: {str(error)}"
