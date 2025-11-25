import httpx
from fastapi import APIRouter, Query, HTTPException

router = APIRouter()

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

KSA_REGIONS = [
    "Riyadh", "Makkah", "Madinah", "Eastern", "Qassim", "Hail",
    "Tabuk", "Northern Borders", "Jazan", "Najran", "Al Bahah", "Asir", "Al Jawf",
]

def build_overpass_query(region_name: str) -> str:
    # Overpass QL – region-scoped query (amenity=restaurant)
    return f"""
[out:json][timeout:180];
area["ISO3166-1"="SA"][admin_level=2]->.sa;
area(area.sa)["admin_level"="4"]["name"~"^{region_name}$|^.*{region_name}.*$"]->.reg;
(
  node["amenity"="restaurant"](area.reg);
  way["amenity"="restaurant"](area.reg);
  relation["amenity"="restaurant"](area.reg);
);
out tags center;
"""

@router.get("/external/ksa/restaurants")
async def list_ksa_restaurants(region: str | None = Query(None, description="Region name (e.g., Riyadh). If omitted, returns grouped by common KSA regions).")):
    async with httpx.AsyncClient(timeout=180) as client:
        if region:
            q = build_overpass_query(region)
            r = await client.post(OVERPASS_URL, data={"data": q})
            if r.status_code != 200:
                raise HTTPException(502, f"Overpass error: {r.text[:200]}")
            data = r.json().get("elements", [])
            # Normalize to a simple list
            items = []
            for e in data:
                tags = e.get("tags", {})
                lat = e.get("lat") or (e.get("center") or {}).get("lat")
                lon = e.get("lon") or (e.get("center") or {}).get("lon")
                items.append({
                    "osm_id": f"{e.get('type')}/{e.get('id')}",
                    "name": tags.get("name"),
                    "cuisine": tags.get("cuisine"),
                    "phone": tags.get("phone"),
                    "website": tags.get("website"),
                    "opening_hours": tags.get("opening_hours"),
                    "lat": lat, "lon": lon,
                    "raw": tags
                })
            return {"region": region, "count": len(items), "restaurants": items}

        # No region → group by KSA_REGIONS
        grouped = {}
        total = 0
        for reg in KSA_REGIONS:
            q = build_overpass_query(reg)
            r = await client.post(OVERPASS_URL, data={"data": q})
            if r.status_code != 200:
                grouped[reg] = {"error": r.text[:200]}
                continue
            data = r.json().get("elements", [])
            items = []
            for e in data:
                tags = e.get("tags", {})
                lat = e.get("lat") or (e.get("center") or {}).get("lat")
                lon = e.get("lon") or (e.get("center") or {}).get("lon")
                items.append({
                    "osm_id": f"{e.get('type')}/{e.get('id')}",
                    "name": tags.get("name"),
                    "cuisine": tags.get("cuisine"),
                    "phone": tags.get("phone"),
                    "website": tags.get("website"),
                    "opening_hours": tags.get("opening_hours"),
                    "lat": lat, "lon": lon,
                    "raw": tags
                })
            grouped[reg] = {"count": len(items), "restaurants": items}
            total += len(items)

        return {"total_regions": len(KSA_REGIONS), "total_restaurants": total, "by_region": grouped}
