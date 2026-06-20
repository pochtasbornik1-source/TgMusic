import os
import httpx
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

JAMENDO_CLIENT_ID = os.getenv("JAMENDO_CLIENT_ID", "56d30cce")
BASE_URL = "https://api.jamendo.com/v3.0"

async def get_popular_tracks(limit: int = 10) -> List[Dict[str, Any]]:
    params = {
        "client_id": JAMENDO_CLIENT_ID,
        "format": "json",
        "limit": limit,
        "order": "popularity_total",
        "include": "musicinfo"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/tracks/", params=params)
        response.raise_for_status()
        return response.json().get("results", [])

async def search_tracks_by_tags(tags: List[str], limit: int = 10) -> List[Dict[str, Any]]:
    """Поиск композиций по вхождению любого из тегов (логическое ИЛИ)."""
    params = {
        "client_id": JAMENDO_CLIENT_ID,
        "format": "json",
        "limit": limit,
        "tagsany": ",".join(tags),  # Заменено 'tags' на 'tagsany'
        "order": "popularity_total"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/tracks/", params=params)
        response.raise_for_status()
        return response.json().get("results", [])