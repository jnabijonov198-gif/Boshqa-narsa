"""
Enzo Academy Telegram Mock Test Bot
Main application entry point
"""
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import config
from bot.database import init_db
from bot.handlers import main_router, callbacks_router, vocabulary_router, admin_router

# Load environment variables
load_dotenv()

# Configure logging 
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def create_bot_and_dp(token: str):
    """Create a bot instance with its own dispatcher"""
    bot = Bot(token=token)
    storage = MemoryStorage()
    dp = Dispatcher(bot=bot, storage=storage)
    
    # Register routers
    dp.include_router(main_router)
    dp.include_router(callbacks_router)
    dp.include_router(vocabulary_router)
    dp.include_router(admin_router)
    
    # Global error handler
    @dp.errors()
    async def error_handler(event):
        logger.error(f"Global xatolik: {event.exception}")
        
    return bot, dp

async def run_bot(bot: Bot, dp: Dispatcher, bot_number: int):
    """Run a single bot instance"""
    logger.info(f"Bot {bot_number} ishga tushmoqda...")
    
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Bot {bot_number} xatolik: {e}")
    finally:
        await bot.session.close()
        logger.info(f"Bot {bot_number} to'xtatildi")

async def on_startup():
    """Startup function"""
    logger.info("Botlar ishga tushmoqda...")
    
    # Initialize database
    init_db()
    logger.info("Database ishga tushdi")
    
    logger.info(f"{len(config.BOT_TOKENS)} ta bot ishga tushdi!")

async def on_shutdown():
    """Shutdown function"""
    logger.info("Botlar to'xtatilmoqda...")

async def main():
    """Main function - runs all bots concurrently"""
    await on_startup()
    
    # Create all bot instances
    tasks = []
    for i, token in enumerate(config.BOT_TOKENS, 1):
        bot, dp = await create_bot_and_dp(token)
        tasks.append(run_bot(bot, dp, i))
    
    # Run all bots concurrently
    try:
        await asyncio.gather(*tasks)
    except Exception as e:
        logger.error(f"Xatolik yuz berdi: {e}")
    finally:
        await on_shutdown()

if __name__ == "__main__":
    asyncio.run(main())
