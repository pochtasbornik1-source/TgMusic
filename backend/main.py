import os
import sys
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import Optional
import uvicorn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from backend.database import supabase
from backend.music_provider import get_popular_tracks, search_tracks_by_tags
from bot.main import bot, dp

@asynccontextmanager
async def lifespan(app: FastAPI):
    polling_task = None
    if bot:
        await bot.delete_webhook(drop_pending_updates=True)
        polling_task = asyncio.create_task(dp.start_polling(bot, handle_signals=False))
    yield
    if polling_task:
        polling_task.cancel()
        try:
            await bot.session.close()
        except Exception:
            pass

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class LikeRequest(BaseModel):
    telegram_id: int
    track_id: str
    title: str
    artist: str
    stream_url: str

FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/")
async def root_redirect():
    return RedirectResponse(url="/static/index.html")

@app.get("/api/health")
async def health_check():
    return {"status": "ok"}

@app.get("/api/feed")
async def get_feed(telegram_id: Optional[int] = None, limit: int = 20):
    try:
        if telegram_id:
            user_res = supabase.table("users").select("id").eq("telegram_id", telegram_id).execute()
            if user_res.data:
                user_uuid = user_res.data[0]["id"]
                query = supabase.table("user_likes").select("tracks(tags)").eq("user_id", user_uuid).execute()
                
                user_tags = []
                for item in query.data:
                    if item.get("tracks") and item["tracks"].get("tags"):
                        user_tags.extend(item["tracks"]["tags"])
                
                if user_tags:
                    from collections import Counter
                    common_tags = [tag for tag, count in Counter(user_tags).most_common(3)]
                    recommended_tracks = await search_tracks_by_tags(tags=common_tags, limit=limit)
                    if recommended_tracks:
                        return recommended_tracks

        return await get_popular_tracks(limit=limit)
        
    except Exception as e:
        print(f"Recommendation error: {e}")
        return await get_popular_tracks(limit=limit)

@app.post("/api/like")
async def like_track(data: LikeRequest):
    try:
        user_res = supabase.table("users").select("id").eq("telegram_id", data.telegram_id).execute()
        if not user_res.data:
            user_res = supabase.table("users").insert({"telegram_id": data.telegram_id}).execute()
        user_uuid = user_res.data[0]["id"]

        track_res = supabase.table("tracks").select("id").eq("external_id", data.track_id).execute()
        if not track_res.data:
            track_res = supabase.table("tracks").insert({
                "external_id": data.track_id,
                "title": data.title,
                "artist": data.artist,
                "stream_url": data.stream_url
            }).execute()
        track_uuid = track_res.data[0]["id"]

        supabase.table("user_likes").upsert({
            "user_id": user_uuid,
            "track_id": track_uuid
        }).execute()

        return {"status": "success", "message": "Track liked"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=False)