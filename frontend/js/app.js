const tg = window.Telegram.WebApp;
tg.expand();

let currentTrack = null;
let debounceTimer;
const audio = document.getElementById('audio-player');

// Элементы
const feedEl = document.getElementById('feed');
const favoritesEl = document.getElementById('favorites');
const searchInput = document.getElementById('search-input');
const miniPlayer = document.getElementById('mini-player');
const fullPlayer = document.getElementById('full-player');
const navFeed = document.getElementById('nav-feed');
const navFav = document.getElementById('nav-fav');

// Функции API
async function fetchFeed(query = "") {
    const url = query ? `/api/feed?query=${encodeURIComponent(query)}` : '/api/feed';
    const response = await fetch(url);
    return await response.json();
}

async function fetchFavorites() {
    const user = tg.initDataUnsafe.user || { id: 12345 }; // Fallback для тестов
    const response = await fetch(`/api/favorites?telegram_id=${user.id}`);
    return await response.json();
}

async function getStreamUrl(trackId) {
    const response = await fetch(`/api/stream/${trackId}`);
    const data = await response.json();
    return data.stream_url;
}

// Рендеринг
function renderTracks(trackList, container) {
    container.innerHTML = '';
    if (trackList.length === 0) {
        container.innerHTML = '<div class="empty-msg">Ничего не найдено</div>';
        return;
    }
    trackList.forEach(track => {
        const card = document.createElement('div');
        card.className = 'track-card';
        // Обработка разных форматов данных (из API YouTube или из БД)
        const id = track.track_id || track.external_id;
        const cover = track.cover_url || `https://img.youtube.com/vi/${id}/mqdefault.jpg`;
        
        card.innerHTML = `
            <img src="${cover}" alt="${track.title}">
            <div class="track-details">
                <div class="track-title">${track.title}</div>
                <div class="track-artist">${track.artist}</div>
            </div>
            <button class="play-btn">▶️</button>
        `;
        card.onclick = () => playTrack({ ...track, track_id: id, cover_url: cover });
        container.appendChild(card);
    });
}

async function playTrack(track) {
    currentTrack = track;
    updateMiniPlayer(track);
    updateFullPlayer(track);
    
    miniPlayer.classList.remove('hidden');
    
    try {
        const response = await fetch(`/api/stream/${track.track_id}`);
        if (!response.ok) {
            tg.showAlert("Этот трек заблокирован YouTube. Включаем следующий...");
            playNext();
            return;
        }
        const data = await response.json();
        const streamUrl = data.stream_url;
        
        audio.src = streamUrl;
        audio.play();
        
        document.getElementById('play-pause-btn').innerText = '⏸️';
        document.getElementById('mini-play-pause').innerText = '⏸️';
        tg.HapticFeedback.impactOccurred('light');
    } catch (e) {
        console.error("Playback error", e);
        playNext();
    }
}

function playNext() {
    // Находим текущий трек в списке и включаем следующий
    const cards = document.querySelectorAll('.track-card');
    let foundCurrent = false;
    for (let i = 0; i < cards.length; i++) {
        if (foundCurrent) {
            cards[i].click();
            return;
        }
        // Простая проверка по названию, так как у нас нет глобального индекса в этой версии
        if (cards[i].querySelector('.track-title').innerText === currentTrack.title) {
            foundCurrent = true;
        }
    }
    // Если дошли до конца или не нашли - ничего не делаем или включаем первый
    if (cards.length > 0 && foundCurrent) cards[0].click();
}

function updateMiniPlayer(track) {
    document.getElementById('mini-title').innerText = track.title;
    document.getElementById('mini-artist').innerText = track.artist;
    document.getElementById('mini-cover').src = track.cover_url;
}

function updateFullPlayer(track) {
    document.getElementById('title').innerText = track.title;
    document.getElementById('artist').innerText = track.artist;
    document.getElementById('cover').src = track.cover_url;
}

// Навигация
navFeed.onclick = async () => {
    switchTab('feed');
    const tracks = await fetchFeed();
    renderTracks(tracks, feedEl);
};

navFav.onclick = async () => {
    switchTab('favorites');
    const tracks = await fetchFavorites();
    renderTracks(tracks, favoritesEl);
};

function switchTab(tab) {
    if (tab === 'feed') {
        feedEl.classList.remove('hidden');
        favoritesEl.classList.add('hidden');
        navFeed.classList.add('active');
        navFav.classList.remove('active');
    } else {
        feedEl.classList.add('hidden');
        favoritesEl.classList.remove('hidden');
        navFeed.classList.remove('active');
        navFav.classList.add('active');
    }
}

// Поиск с Debounce
searchInput.oninput = () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(async () => {
        const query = searchInput.value;
        switchTab('feed');
        const results = await fetchFeed(query);
        renderTracks(results, feedEl);
    }, 500);
};

// Остальные события
miniPlayer.onclick = (e) => {
    if (e.target.id !== 'mini-play-pause') {
        fullPlayer.classList.remove('hidden');
    }
};

document.getElementById('close-player').onclick = () => {
    fullPlayer.classList.add('hidden');
};

const togglePlay = () => {
    if (audio.paused) {
        audio.play();
        document.getElementById('play-pause-btn').innerText = '⏸️';
        document.getElementById('mini-play-pause').innerText = '⏸️';
    } else {
        audio.pause();
        document.getElementById('play-pause-btn').innerText = '▶️';
        document.getElementById('mini-play-pause').innerText = '▶️';
    }
};

document.getElementById('play-pause-btn').onclick = togglePlay;
document.getElementById('mini-play-pause').onclick = (e) => {
    e.stopPropagation();
    togglePlay();
};

document.getElementById('like-btn').onclick = async () => {
    if (!currentTrack) return;
    const user = tg.initDataUnsafe.user || { id: 12345 };
    
    try {
        const response = await fetch('/api/like', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                telegram_id: user.id,
                track_id: currentTrack.track_id,
                title: currentTrack.title,
                artist: currentTrack.artist,
                stream_url: ""
            })
        });
        if (response.ok) {
            tg.HapticFeedback.notificationOccurred('success');
            document.getElementById('like-btn').classList.add('active');
        }
    } catch (e) { console.error(e); }
};

// Прогресс
audio.ontimeupdate = () => {
    const progress = (audio.currentTime / audio.duration) * 100;
    document.getElementById('progress-bar').value = progress || 0;
    document.getElementById('mini-progress-bar').style.width = `${progress || 0}%`;
    document.getElementById('current-time').innerText = formatTime(audio.currentTime);
    document.getElementById('duration').innerText = formatTime(audio.duration);
};

document.getElementById('progress-bar').oninput = () => {
    const time = (document.getElementById('progress-bar').value / 100) * audio.duration;
    audio.currentTime = time;
};

function formatTime(seconds) {
    if (isNaN(seconds)) return "0:00";
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
}

// Инициализация
(async () => {
    const initialTracks = await fetchFeed();
    renderTracks(initialTracks, feedEl);
})();

