"""Inline keyboard builders for Helvetia Meta bot."""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
import config


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Build main menu inline keyboard."""
    builder = InlineKeyboardBuilder()

    # Row 1: Start uniqualization
    builder.row(
        InlineKeyboardButton(
            text="🪄 Начать уникализацию",
            callback_data="start_process"
        )
    )

    # Row 2: Plans and Profile
    builder.row(
        InlineKeyboardButton(text="💎 Тарифы", callback_data="plans"),
        InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile")
    )

    # Row 3: Support
    builder.row(
        InlineKeyboardButton(
            text="💬 Поддержка / FAQ",
            callback_data="support"
        )
    )

    return builder.as_markup()


def back_keyboard() -> InlineKeyboardMarkup:
    """Build back button keyboard."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")
    )
    return builder.as_markup()


def cancel_keyboard() -> InlineKeyboardMarkup:
    """Build cancel button keyboard."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data="back_to_menu")
    )
    return builder.as_markup()


def plans_keyboard() -> InlineKeyboardMarkup:
    """Build subscription plans keyboard."""
    builder = InlineKeyboardBuilder()

    # Monthly plan
    builder.row(
        InlineKeyboardButton(
            text=f"💎 Pro Month - {config.PRICE_MONTH} USDT",
            callback_data="buy_month"
        )
    )

    # Lifetime plan
    builder.row(
        InlineKeyboardButton(
            text=f"♾️ Pro Lifetime - {config.PRICE_LIFETIME} USDT",
            callback_data="buy_lifetime"
        )
    )

    # Back button
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")
    )

    return builder.as_markup()


def payment_keyboard(payment_url: str) -> InlineKeyboardMarkup:
    """
    Build payment keyboard with pay button and back.

    Args:
        payment_url: URL to payment page
    """
    builder = InlineKeyboardBuilder()

    # Pay button (external link)
    builder.row(
        InlineKeyboardButton(text="💳 Оплатить", url=payment_url)
    )

    # Check payment button
    builder.row(
        InlineKeyboardButton(text="🔄 Проверить оплату", callback_data="check_payment")
    )

    # Back button
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="plans")
    )

    return builder.as_markup()


def profile_keyboard() -> InlineKeyboardMarkup:
    """Build profile keyboard."""
    builder = InlineKeyboardBuilder()

    # Back button
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")
    )

    return builder.as_markup()
