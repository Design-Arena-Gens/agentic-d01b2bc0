"""File processing handlers."""
import os
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import config
from database import models
from services import media_processor
from keyboards import builders

router = Router()


class FileStates(StatesGroup):
    """States for file processing flow."""
    waiting_for_file = State()
    processing = State()


@router.callback_query(F.data == "start_process")
async def start_process(callback: CallbackQuery, state: FSMContext):
    """Start file processing flow."""
    # Check subscription
    sub_status = await models.check_subscription(callback.from_user.id)

    if not sub_status['active']:
        text = (
            "❌ <b>Нет активной подписки</b>\n\n"
            "Ваш Trial исчерпан или подписка истекла.\n"
            "Пожалуйста, приобретите подписку в разделе 'Тарифы'."
        )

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
        return

    # Show instructions
    text = (
        "📤 <b>Загрузка файла</b>\n\n"
        "Отправьте мне файл для уникализации:\n\n"
        "✅ Фото: JPG, PNG\n"
        "✅ Видео: MP4, MOV (до 50 МБ)\n\n"
        "<i>После обработки файл будет удален с сервера.</i>"
    )

    if sub_status['type'] == 'trial':
        text += f"\n\n🎁 Trial: осталось {sub_status['remaining']} обработок"

    # Check queue size
    queue_size = media_processor.get_queue_size()
    if queue_size > 0:
        text += f"\n\n⏳ В очереди: {queue_size} файлов"

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=builders.cancel_keyboard(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            text=text,
            reply_markup=builders.cancel_keyboard(),
            parse_mode="HTML"
        )

    await state.set_state(FileStates.waiting_for_file)
    await callback.answer()


@router.message(FileStates.waiting_for_file, F.photo)
async def handle_photo(message: Message, state: FSMContext):
    """Handle photo file."""
    # Check subscription again
    if not await models.use_process(message.from_user.id):
        await message.answer(
            "❌ Лимит обработок исчерпан. Приобретите подписку.",
            reply_markup=builders.plans_keyboard()
        )
        await state.clear()
        return

    # Get largest photo
    photo = message.photo[-1]

    # Check file size
    if photo.file_size > config.MAX_FILE_SIZE:
        await message.answer(
            "❌ Файл слишком большой. Максимум 50 МБ.",
            reply_markup=builders.cancel_keyboard()
        )
        return

    # Download file
    file = await message.bot.get_file(photo.file_id)
    file_path = config.TEMP_DIR / f"input_{message.from_user.id}_{message.message_id}.jpg"

    await message.bot.download_file(file.file_path, file_path)

    # Send processing message
    processing_msg = await message.answer(
        "⚙️ Обработка фото... Пожалуйста, подождите.",
        reply_markup=builders.cancel_keyboard()
    )

    await state.set_state(FileStates.processing)

    # Process file via queue
    async def on_complete(result_path: str):
        """Callback when processing is complete."""
        if result_path and os.path.exists(result_path):
            try:
                # Send result
                result_file = FSInputFile(result_path)
                await message.answer_photo(
                    photo=result_file,
                    caption="✅ Готово! Фото уникализировано.",
                    reply_markup=builders.main_menu_keyboard()
                )

                # Delete processing message
                try:
                    await processing_msg.delete()
                except:
                    pass

                # Save to history
                await models.add_processing_record(
                    user_id=message.from_user.id,
                    file_type='photo',
                    file_size=photo.file_size
                )

            except Exception as e:
                await message.answer(
                    f"❌ Ошибка отправки: {e}",
                    reply_markup=builders.main_menu_keyboard()
                )
            finally:
                # Cleanup
                try:
                    os.remove(result_path)
                except:
                    pass
        else:
            await message.answer(
                "❌ Ошибка обработки. Попробуйте другой файл.",
                reply_markup=builders.main_menu_keyboard()
            )

        await state.clear()

    # Enqueue
    await media_processor.enqueue_processing(
        file_type='photo',
        input_path=str(file_path),
        callback=on_complete
    )


@router.message(FileStates.waiting_for_file, F.video | F.document)
async def handle_video(message: Message, state: FSMContext):
    """Handle video file."""
    # Check subscription again
    if not await models.use_process(message.from_user.id):
        await message.answer(
            "❌ Лимит обработок исчерпан. Приобретите подписку.",
            reply_markup=builders.plans_keyboard()
        )
        await state.clear()
        return

    # Get video file
    if message.video:
        video = message.video
        file_id = video.file_id
        file_size = video.file_size
        mime = video.mime_type or ""
    elif message.document:
        video = message.document
        file_id = video.file_id
        file_size = video.file_size
        mime = video.mime_type or ""

        # Check if it's a video
        if not (mime.startswith('video/') or video.file_name.lower().endswith(('.mp4', '.mov'))):
            await message.answer(
                "❌ Поддерживаются только видео файлы (MP4, MOV).",
                reply_markup=builders.cancel_keyboard()
            )
            return
    else:
        return

    # Check file size
    if file_size > config.MAX_FILE_SIZE:
        await message.answer(
            "❌ Файл слишком большой. Максимум 50 МБ.",
            reply_markup=builders.cancel_keyboard()
        )
        return

    # Download file
    file = await message.bot.get_file(file_id)
    file_path = config.TEMP_DIR / f"input_{message.from_user.id}_{message.message_id}.mp4"

    await message.bot.download_file(file.file_path, file_path)

    # Send processing message
    queue_size = media_processor.get_queue_size()
    queue_info = f"\n⏳ Позиция в очереди: {queue_size + 1}" if queue_size > 0 else ""

    processing_msg = await message.answer(
        f"⚙️ Обработка видео... Это может занять несколько минут.{queue_info}",
        reply_markup=builders.cancel_keyboard()
    )

    await state.set_state(FileStates.processing)

    # Process file via queue
    async def on_complete(result_path: str):
        """Callback when processing is complete."""
        if result_path and os.path.exists(result_path):
            try:
                # Send result
                result_file = FSInputFile(result_path)
                await message.answer_video(
                    video=result_file,
                    caption="✅ Готово! Видео уникализировано.",
                    reply_markup=builders.main_menu_keyboard()
                )

                # Delete processing message
                try:
                    await processing_msg.delete()
                except:
                    pass

                # Save to history
                await models.add_processing_record(
                    user_id=message.from_user.id,
                    file_type='video',
                    file_size=file_size
                )

            except Exception as e:
                await message.answer(
                    f"❌ Ошибка отправки: {e}",
                    reply_markup=builders.main_menu_keyboard()
                )
            finally:
                # Cleanup
                try:
                    os.remove(result_path)
                except:
                    pass
        else:
            await message.answer(
                "❌ Ошибка обработки. Попробуйте другой файл.",
                reply_markup=builders.main_menu_keyboard()
            )

        await state.clear()

    # Enqueue
    await media_processor.enqueue_processing(
        file_type='video',
        input_path=str(file_path),
        callback=on_complete
    )


@router.message(FileStates.waiting_for_file)
async def handle_wrong_file(message: Message):
    """Handle unsupported file type."""
    await message.answer(
        "❌ Неподдерживаемый формат.\n\n"
        "Отправьте фото (JPG, PNG) или видео (MP4, MOV).",
        reply_markup=builders.cancel_keyboard()
    )
