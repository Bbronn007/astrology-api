"""
Astrologie-API für Retell AI
Basiert auf libephemeris (NASA JPL DE440) - Reines Python, keine C-Extensions
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import math
import os

# libephemeris ist ein drop-in Ersatz für pyswisseph
try:
    import libephemeris as swe
except ImportError:
    # Fallback: pyswisseph falls libephemeris nicht verfügbar
    try:
        import swisseph as swe
    except ImportError:
        swe = None

app = Flask(__name__)
CORS(app)

# Tierkreiszeichen
SIGNS = [
    "Widder", "Stier", "Zwillinge", "Krebs", "Löwe", "Jungfrau",
    "Waage", "Skorpion", "Schütze", "Steinbock", "Wassermann", "Fische"
]

SIGNS_EN = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

# Planeten-Konstanten (Swiss Ephemeris / libephemeris)
SE_SUN = 0
SE_MOON = 1
SE_MERCURY = 2
SE_VENUS = 3
SE_MARS = 4
SE_JUPITER = 5
SE_SATURN = 6
SE_URANUS = 7
SE_NEPTUNE = 8
SE_PLUTO = 9
SE_MEAN_NODE = 10  # Mondknoten
SE_CHIRON = 15

# Aspekte
ASPECTS = {
    "Konjunktion": 0,
    "Sextil": 60,
    "Quadrat": 90,
    "Trigon": 120,
    "Opposition": 180
}

PLANET_NAMES = {
    SE_SUN: ("Sonne", "Sun"),
    SE_MOON: ("Mond", "Moon"),
    SE_MERCURY: ("Merkur", "Mercury"),
    SE_VENUS: ("Venus", "Venus"),
    SE_MARS: ("Mars", "Mars"),
    SE_JUPITER: ("Jupiter", "Jupiter"),
    SE_SATURN: ("Saturn", "Saturn"),
    SE_URANUS: ("Uranus", "Uranus"),
    SE_NEPTUNE: ("Neptun", "Neptune"),
    SE_PLUTO: ("Pluto", "Pluto"),
    SE_MEAN_NODE: ("Mondknoten", "North Node"),
    SE_CHIRON: ("Chiron", "Chiron")
}

def get_sign_name(deg, lang="de"):
    """Gibt das Tierkreiszeichen für einen Grad zurück"""
    sign_index = int(deg / 30) % 12
    if lang == "de":
        return SIGNS[sign_index]
    return SIGNS_EN[sign_index]

def get_sign_degree(deg):
    """Gibt den Grad im Zeichen zurück (0-30)"""
    return deg % 30

def julian_day(year, month, day, hour=12, minute=0):
    """Berechnet das julianische Datum"""
    if swe:
        return swe.julday(year, month, day, hour + minute/60.0)
    # Fallback ohne Bibliothek
    return 367 * year - int(7 * (year + int((month + 9) / 12)) / 4) + int(275 * month / 9) + day + 1721013.5 + (hour + minute/60.0)/24 - 0.5

def calc_planet(jd, planet_id):
    """Berechnet die Position eines Planeten"""
    if swe:
        try:
            result, retflag = swe.calc_ut(jd, planet_id)
            lon = result[0]  # Ekliptische Länge
            lat = result[1]  # Breite
            speed = result[3] if len(result) > 3 else 0  # Geschwindigkeit
            retrograde = speed < 0
            return {
                "longitude": round(lon, 4),
                "latitude": round(lat, 4),
                "sign": get_sign_name(lon),
                "sign_en": get_sign_name(lon, "en"),
                "degree": round(get_sign_degree(lon), 2),
                "retrograde": retrograde
            }
        except Exception as e:
            return {"error": str(e)}
    return {"error": "No ephemeris library available"}

def calc_houses(jd, lat, lon, hsys=b'P'):
    """Berechnet die Häuser (Placidus default)"""
    if swe:
        try:
            cusps, ascmc = swe.houses(jd, lat, lon, hsys)
            houses = []
            for i, cusp in enumerate(cusps[:12], 1):
                houses.append({
                    "house": i,
                    "sign": get_sign_name(cusp),
                    "sign_en": get_sign_name(cusp, "en"),
                    "degree": round(get_sign_degree(cusp), 2)
                })
            ascendant = {
                "longitude": round(ascmc[0], 4),
                "sign": get_sign_name(ascmc[0]),
                "sign_en": get_sign_name(ascmc[0], "en"),
                "degree": round(get_sign_degree(ascmc[0]), 2)
            }
            mc = {
                "longitude": round(ascmc[1], 4),
                "sign": get_sign_name(ascmc[1]),
                "sign_en": get_sign_name(ascmc[1], "en"),
                "degree": round(get_sign_degree(ascmc[1]), 2)
            }
            return houses, ascendant, mc
        except Exception as e:
            return None, {"error": str(e)}, None
    return None, {"error": "No ephemeris library available"}, None

def calc_aspects(planets, orb=8):
    """Berechnet Aspekte zwischen Planeten"""
    aspects = []
    planet_ids = list(planets.keys())
    
    for i, p1 in enumerate(planet_ids):
        for p2 in planet_ids[i+1:]:
            lon1 = planets[p1].get("longitude", 0)
            lon2 = planets[p2].get("longitude", 0)
            
            diff = abs(lon1 - lon2)
            if diff > 180:
                diff = 360 - diff
            
            for aspect_name, aspect_angle in ASPECTS.items():
                if abs(diff - aspect_angle) <= orb:
                    aspects.append({
                        "planet1": PLANET_NAMES.get(p1, (p1, p1))[0],
                        "planet1_en": PLANET_NAMES.get(p1, (p1, p1))[1],
                        "planet2": PLANET_NAMES.get(p2, (p2, p2))[0],
                        "planet2_en": PLANET_NAMES.get(p2, (p2, p2))[1],
                        "aspect": aspect_name,
                        "angle": aspect_angle,
                        "orb": round(diff - aspect_angle, 2)
                    })
    return aspects

def parse_date(date_str):
    """Parse DD.MM.YYYY or YYYY-MM-DD"""
    if '.' in date_str:
        parts = date_str.split('.')
        return int(parts[2]), int(parts[1]), int(parts[0])
    else:
        parts = date_str.split('-')
        return int(parts[0]), int(parts[1]), int(parts[2])

def parse_time(time_str):
    """Parse HH:MM"""
    if time_str:
        parts = time_str.split(':')
        return int(parts[0]), int(parts[1])
    return 12, 0

def get_coordinates(city_name):
    """Standard-Koordinaten für deutsche Städte"""
    cities = {
        "berlin": (52.52, 13.405),
        "hamburg": (53.551, 9.993),
        "münchen": (48.137, 11.576),
        "muenchen": (48.137, 11.576),
        "köln": (50.937, 6.960),
        "koeln": (50.937, 6.960),
        "frankfurt": (50.110, 8.682),
        "stuttgart": (48.775, 9.182),
        "düsseldorf": (51.227, 6.774),
        "dusseldorf": (51.227, 6.774),
        "dortmund": (51.514, 7.465),
        "essen": (51.456, 7.013),
        "leipzig": (51.340, 12.375),
        "bremen": (53.079, 8.801),
        "dresden": (51.050, 13.738),
        "hannover": (52.375, 9.732),
        "nürnberg": (49.452, 11.077),
        "nuernberg": (49.452, 11.077),
    }
    city_lower = city_name.lower().strip() if city_name else ""
    return cities.get(city_lower, (52.52, 13.405))

def calculate_elements_qualities(planets):
    """Berechnet Elemente und Qualitäten"""
    elements = {"Feuer": 0, "Erde": 0, "Luft": 0, "Wasser": 0}
    qualities = {"Kardinal": 0, "Fix": 0, "Veränderlich": 0}
    
    sign_elements = {
        0: ("Feuer", "Kardinal"),      # Widder
        1: ("Erde", "Fix"),            # Stier
        2: ("Luft", "Veränderlich"),    # Zwillinge
        3: ("Wasser", "Kardinal"),      # Krebs
        4: ("Feuer", "Fix"),            # Löwe
        5: ("Erde", "Veränderlich"),    # Jungfrau
        6: ("Luft", "Kardinal"),        # Waage
        7: ("Wasser", "Fix"),           # Skorpion
        8: ("Feuer", "Veränderlich"),   # Schütze
        9: ("Erde", "Kardinal"),        # Steinbock
        10: ("Luft", "Fix"),            # Wassermann
        11: ("Wasser", "Veränderlich"), # Fische
    }
    
    for planet_id, data in planets.items():
        if "longitude" in data:
            sign_idx = int(data["longitude"] / 30) % 12
            elem, qual = sign_elements[sign_idx]
            elements[elem] += 1
            qualities[qual] += 1
    
    return elements, qualities

@app.route('/health')
def health():
    return jsonify({
        "status": "ok",
        "service": "libephemeris-astrology-api",
        "version": "2.0",
        "ephemeris": "NASA JPL DE440" if swe else "fallback",
        "timestamp": datetime.now().isoformat()
    })

@app.route('/astrology')
def astrology():
    """Einfache Geburtsanalyse"""
    birth_date = request.args.get('birth_date', '01.01.2000')
    
    try:
        year, month, day = parse_date(birth_date)
    except:
        return jsonify({"error": "Invalid date format. Use DD.MM.YYYY or YYYY-MM-DD"}), 400
    
    jd = julian_day(year, month, day, 12, 0)
    
    # Planeten berechnen
    planets = {}
    for planet_id in [SE_SUN, SE_MOON, SE_MERCURY, SE_VENUS, SE_MARS, 
                      SE_JUPITER, SE_SATURN, SE_URANUS, SE_NEPTUNE, SE_PLUTO]:
        result = calc_planet(jd, planet_id)
        if "error" not in result:
            planets[planet_id] = result
    
    # Aszendent (mit Standard-Koordinaten Berlin)
    _, ascendant, _ = calc_houses(jd, 52.52, 13.405)
    
    return jsonify({
        "birth_date": birth_date,
        "sun": planets.get(SE_SUN, {}),
        "moon": planets.get(SE_MOON, {}),
        "ascendant": ascendant,
        "planets": planets
    })

@app.route('/chart', methods=['POST'])
def chart():
    """Volles Horoscop"""
    data = request.get_json() or {}
    
    name = data.get('name', 'Person')
    birth_date = data.get('birth_date', '01.01.2000')
    birth_time = data.get('birth_time', '12:00')
    city = data.get('city', 'Berlin')
    
    # Koordinaten
    if 'lat' in data and 'lon' in data:
        lat = float(data['lat'])
        lon = float(data['lon'])
    else:
        lat, lon = get_coordinates(city)
    
    try:
        year, month, day = parse_date(birth_date)
        hour, minute = parse_time(birth_time)
    except:
        return jsonify({"error": "Invalid date/time format"}), 400
    
    jd = julian_day(year, month, day, hour, minute)
    
    # Alle Planeten
    planets = {}
    for planet_id in [SE_SUN, SE_MOON, SE_MERCURY, SE_VENUS, SE_MARS,
                      SE_JUPITER, SE_SATURN, SE_URANUS, SE_NEPTUNE, SE_PLUTO,
                      SE_MEAN_NODE, SE_CHIRON]:
        result = calc_planet(jd, planet_id)
        if "error" not in result:
            planets[planet_id] = result
    
    # Häuser
    houses, ascendant, mc = calc_houses(jd, lat, lon)
    
    # Aspekte
    aspects = calc_aspects(planets)
    
    # Elemente & Qualitäten
    elements, qualities = calculate_elements_qualities(planets)
    
    # Zusammenfassung
    sun_sign = planets.get(SE_SUN, {}).get("sign", "?")
    moon_sign = planets.get(SE_MOON, {}).get("sign", "?")
    asc_sign = ascendant.get("sign", "?")
    
    return jsonify({
        "name": name,
        "birth_date": birth_date,
        "birth_time": birth_time,
        "location": {"city": city, "lat": lat, "lon": lon},
        "sun": planets.get(SE_SUN, {}),
        "moon": planets.get(SE_MOON, {}),
        "ascendant": ascendant,
        "midheaven": mc,
        "planets": planets,
        "houses": houses,
        "aspects": aspects,
        "elements": elements,
        "qualities": qualities,
        "summary": f"{name}'s Sonne ist in {sun_sign}, Mond in {moon_sign}, Aszendent in {asc_sign}."
    })

@app.route('/transits')
def transits():
    """Aktuelle Transite"""
    date_str = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    try:
        year, month, day = map(int, date_str.split('-'))
    except:
        return jsonify({"error": "Use YYYY-MM-DD format"}), 400
    
    jd = julian_day(year, month, day, 12, 0)
    
    planets = {}
    for planet_id in [SE_SUN, SE_MOON, SE_MERCURY, SE_VENUS, SE_MARS,
                      SE_JUPITER, SE_SATURN, SE_URANUS, SE_NEPTUNE, SE_PLUTO]:
        result = calc_planet(jd, planet_id)
        if "error" not in result:
            planets[planet_id] = result
    
    return jsonify({
        "date": date_str,
        "planets": planets
    })

@app.route('/synastry', methods=['POST'])
def synastry():
    """Beziehungsanalyse"""
    data = request.get_json() or {}
    
    p1_name = data.get('person1_name', 'Person 1')
    p1_birth = data.get('person1_birth', '01.01.1990')
    p2_name = data.get('person2_name', 'Person 2')
    p2_birth = data.get('person2_birth', '01.01.1990')
    
    try:
        y1, m1, d1 = parse_date(p1_birth)
        y2, m2, d2 = parse_date(p2_birth)
    except:
        return jsonify({"error": "Invalid date format"}), 400
    
    jd1 = julian_day(y1, m1, d1, 12, 0)
    jd2 = julian_day(y2, m2, d2, 12, 0)
    
    sun1 = calc_planet(jd1, SE_SUN)
    moon1 = calc_planet(jd1, SE_MOON)
    sun2 = calc_planet(jd2, SE_SUN)
    moon2 = calc_planet(jd2, SE_MOON)
    
    return jsonify({
        "person1": {
            "name": p1_name,
            "sun_sign": sun1.get("sign", "?"),
            "moon_sign": moon1.get("sign", "?")
        },
        "person2": {
            "name": p2_name,
            "sun_sign": sun2.get("sign", "?"),
            "moon_sign": moon2.get("sign", "?")
        },
        "sun_sun_aspect": calculate_aspect(sun1.get("longitude", 0), sun2.get("longitude", 0)),
        "moon_moon_aspect": calculate_aspect(moon1.get("longitude", 0), moon2.get("longitude", 0))
    })

def calculate_aspect(lon1, lon2, orb=8):
    """Berechnet den Aspekt zwischen zwei Positionen"""
    diff = abs(lon1 - lon2)
    if diff > 180:
        diff = 360 - diff
    
    for aspect_name, aspect_angle in ASPECTS.items():
        if abs(diff - aspect_angle) <= orb:
            return {
                "aspect": aspect_name,
                "angle": aspect_angle,
                "orb": round(diff - aspect_angle, 2)
            }
    return {"aspect": "kein Aspekt", "angle": diff}

@app.route('/ai-context', methods=['POST'])
def ai_context():
    """Generiert strukturierten Context für Retell AI"""
    data = request.get_json() or {}
    
    birth_date = data.get('birth_date', '01.01.2000')
    name = data.get('name', 'Person')
    
    try:
        year, month, day = parse_date(birth_date)
    except:
        return jsonify({"error": "Invalid date"}), 400
    
    jd = julian_day(year, month, day, 12, 0)
    
    sun = calc_planet(jd, SE_SUN)
    moon = calc_planet(jd, SE_MOON)
    mercury = calc_planet(jd, SE_MERCURY)
    venus = calc_planet(jd, SE_VENUS)
    mars = calc_planet(jd, SE_MARS)
    jupiter = calc_planet(jd, SE_JUPITER)
    saturn = calc_planet(jd, SE_SATURN)
    
    _, ascendant, _ = calc_houses(jd, 52.52, 13.405)
    
    # XML für AI
    xml = f"""<astrology_chart>
  <name>{name}</name>
  <birth_date>{birth_date}</birth_date>
  <sun>
    <sign>{sun.get('sign', '?')}</sign>
    <degree>{sun.get('degree', 0)}</degree>
  </sun>
  <moon>
    <sign>{moon.get('sign', '?')}</sign>
    <degree>{moon.get('degree', 0)}</degree>
  </moon>
  <ascendant>
    <sign>{ascendant.get('sign', '?')}</sign>
    <degree>{ascendant.get('degree', 0)}</degree>
  </ascendant>
  <mercury>
    <sign>{mercury.get('sign', '?')}</sign>
    <retrograde>{mercury.get('retrograde', False)}</retrograde>
  </mercury>
  <venus>
    <sign>{venus.get('sign', '?')}</sign>
  </venus>
  <mars>
    <sign>{mars.get('sign', '?')}</sign>
  </mars>
  <jupiter>
    <sign>{jupiter.get('sign', '?')}</sign>
  </jupiter>
  <saturn>
    <sign>{saturn.get('sign', '?')}</sign>
  </saturn>
</astrology_chart>"""
    
    return jsonify({
        "name": name,
        "xml_context": xml,
        "json_summary": {
            "sun": f"{sun.get('sign', '?')} {sun.get('degree', 0)}°",
            "moon": f"{moon.get('sign', '?')} {moon.get('degree', 0)}°",
            "ascendant": ascendant.get('sign', '?')
        }
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"LibEphemeris Astrology API auf Port {port}")
    if swe:
        print("Verwende NASA JPL DE440 Ephemeriden")
    else:
        print("WARNUNG: Keine Ephemeriden-Bibliothek verfügbar!")
    app.run(host='0.0.0.0', port=port, debug=False)