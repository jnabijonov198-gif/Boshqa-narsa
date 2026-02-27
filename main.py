"""
Enzo Academy Telegram Bot - Main Entry Point
"""
import asyncio
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import and run the bot
from bot.bot import main, on_startup, on_shutdown

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
