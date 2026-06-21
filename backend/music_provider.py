import asyncio
from yt_dlp import YoutubeDL
from typing import List, Dict, Any

async def search_youtube(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Ищет треки через yt-dlp (быстрый парсинг)."""
    ydl_opts = {
        'extract_flat': True,
        'quiet': True,
        'no_warnings': True,
        'default_search': 'ytsearch',
        'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
    }
    
    loop = asyncio.get_event_loop()
    with YoutubeDL(ydl_opts) as ydl:
        results = await loop.run_in_executor(None, lambda: ydl.extract_info(f"ytsearch{limit}:{query}", download=False))
        
    tracks = []
    if 'entries' in results:
        for entry in results['entries']:
            video_id = entry.get("id")
            # Фильтрация: только видео (11 символов), исключаем каналы (UC) и плейлисты (PL, RD, LL)
            if video_id and len(video_id) == 11 and not any(video_id.startswith(p) for p in ['UC', 'PL', 'RD', 'LL']):
                tracks.append({
                    "track_id": video_id,
                    "title": entry.get("title"),
                    "artist": entry.get("uploader", "Unknown Artist"),
                    "cover_url": f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg"
                })
    return tracks

async def get_stream_url(track_id: str) -> str:
    """Получает прямую аудио-ссылку через yt-dlp."""
    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
        'no_warnings': True,
    }
    
    loop = asyncio.get_event_loop()
    with YoutubeDL(ydl_opts) as ydl:
        url = f"https://www.youtube.com/watch?v={track_id}"
        info = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=False))
        return info.get('url')
