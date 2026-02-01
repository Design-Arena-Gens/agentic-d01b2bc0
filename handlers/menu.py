"""Menu handlers for inline navigation."""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

import config
from database import models
from keyboards import builders

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Handle /start command."""
    # Register user
    await models.add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )

    # Welcome message
    text = (
        "🛡 <b>Helvetia Meta</b> — Швейцарский стандарт приватности.\n\n"
        "Загрузите креатив, и мы очистим его цифровой след.\n"
        "<i>Логи отключены. Полная конфиденциальность.</i>"
    )

    # Send with banner if configured
    if config.BANNER_URL:
        try:
            await message.answer_photo(
                photo=config.BANNER_URL,
                caption=text,
                reply_markup=builders.main_menu_keyboard(),
                parse_mode="HTML"
            )
            return
        except:
            pass  # Fallback to text message

    # Fallback: text only
    await message.answer(
        text=text,
        reply_markup=builders.main_menu_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    """Return to main menu."""
    await state.clear()

    text = (
        "🛡 <b>Helvetia Meta</b> — Швейцарский стандарт приватности.\n\n"
        "Загрузите креатив, и мы очистим его цифровой след.\n"
        "<i>Логи отключены. Полная конфиденциальность.</i>"
    )

    # Try to edit message
    try:
        if callback.message.photo:
            # If message has photo, update caption
            await callback.message.edit_caption(
                caption=text,
                reply_markup=builders.main_menu_keyboard(),
                parse_mode="HTML"
            )
        else:
            # If text message, update text
            await callback.message.edit_text(
                text=text,
                reply_markup=builders.main_menu_keyboard(),
                parse_mode="HTML"
            )
    except:
        # If edit fails, send new message
        await callback.message.answer(
            text=text,
            reply_markup=builders.main_menu_keyboard(),
            parse_mode="HTML"
        )

    await callback.answer()


@router.callback_query(F.data == "plans")
async def show_plans(callback: CallbackQuery):
    """Show subscription plans."""
    # Get user subscription status
    sub_status = await models.check_subscription(callback.from_user.id)

    text = "💎 <b>Тарифы Helvetia Meta</b>\n\n"

    # Trial info
    text += "🎁 <b>Trial</b> — 3 обработки бесплатно\n"
    if sub_status['type'] == 'trial':
        text += f"<i>Осталось: {sub_status['remaining']} обработок</i>\n\n"
    else:
        text += "\n"

    # Monthly plan
    text += f"💎 <b>Pro Month</b>\n"
    text += f"• Цена: {config.PRICE_MONTH} USDT\n"
    text += f"• Срок: 30 дней\n"
    text += f"• Неограниченные обработки\n\n"

    # Lifetime plan
    text += f"♾️ <b>Pro Lifetime</b>\n"
    text += f"• Цена: {config.PRICE_LIFETIME} USDT\n"
    text += f"• Навсегда\n"
    text += f"• Неограниченные обработки\n\n"

    text += "<i>Принимаем: USDT, TRX, LTC</i>"

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=builders.plans_keyboard(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=builders.plans_keyboard(),
            parse_mode="HTML"
        )

    await callback.answer()


@router.callback_query(F.data == "profile")
async def show_profile(callback: CallbackQuery):
    """Show user profile."""
    user = await models.get_user(callback.from_user.id)
    sub_status = await models.check_subscription(callback.from_user.id)
    stats = await models.get_user_stats(callback.from_user.id)

    # Build profile text
    text = "👤 <b>Ваш профиль</b>\n\n"

    # Subscription info
    if sub_status['type'] == 'lifetime':
        text += "💎 <b>Подписка:</b> Pro Lifetime ♾️\n"
    elif sub_status['type'] == 'month':
        expires = sub_status['expires'].strftime("%d.%m.%Y")
        text += f"💎 <b>Подписка:</b> Pro Month (до {expires})\n"
    elif sub_status['type'] == 'trial':
        text += f"🎁 <b>Подписка:</b> Trial ({sub_status['remaining']} обработок)\n"
    else:
        text += "❌ <b>Подписка:</b> Не активна\n"

    text += "\n"

    # Statistics
    text += "📊 <b>Статистика:</b>\n"
    text += f"• Всего обработано: {stats['total_processed']}\n"
    text += f"• Фото: {stats['photos']}\n"
    text += f"• Видео: {stats['videos']}\n"

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=builders.profile_keyboard(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=builders.profile_keyboard(),
            parse_mode="HTML"
        )

    await callback.answer()


@router.callback_query(F.data == "support")
async def show_support(callback: CallbackQuery):
    """Show support and FAQ."""
    text = (
        "💬 <b>Поддержка Helvetia Meta</b>\n\n"
        "<b>FAQ:</b>\n\n"
        "<b>Q: Какие форматы поддерживаются?</b>\n"
        "A: Фото (JPG, PNG), видео (MP4, MOV) до 50 МБ.\n\n"
        "<b>Q: Как работает уникализация?</b>\n"
        "A: Мы удаляем метаданные, добавляем шум, меняем битрейт и скорость.\n\n"
        "<b>Q: Хранятся ли мои файлы?</b>\n"
        "A: Нет. Файлы удаляются сразу после обработки.\n\n"
        "<b>Q: Как оплатить?</b>\n"
        "A: Через Cryptomus (USDT, TRX, LTC).\n\n"
        "<b>Контакт:</b> @helvetia_support"
    )

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=builders.back_keyboard(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=builders.back_keyboard(),
            parse_mode="HTML"
        )

    await callback.answer()
