const tg = window.Telegram.WebApp;
tg.expand();

let currentTrackIndex = 0;
let tracks = [];
const audio = new Audio();

// Элементы управления
const titleEl = document.getElementById('title');
const artistEl = document.getElementById('artist');
const coverEl = document.getElementById('cover');
const playPauseBtn = document.getElementById('play-pause-btn');
const nextBtn = document.getElementById('next-btn');
const likeBtn = document.getElementById('like-btn');
const progressBar = document.getElementById('progress-bar');
const currentTimeEl = document.getElementById('current-time');
const durationEl = document.getElementById('duration');

async function loadFeed() {
    try {
        const user = tg.initDataUnsafe.user;
        const url = user ? `/api/feed?telegram_id=${user.id}` : '/api/feed';
        const response = await fetch(url);
        tracks = await response.json();
        if (tracks.length > 0) {
            displayTrack(0);
        }
    } catch (e) {
        console.error("Ошибка загрузки ленты", e);
    }
}

function displayTrack(index) {
    const track = tracks[index];
    titleEl.innerText = track.name;
    artistEl.innerText = track.artist_name;
    coverEl.src = track.image || 'https://via.placeholder.com/300';
    audio.src = track.audio;
    
    likeBtn.classList.remove('active');
    
    if (playPauseBtn.innerText === '⏸️') {
        audio.play();
    }
}

playPauseBtn.onclick = () => {
    if (audio.paused) {
        audio.play();
        playPauseBtn.innerText = '⏸️';
    } else {
        audio.pause();
        playPauseBtn.innerText = '▶️';
    }
};

nextBtn.onclick = () => {
    currentTrackIndex = (currentTrackIndex + 1) % tracks.length;
    displayTrack(currentTrackIndex);
};

likeBtn.onclick = async () => {
    const track = tracks[currentTrackIndex];
    const user = tg.initDataUnsafe.user;

    if (!user) {
        tg.showAlert("Ошибка: данные пользователя не найдены");
        return;
    }

    try {
        const response = await fetch('/api/like', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                telegram_id: user.id,
                track_id: track.id,
                title: track.name,
                artist: track.artist_name,
                stream_url: track.audio
            })
        });

        if (response.ok) {
            likeBtn.classList.add('active');
            tg.HapticFeedback.notificationOccurred('success');
        }
    } catch (e) {
        console.error("Ошибка при лайке", e);
    }
};

// Обновление прогресс-бара
audio.ontimeupdate = () => {
    const progress = (audio.currentTime / audio.duration) * 100;
    progressBar.value = progress || 0;
    currentTimeEl.innerText = formatTime(audio.currentTime);
    durationEl.innerText = formatTime(audio.duration);
};

progressBar.oninput = () => {
    const time = (progressBar.value / 100) * audio.duration;
    audio.currentTime = time;
};

function formatTime(seconds) {
    if (isNaN(seconds)) return "0:00";
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
}

// Инициализация
loadFeed();
