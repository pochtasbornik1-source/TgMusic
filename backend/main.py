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
from backend.music_provider import search_youtube, get_stream_url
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
async def get_feed(query: str = "popular music", limit: int = 20):
    try:
        return await search_youtube(query, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stream/{track_id}")
async def stream_track(track_id: str):
    try:
        url = await get_stream_url(track_id)
        return {"stream_url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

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

@app.get("/api/favorites")
async def get_favorites(telegram_id: int):
    try:
        # Получаем UUID пользователя по его telegram_id
        user_res = supabase.table("users").select("id").eq("telegram_id", telegram_id).execute()
        if not user_res.data:
            return []
        
        user_uuid = user_res.data[0]["id"]

        # Запрос: выбираем все треки, связанные с этим пользователем через user_likes
        # Используем синтаксис Supabase для Join: select("tracks(*)")
        res = supabase.table("user_likes") \
            .select("tracks(*)") \
            .eq("user_id", user_uuid) \
            .execute()

        # Форматируем результат, чтобы вернуть плоский список объектов треков
        favorites = [item["tracks"] for item in res.data if item.get("tracks")]
        return favorites
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=False)