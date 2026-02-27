"""
Vocabulary Handlers Module
Handles vocabulary addition and processing
"""
import logging
from aiogram import Router, F
from aiogram.types import Message

from bot.database import add_vocabulary, get_user_vocabulary, is_premium, get_user
from bot.states import VocabularyState
from bot.keyboards import get_vocabulary_main_keyboard, get_main_menu_keyboard

logger = logging.getLogger(__name__)
router = Router()

@router.message(VocabularyState.adding_words)
async def handle_vocabulary_input(message: Message):
    """Handle vocabulary text input - accepts any format"""
    telegram_id = message.from_user.id
    
    # Check premium
    if not is_premium(telegram_id):
        await message.answer(
            "Bu bo'lim Premium foydalanuvchilar uchun.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    text = message.text.strip()
    
    # Parse vocabulary - accept any format
    lines = text.split('\n')
    added_count = 0
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Try to find separator
        word = ""
        meaning = ""
        
        # Try different separators
        if ' - ' in line:
            parts = line.split(' - ', 1)
            word = parts[0].strip()
            meaning = parts[1].strip() if len(parts) > 1 else ""
        elif ' -' in line:
            parts = line.split('-', 1)
            word = parts[0].strip()
            meaning = parts[1].strip() if len(parts) > 1 else ""
        elif '\t' in line:
            parts = line.split('\t', 1)
            word = parts[0].strip()
            meaning = parts[1].strip() if len(parts) > 1 else ""
        elif ':' in line and 'http' not in line.lower():
            parts = line.split(':', 1)
            word = parts[0].strip()
            meaning = parts[1].strip() if len(parts) > 1 else ""
        else:
            # No separator found - treat entire line as word, meaning is empty
            # But still add it
            word = line
            meaning = ""
        
        # Save word (even if meaning is empty, user can add it later)
        if word:
            add_vocabulary(telegram_id, word, meaning if meaning else "")
            added_count += 1
    
    if added_count > 0:
        await message.answer(
            f"✅ {added_count} ta so'z qo'shildi!",
            reply_markup=get_vocabulary_main_keyboard()
        )
    else:
        await message.answer(
            "So'zlar qo'shilmadi. Iltimos, qayta urinib ko'ring.",
            reply_markup=get_vocabulary_main_keyboard()
        )

# Also handle vocabulary in main state (fallback) - only when it looks like vocabulary
@router.message(F.text.func(lambda text: text and len(text) < 100 and (' - ' in text or ':' in text or '\t' in text)))
async def handle_vocabulary_inline(message: Message):
    """Handle vocabulary text when in main state - only with separators"""
    telegram_id = message.from_user.id
    
    # Check if user is premium
    if not is_premium(telegram_id):
        return
    
    text = message.text.strip()
    
    # Try to parse the input
    word = ""
    meaning = ""
    
    if ' - ' in text:
        parts = text.split(' - ', 1)
        word = parts[0].strip()
        meaning = parts[1].strip() if len(parts) > 1 else ""
    elif ':' in text and 'http' not in text.lower():
        parts = text.split(':', 1)
        word = parts[0].strip()
        meaning = parts[1].strip() if len(parts) > 1 else ""
    elif '\t' in text:
        parts = text.split('\t', 1)
        word = parts[0].strip()
        meaning = parts[1].strip() if len(parts) > 1 else ""
    
    # Save if word exists
    if word and len(word) <= 100:
        add_vocabulary(telegram_id, word, meaning if meaning else "")
        await message.answer(
            f"✅ So'z qo'shildi: {word}",
            reply_markup=get_main_menu_keyboard()
        )
