"""Payment handlers for Cryptomus integration."""
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import config
from database import models
from services import crypto_pay
from keyboards import builders

router = Router()


class PaymentStates(StatesGroup):
    """States for payment flow."""
    waiting_payment = State()


# Store pending invoices in memory
# In production, use Redis or database
pending_invoices = {}


@router.callback_query(F.data == "buy_month")
async def buy_month_subscription(callback: CallbackQuery, state: FSMContext):
    """Handle monthly subscription purchase."""
    await process_purchase(
        callback=callback,
        state=state,
        sub_type="month",
        amount=config.PRICE_MONTH
    )


@router.callback_query(F.data == "buy_lifetime")
async def buy_lifetime_subscription(callback: CallbackQuery, state: FSMContext):
    """Handle lifetime subscription purchase."""
    await process_purchase(
        callback=callback,
        state=state,
        sub_type="lifetime",
        amount=config.PRICE_LIFETIME
    )


async def process_purchase(
    callback: CallbackQuery,
    state: FSMContext,
    sub_type: str,
    amount: float
):
    """
    Process subscription purchase.

    Args:
        callback: Callback query
        state: FSM context
        sub_type: Subscription type (month/lifetime)
        amount: Price in USDT
    """
    user_id = callback.from_user.id

    # Check if already has active subscription of same type
    sub_status = await models.check_subscription(user_id)
    if sub_status['type'] == sub_type and sub_status['active']:
        await callback.answer(
            "У вас уже активна эта подписка!",
            show_alert=True
        )
        return

    # Create invoice
    order_id = f"{user_id}_{sub_type}_{callback.message.message_id}"

    invoice = await crypto_pay.create_invoice(
        order_id=order_id,
        amount=amount,
        currency="USDT"
    )

    if not invoice:
        await callback.answer(
            "Ошибка создания счета. Попробуйте позже.",
            show_alert=True
        )
        return

    # Save to database
    await models.add_payment(
        user_id=user_id,
        invoice_id=invoice['invoice_id'],
        amount=amount,
        currency="USDT",
        subscription_type=sub_type
    )

    # Store in memory for quick check
    pending_invoices[invoice['invoice_id']] = {
        'user_id': user_id,
        'sub_type': sub_type,
        'callback_message_id': callback.message.message_id
    }

    # Set state
    await state.set_state(PaymentStates.waiting_payment)
    await state.update_data(invoice_id=invoice['invoice_id'])

    # Build payment message
    if sub_type == "month":
        plan_name = "Pro Month"
        plan_emoji = "💎"
    else:
        plan_name = "Pro Lifetime"
        plan_emoji = "♾️"

    text = (
        f"{plan_emoji} <b>Оплата {plan_name}</b>\n\n"
        f"💰 Сумма: {amount} USDT\n"
        f"⏳ Время действия: 60 минут\n\n"
        f"Нажмите кнопку ниже для оплаты.\n"
        f"После оплаты подписка активируется автоматически."
    )

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=builders.payment_keyboard(invoice['url']),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=builders.payment_keyboard(invoice['url']),
            parse_mode="HTML"
        )

    await callback.answer()


@router.callback_query(F.data == "check_payment")
async def check_payment(callback: CallbackQuery, state: FSMContext):
    """Manual payment check."""
    data = await state.get_data()
    invoice_id = data.get('invoice_id')

    if not invoice_id:
        await callback.answer(
            "Счет не найден. Создайте новый.",
            show_alert=True
        )
        return

    # Check payment status
    status = await crypto_pay.check_payment_status(invoice_id)

    if status == 'paid':
        # Update payment in database
        user_id = await models.update_payment_status(invoice_id, 'paid')

        if user_id:
            await state.clear()

            # Remove from pending
            pending_invoices.pop(invoice_id, None)

            # Get subscription info
            sub_status = await models.check_subscription(user_id)

            text = (
                "✅ <b>Оплата успешна!</b>\n\n"
                f"Подписка активирована: {sub_status['type'].upper()}\n"
                "Спасибо за покупку! 🎉"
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

            await callback.answer("Подписка активирована!", show_alert=True)
        else:
            await callback.answer(
                "Ошибка активации. Обратитесь в поддержку.",
                show_alert=True
            )

    elif status == 'pending':
        await callback.answer(
            "Оплата еще не получена. Подождите...",
            show_alert=True
        )

    elif status in ['failed', 'canceled', 'expired']:
        await models.update_payment_status(invoice_id, status)
        await state.clear()
        pending_invoices.pop(invoice_id, None)

        await callback.answer(
            f"Оплата отменена или истекла ({status}). Создайте новый счет.",
            show_alert=True
        )

    else:
        await callback.answer(
            "Не удалось проверить статус. Попробуйте позже.",
            show_alert=True
        )
