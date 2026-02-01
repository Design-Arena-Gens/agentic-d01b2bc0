# Helvetia Meta - Структура проекта

## 📁 Полная структура

```
helvetia-meta/
├── .env.example              # Пример конфигурации
├── .gitignore               # Git ignore файл
├── .dockerignore            # Docker ignore файл
├── config.py                # Конфигурация приложения
├── main.py                  # Главный файл запуска бота
├── requirements.txt         # Python зависимости
├── Dockerfile               # Docker образ
├── docker-compose.yml       # Docker Compose конфигурация
├── README.md               # Документация
├── vercel.json             # Vercel конфигурация
│
├── database/               # База данных
│   ├── __init__.py
│   └── models.py          # SQLite модели и функции
│
├── services/              # Бизнес-логика
│   ├── __init__.py
│   ├── media_processor.py # FFmpeg обработка + очередь
│   └── crypto_pay.py      # Cryptomus API интеграция
│
├── handlers/              # Telegram обработчики
│   ├── __init__.py
│   ├── menu.py           # Главное меню и навигация
│   ├── files.py          # Обработка файлов
│   └── payments.py       # Платежи
│
├── keyboards/            # Inline клавиатуры
│   ├── __init__.py
│   └── builders.py       # Генераторы клавиатур
│
├── web/                  # Веб-интерфейс (Vercel)
│   └── index.html       # Landing page
│
├── data/                 # Создается автоматически
│   └── helvetia.db      # SQLite база данных
│
└── temp/                 # Создается автоматически
    └── (временные файлы)
```

## 🔧 Модули

### Часть 1: Конфигурация
- **config.py**: Загрузка .env, настройки путей
- **.env.example**: Шаблон переменных окружения

### Часть 2: База данных
- **database/models.py**: 
  - `init_db()`: Инициализация таблиц
  - `add_user()`: Добавление пользователя
  - `check_subscription()`: Проверка подписки
  - `use_process()`: Использование обработки
  - `activate_subscription()`: Активация подписки
  - `add_payment()`: Создание платежа
  - `update_payment_status()`: Обновление статуса
  - `add_processing_record()`: История обработок
  - `get_user_stats()`: Статистика пользователя

### Часть 3: Медиа обработка
- **services/media_processor.py**:
  - `process_photo()`: Обработка фото с EXIF, шумом, поворотом
  - `process_video()`: FFmpeg обработка видео
  - `worker()`: Фоновый воркер очереди
  - `enqueue_processing()`: Добавление в очередь
  - `cleanup_temp_files()`: Очистка временных файлов

### Часть 4: Платежи
- **services/crypto_pay.py**:
  - `generate_sign()`: Генерация подписи
  - `verify_webhook_signature()`: Проверка webhook
  - `create_invoice()`: Создание счета
  - `check_payment_status()`: Проверка статуса
  - `get_subscription_type_from_amount()`: Определение тарифа

### Часть 5: Обработчики
- **handlers/menu.py**:
  - `/start` команда
  - Главное меню
  - Тарифы
  - Профиль
  - Поддержка

- **handlers/files.py**:
  - Прием фото
  - Прием видео
  - Обработка через очередь
  - Отправка результата

- **handlers/payments.py**:
  - Покупка месячной подписки
  - Покупка lifetime подписки
  - Проверка оплаты
  - Webhook обработка

- **keyboards/builders.py**:
  - `main_menu_keyboard()`: Главное меню
  - `plans_keyboard()`: Тарифы
  - `payment_keyboard()`: Оплата
  - `profile_keyboard()`: Профиль
  - `back_keyboard()`: Назад
  - `cancel_keyboard()`: Отмена

### Часть 6: Деплой
- **Dockerfile**: Python 3.10 + FFmpeg
- **docker-compose.yml**: Ограничение 1.5GB RAM
- **vercel.json**: Конфигурация для веб-интерфейса
- **web/index.html**: Landing page

## 🚀 Запуск

### Локально (Development)
```bash
python main.py
```

### Docker (Production)
```bash
docker-compose up -d --build
```

### Vercel (Landing page)
```bash
vercel deploy --prod
```

## 📊 Потоки данных

### Обработка файла
```
User → Telegram → handlers/files.py 
     → check_subscription() 
     → enqueue_processing() 
     → Queue → worker() 
     → process_photo/video() 
     → FFmpeg 
     → Result → User
     → Cleanup
```

### Платеж
```
User → handlers/payments.py 
     → create_invoice() 
     → Cryptomus API 
     → Payment URL → User
     → Webhook → payment_webhook_handler() 
     → update_payment_status() 
     → activate_subscription() 
     → Notify User
```

## 🔐 Безопасность

- **Memory limit**: 1.5GB в Docker
- **Queue**: Только 1 FFmpeg процесс
- **Cleanup**: Файлы удаляются сразу
- **Signature verification**: Webhook подписи
- **No logs**: Логи отключены

## 🌐 Deployment URLs

- **Landing page**: https://agentic-d01b2bc0.vercel.app
- **Telegram bot**: @helvetia_meta_bot (настроить в BotFather)
- **Webhook**: https://your-vps-domain.com/webhook
- **Payment webhook**: https://your-vps-domain.com/payment-webhook
