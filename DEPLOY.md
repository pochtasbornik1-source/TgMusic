# Инструкция по развертыванию TgMusic на Railway

Этот проект содержит FastAPI бэкенд и Telegram-бота, которые запускаются одновременно в одном Docker-контейнере.

## 1. Подготовка

1. Создайте аккаунт на [Railway.app](https://railway.app/) (вход через GitHub).
2. В [Supabase](https://supabase.com) создайте табылицы через SQL Editor (скрипты я прислал выше).
3. Получите токен бота в [@BotFather](https://t.me/botfather).

## 2. Развертывание

1. Нажмите **New** -> **GitHub Repo** -> Выберите ваш репозиторий.
2. Railway автоматически увидит `Dockerfile`.
3. Нажмите **Variables** и добавьте настройки:

| Ключ | Значение |
| :--- | :--- |
| `BOT_TOKEN` | Токен от BotFather |
| `SUPABASE_URL` | URL из настроек Supabase |
| `SUPABASE_KEY` | Anon Key из настроек Supabase |
| `JAMENDO_CLIENT_ID` | `54905232` (или ваш личный) |
| `PORT` | `8000` |

## 3. Настройка публичного адреса

1. Перейдите во вкладку **Settings** вашего сервиса на Railway.
2. В разделе **Networking** нажмите **Generate Domain**. Вы получите ссылку вида `https://tgmusic-production.up.railway.app`.
3. Добавьте еще одну переменную окружения:
   - `WEBAPP_URL` = `https://ваш-домен.railway.app/static/index.html`

## 4. Запуск бота

1. В @BotFather пропишите команду `/setwebapp`.
2. Выберите вашего бота.
3. Отправьте ему ссылку: `https://ваш-домен.railway.app/static/index.html`.

## Почему Railway?
- **Без карты:** Если заходить через GitHub и иметь нормальную активность в аккаунте, карту обычно не просят.
- **Docker:** Идеальная поддержка контейнеров.
- **Удобство:** Логи и переменные обновляются мгновенно.