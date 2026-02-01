# Helvetia Meta - Telegram Bot для уникализации креативов

Премиальный Telegram-бот для обработки фото и видео креативов с целью обхода антифрод систем.

## 🛡️ Особенности

- **Фото обработка:** Удаление EXIF, добавление шума, микро-поворот
- **Видео обработка:** Удаление метаданных, изменение битрейта, скорости и цветовой гаммы
- **Очередь обработки:** Защита от перегрузки RAM (2GB VPS)
- **Криптоплатежи:** Интеграция с Cryptomus (USDT, TRX, LTC)
- **Inline UI:** Современный интерфейс без спама сообщениями
- **Приватность:** Файлы удаляются сразу после обработки

## 📋 Требования

- Python 3.10+
- FFmpeg
- Docker и Docker Compose (для продакшена)
- VPS с минимум 2GB RAM

## 🚀 Быстрый старт

### 1. Клонирование и настройка

```bash
git clone <repository>
cd helvetia-meta

# Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Установить зависимости
pip install -r requirements.txt
```

### 2. Конфигурация

Создайте `.env` файл на основе `.env.example`:

```bash
cp .env.example .env
```

Заполните переменные:

```env
# Получить от @BotFather
BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz

# Ваш Telegram User ID (получить от @userinfobot)
ADMIN_ID=123456789

# Cryptomus API (https://cryptomus.com)
CRYPTOMUS_API_KEY=your_api_key
CRYPTOMUS_MERCHANT_ID=your_merchant_id

# Webhook (для продакшена)
WEBHOOK_URL=https://your-domain.com
WEBHOOK_PATH=/webhook
WEBHOOK_PORT=8080

# Баннер (опционально)
BANNER_URL=https://i.imgur.com/your-image.jpg
```

### 3. Запуск в режиме разработки (Polling)

```bash
# Убедитесь что WEBHOOK_URL пустой в .env
python main.py
```

## 🐳 Продакшен деплой (Docker)

### На VPS (Цюрих/Швейцария)

```bash
# 1. Подключиться к VPS
ssh root@your-vps-ip

# 2. Установить Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# 3. Клонировать проект
git clone <repository>
cd helvetia-meta

# 4. Настроить .env
nano .env

# 5. Запустить
docker-compose up -d --build

# 6. Проверить логи
docker-compose logs -f

# 7. Остановить
docker-compose down
```

## 🔧 Архитектура

```
helvetia-meta/
├── config.py              # Конфигурация
├── main.py               # Entry point
├── database/
│   └── models.py         # БД функции (SQLite)
├── services/
│   ├── media_processor.py  # FFmpeg + очередь
│   └── crypto_pay.py       # Cryptomus API
├── handlers/
│   ├── menu.py            # Навигация
│   ├── files.py           # Обработка файлов
│   └── payments.py        # Платежи
├── keyboards/
│   └── builders.py        # Inline клавиатуры
├── Dockerfile
└── docker-compose.yml
```

## 💎 Тарифы

- **Trial:** 3 обработки бесплатно
- **Pro Month:** 15 USDT (30 дней)
- **Pro Lifetime:** 90 USDT (навсегда)

## 🔐 Безопасность

- Файлы удаляются сразу после обработки
- Никакие данные не логируются
- Обработка в изолированной очереди (1 файл за раз)
- Memory limit в Docker (1.5GB)

## 📚 Получение API ключей

### Telegram Bot Token
1. Открыть [@BotFather](https://t.me/BotFather)
2. Отправить `/newbot`
3. Следовать инструкциям
4. Скопировать токен

### Cryptomus API
1. Зарегистрироваться на [cryptomus.com](https://cryptomus.com)
2. Создать Merchant
3. Получить API Key и Merchant ID в настройках
4. Настроить Webhook URL: `https://your-domain.com/payment-webhook`

### Admin ID
1. Открыть [@userinfobot](https://t.me/userinfobot)
2. Отправить любое сообщение
3. Скопировать User ID

## 🛠️ Технологии

- **aiogram 3.x** - Telegram Bot Framework
- **FFmpeg** - Media processing
- **SQLite** - База данных
- **Pillow** - Image processing
- **Cryptomus API** - Crypto payments
- **Docker** - Контейнеризация

Made with 🇨🇭 in Zürich
