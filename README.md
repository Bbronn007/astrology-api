# Kerykeion Astrologie-API für Retell AI

Hochpräzise Astrologie-API basierend auf Swiss Ephemeris (Kerykeion).

## Features

- ✅ **63+ Himmelskörper** (Planeten, Asteroiden, Fixsterne)
- ✅ **7 Haussysteme** (Placidus, Koch, etc.)
- ✅ **11 Aspekttypen** mit konfigurierbaren Orbs
- ✅ **SVG Chart Generation** (6 Themes)
- ✅ **Transit-Analyse**
- ✅ **Synastry (Beziehungskompatibilität)**
- ✅ **AI/LLM Context** (XML-Export für Retell AI)
- ✅ **Deutsche Übersetzung** (Zeichen, Planeten, Aspekte)

## Endpunkte

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/health` | GET | Health Check |
| `/astrology` | GET | Einfache Geburtsanalyse |
| `/chart` | POST | Volles Horoskop |
| `/transits` | GET | Aktuelle Transite |
| `/synastry` | POST | Beziehungsanalyse |
| `/ai-context` | POST | XML-Context für LLMs |

## Installation

```bash
pip install -r requirements.txt
python server.py
```

## API Usage

### Health Check
```bash
curl http://localhost:5000/health
```

### Einfache Analyse (GET)
```bash
curl "http://localhost:5000/astrology?birth_date=14.05.2009"
```

### Volles Horoskop (POST)
```bash
curl -X POST http://localhost:5000/chart \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Max Mustermann",
    "birth_date": "14.05.2009",
    "birth_time": "14:30",
    "city": "Berlin"
  }'
```

### Mit Koordinaten
```bash
curl -X POST http://localhost:5000/chart \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Max",
    "birth_date": "14.05.2009",
    "birth_time": "14:30",
    "lat": 52.52,
    "lon": 13.405
  }'
```

### Transite
```bash
curl "http://localhost:5000/transits?date=2026-04-14"
```

### Synastry (Beziehung)
```bash
curl -X POST http://localhost:5000/synastry \
  -H "Content-Type: application/json" \
  -d '{
    "person1_name": "Max",
    "person1_birth": "14.05.2009",
    "person2_name": "Anna",
    "person2_birth": "20.03.1992"
  }'
```

### AI Context (für Retell AI)
```bash
curl -X POST http://localhost:5000/ai-context \
  -H "Content-Type: application/json" \
  -d '{"name": "Max", "birth_date": "14.05.2009"}'
```

## Retell AI Integration

Der `/ai-context` Endpunkt liefert strukturiertes XML:

```xml
<astrology_chart>
  <name>Max</name>
  <birth_date>14.05.2009</birth_date>
  <sun>
    <sign>Stier</sign>
    <degree>24.15</degree>
  </sun>
  <moon>
    <sign>Skorpion</sign>
    <degree>12.34</degree>
  </moon>
  ...
</astrology_chart>
```

## Render.com Deployment

1. GitHub Repository erstellen
2. Auf Render.com neuen Web Service erstellen
3. `render.yaml` wird automatisch erkannt
4. Deploy!

Oder manuell:
- Build: `pip install -r requirements.txt`
- Start: `gunicorn server:app`
- Environment: Python 3.11+

## Unterstützte Städte

Berlin, Hamburg, München, Köln, Frankfurt, Stuttgart, Düsseldorf, Dortmund, Essen, Leipzig, Bremen, Dresden, Hannover, Nürnberg, Duisburg

(Custom Koordinaten via `lat`/`lon` Parameter)