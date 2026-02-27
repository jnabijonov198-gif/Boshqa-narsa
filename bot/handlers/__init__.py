"""
Handlers Package
Exports all router handlers
"""
from bot.handlers.main import router as main_router
from bot.handlers.callbacks import router as callbacks_router
from bot.handlers.vocabulary import router as vocabulary_router
from bot.handlers.admin import router as admin_router

# Export all routers
__all__ = [
    'main_router',
    'callbacks_router', 
    'vocabulary_router',
    'admin_router'
]
