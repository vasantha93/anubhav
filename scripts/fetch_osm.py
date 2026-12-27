"""Download real place counts for Salem from OpenStreetMap (one query, cached to data/areas.json).

Data (c) OpenStreetMap contributors, ODbL. Small-town coverage is incomplete, so the
counts are a lower bound; the app says so whenever it uses them.
Run:  python scripts/fetch_osm.py
"""
import json
import math
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "areas.json"
SERVERS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
BOX = "11.60,78.08,11.72,78.22"
RADIUS_M = 1000
WANTED = ["Fairlands", "Hasthampatti", "Ammapet", "Suramangalam", "Gugai", "Shevapet",
          "Alagapuram", "Kondalampatti", "Swarnapuri", "New Bus Stand"]

QUERY = f"""[out:json][timeout:50];
(
  node["place"~"suburb|neighbourhood|quarter|village|locality"]({BOX});
  nwr["amenity"~"^(college|university|school|hospital|clinic|bus_station|restaurant|fast_food|cafe|food_court|bank|marketplace)$"]({BOX});
  nwr["tourism"="hostel"]({BOX});
  nwr["building"="dormitory"]({BOX});
  nwr["office"]({BOX});
  nwr["shop"~"^(tailor|clothes|fabric|mobile_phone|electronics)$"]({BOX});
  nwr["craft"~"^(tailor|dressmaker)$"]({BOX});
);
out center tags;"""


def fetch():
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    for url in SERVERS:
        try:
            req = urllib.request.Request(url, body, {"User-Agent": "anubhav-prototype/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["elements"]
        except Exception as e:  # try the next mirror
            print(url, "failed:", e)
    raise SystemExit("OpenStreetMap servers did not answer; data/areas.json left unchanged")


def dist(a, b):
    dx = (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0]))
    return math.hypot(dx, (a[0] - b[0]) * 110540)


def pos(e):
    c = e.get("center", e)
    return (c["lat"], c["lon"])


def kind(t):
    a, s = t.get("amenity"), t.get("shop")
    if a in ("college", "university"): return "colleges"
    if a == "school": return "schools"
    if a in ("hospital", "clinic"): return "hospitals"
    if t.get("tourism") == "hostel" or t.get("building") == "dormitory": return "hostels"
    if "office" in t or a == "bank": return "offices"
    if a in ("restaurant", "fast_food", "cafe", "food_court"): return "food_places"
    if s == "tailor" or t.get("craft"): return "tailors"
    if s in ("clothes", "fabric"): return "clothes_shops"
    if s in ("mobile_phone", "electronics"): return "phone_shops"
    if a == "bus_station": return "bus_stations"
    if a == "marketplace": return "markets"


def main():
    els = fetch()
    places = [(e["tags"].get("name:en") or e["tags"].get("name", ""), pos(e)) for e in els if "place" in e.get("tags", {})]
    print("places found:", sorted(n for n, _ in places))
    stations = [(e["tags"].get("name:en") or e["tags"].get("name", ""), pos(e)) for e in els
                if e.get("tags", {}).get("amenity") == "bus_station"]
    print("bus stations:", stations)
    pois = [(kind(e["tags"]), pos(e)) for e in els if kind(e.get("tags", {}))]
    areas = []
    for want in WANTED:
        pool = stations if want == "New Bus Stand" else places
        key = "mgr central" if want == "New Bus Stand" else want.lower()[:7]
        hit = next((p for n, p in pool if key in n.lower()), None)
        if not hit:
            print("not on the map:", want)
            continue
        counts = {}
        for k, p in pois:
            if dist(hit, p) <= RADIUS_M:
                counts[k] = counts.get(k, 0) + 1
        areas.append({"name": want, "lat": round(hit[0], 5), "lon": round(hit[1], 5), "counts": counts})
    if len(areas) < 4:
        raise SystemExit("too few areas matched; not writing")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"town": "Salem", "radius_m": RADIUS_M, "fetched": str(date.today()),
                               "source": "© OpenStreetMap contributors (ODbL)", "areas": areas}, indent=1), encoding="utf-8")
    for a in areas:
        print(a)


if __name__ == "__main__":
    main()
