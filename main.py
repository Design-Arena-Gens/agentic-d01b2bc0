"""Main entry point for Helvetia Meta bot."""
import asyncio
import logging
from aiohttp import web

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

import config
from database import models
from services import media_processor, crypto_pay
from handlers import menu, files, payments

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Initialize bot and dispatcher
bot = Bot(
    token=config.BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()


# Register routers
dp.include_router(menu.router)
dp.include_router(payments.router)
dp.include_router(files.router)


async def on_startup():
    """Startup handler."""
    logger.info("Starting Helvetia Meta bot...")

    # Initialize database
    await models.init_db()
    logger.info("Database initialized")

    # Initialize media processor queue
    media_processor.init_queue()
    logger.info("Media processor queue initialized")

    # Start worker
    asyncio.create_task(media_processor.worker())
    logger.info("Media processor worker started")

    # Start cleanup task
    asyncio.create_task(cleanup_scheduler())
    logger.info("Cleanup scheduler started")

    # Set webhook if configured
    if config.WEBHOOK_URL:
        webhook_url = f"{config.WEBHOOK_URL}{config.WEBHOOK_PATH}"
        await bot.set_webhook(webhook_url, drop_pending_updates=True)
        logger.info(f"Webhook set: {webhook_url}")
    else:
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Webhook deleted (polling mode)")


async def on_shutdown():
    """Shutdown handler."""
    logger.info("Shutting down...")
    await bot.session.close()


async def cleanup_scheduler():
    """Periodic cleanup task."""
    while True:
        try:
            await asyncio.sleep(3600)  # Run every hour
            await media_processor.cleanup_temp_files()
            logger.info("Cleanup completed")
        except Exception as e:
            logger.error(f"Cleanup error: {e}")


# Webhook handler
async def payment_webhook_handler(request: web.Request):
    """Handle Cryptomus payment webhooks."""
    try:
        data = await request.json()

        # Verify signature
        signature = request.headers.get('sign', '')
        if not crypto_pay.verify_webhook_signature(data, signature):
            logger.warning("Invalid webhook signature")
            return web.Response(status=403)

        # Process payment
        invoice_id = data.get('uuid')
        status = data.get('status')

        if not invoice_id or not status:
            logger.warning("Missing invoice_id or status in webhook")
            return web.Response(status=400)

        # Update payment status
        user_id = await models.update_payment_status(invoice_id, status)

        if user_id and status == 'paid':
            # Notify user
            try:
                sub_status = await models.check_subscription(user_id)
                await bot.send_message(
                    user_id,
                    f"✅ Оплата получена!\n\n"
                    f"Подписка активирована: {sub_status['type'].upper()}"
                )
            except Exception as e:
                logger.error(f"Failed to notify user {user_id}: {e}")

        return web.Response(status=200)

    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return web.Response(status=500)


async def main():
    """Main function."""
    # Run startup
    await on_startup()

    if config.WEBHOOK_URL:
        # Webhook mode
        app = web.Application()

        # Setup webhook handler
        webhook_handler = SimpleRequestHandler(
            dispatcher=dp,
            bot=bot
        )
        webhook_handler.register(app, path=config.WEBHOOK_PATH)

        # Setup payment webhook
        app.router.add_post('/payment-webhook', payment_webhook_handler)

        # Setup application
        setup_application(app, dp, bot=bot)

        # Run web server
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', config.WEBHOOK_PORT)
        await site.start()

        logger.info(f"Webhook server started on port {config.WEBHOOK_PORT}")

        # Keep running
        try:
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()
            await on_shutdown()
    else:
        # Polling mode
        try:
            await dp.start_polling(bot)
        finally:
            await on_shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
