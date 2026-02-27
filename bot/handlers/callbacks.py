"""
Callback Query Handlers Module
Handles all inline keyboard callbacks
"""
import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from bot.database import (
    get_user, get_all_mock_tests, get_mock_test, is_premium,
    add_result, get_user_results, get_mock_test_result,
    add_premium_request, get_pending_premium_requests, approve_premium_request,
    add_vocabulary, get_user_vocabulary, update_vocabulary_status,
    get_vocabulary_stats, clear_user_vocabulary, delete_vocabulary,
    get_vocabulary_by_id, update_mock_test, get_all_users, activate_premium
)
from bot.keyboards import (
    get_mock_tests_keyboard, get_premium_plans_keyboard,
    get_analysis_mock_tests_keyboard, get_admin_keyboard,
    get_approve_premium_keyboard, get_vocabulary_main_keyboard,
    get_flashcard_navigation_keyboard, get_main_menu_keyboard,
    get_admin_users_keyboard, get_admin_premium_plan_keyboard
)
from bot.states import VocabularyState, AdminState
from bot.config import config

logger = logging.getLogger(__name__)
router = Router()

# Store temporary data for vocabulary flashcard and premium selection
vocabulary_cache = {}
admin_premium_selection = {}

# ============= Main Menu Callbacks =============

@router.callback_query(F.data == "back_to_menu")
async def callback_back_to_menu(callback: CallbackQuery):
    """Back to main menu callback"""
    await callback.message.answer(
        "Asosiy menyu:",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()

# ============= Admin Users List Callback =============

@router.callback_query(F.data == "admin_select_user_premium")
async def callback_admin_select_user_premium(callback: CallbackQuery):
    """Admin selects user for premium"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    users = get_all_users()
    
    if not users:
        await callback.message.answer(
            "Hali foydalanuvchilar yo'q.",
            reply_markup=get_admin_keyboard()
        )
    else:
        await callback.message.answer(
            "Premium berish uchun foydalanuvchini tanlang:",
            reply_markup=get_admin_users_keyboard(users)
        )
    
    await callback.answer()

# ============= Admin Premium Plan Selection for User =============

@router.callback_query(F.data.startswith("admin_give_premium_"))
async def callback_admin_give_premium(callback: CallbackQuery):
    """Admin selects premium plan for user"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    user_id = int(callback.data.replace("admin_give_premium_", ""))
    user = get_user(user_id)
    
    if not user:
        await callback.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return
    
    # Store selection
    admin_premium_selection[telegram_id] = {'user_id': user_id, 'user_name': f"{user['first_name']} {user['last_name'] or ''}"}
    
    await callback.message.answer(
        f"📱 {user['first_name']} {user['last_name'] or ''} uchun Premium muddatini tanlang:",
        reply_markup=get_admin_premium_plan_keyboard(user_id)
    )
    
    await callback.answer()

@router.callback_query(F.data.startswith("admin_activate_premium_"))
async def callback_admin_activate_premium(callback: CallbackQuery):
    """Admin activates premium for selected user"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    if telegram_id not in admin_premium_selection:
        await callback.answer("Foydalanuvchi tanlanmagan.", show_alert=True)
        return
    
    plan = callback.data.replace("admin_activate_premium_", "")
    days = 30
    plan_text = "1 oy"
    
    if plan == "3_month":
        days = 90
        plan_text = "3 oy"
    elif plan == "1_year":
        days = 365
        plan_text = "1 yil"
    
    user_id = admin_premium_selection[telegram_id]['user_id']
    user_name = admin_premium_selection[telegram_id]['user_name']
    
    # Activate premium
    success = activate_premium(user_id, days)
    
    if success:
        # Clear selection
        del admin_premium_selection[telegram_id]
        
        await callback.message.answer(
            f"✅ {user_name} uchun Premium {plan_text} ga faollashtirildi!",
            reply_markup=get_admin_keyboard()
        )
        
        # Notify user
        try:
            from bot.bot import bot
            await bot.send_message(
                user_id,
                f"🎉 Tabriklaymiz! Sizga Premium {plan_text} taqdim etildi!\n\n"
                f"Endi siz barcha Premium funksiyalardan foydalanishingiz mumkin."
            )
        except:
            pass
    else:
        await callback.answer("Xatolik yuz berdi.", show_alert=True)
    
    await callback.answer()

# ============= Mock Test Callbacks =============

@router.callback_query(F.data.startswith("mock_test_"))
async def callback_mock_test(callback: CallbackQuery, state: FSMContext):
    """Handle mock test selection"""
    telegram_id = callback.from_user.id
    
    # Check if test is locked
    if callback.data.startswith("mock_test_locked_"):
        await callback.answer("Bu mock test Premium foydalanuvchilar uchun.", show_alert=True)
        return
    
    test_id = int(callback.data.replace("mock_test_", ""))
    test = get_mock_test(test_id)
    
    if not test:
        await callback.answer("Test topilmadi.", show_alert=True)
        return
    
    # Check access
    premium = is_premium(telegram_id)
    if not test['is_free'] and not premium:
        await callback.answer("Bu mock test Premium foydalanuvchilar uchun.", show_alert=True)
        return
    
    # Show test info and send file
    file_ids = test['file_id']
    
    if file_ids:
        # Split file IDs (they may be comma-separated for multiple files)
        file_id_list = file_ids.split(',')
        
        try:
            # Send each file
            for fid in file_id_list:
                fid = fid.strip()
                if fid:
                    await callback.bot.send_document(
                        chat_id=telegram_id,
                        document=fid,
                        caption=f"📝 {test['title']}"
                    )
        except Exception as e:
            logger.error(f"Error sending file: {e}")
            await callback.message.answer(
                f"📝 {test['title']}\n\n"
                f"Faylni yuklashda xatolik yuz berdi. Iltimos, qayta urinib ko'ring.",
                reply_markup=get_main_menu_keyboard()
            )
    else:
        await callback.message.answer(
            f"📝 {test['title']}\n\n"
            f"Bu testda siz IELTS bo'yicha bilimlaringizni tekshirishingiz mumkin.\n\n"
            f"Test fayli topilmadi. Iltimos, admin bilan bog'laning.",
            reply_markup=get_main_menu_keyboard()
        )
    
    await callback.answer()

# ============= Premium Callbacks (User) =============

@router.callback_query(F.data.startswith("premium_"))
async def callback_premium_plan(callback: CallbackQuery):
    """Handle premium plan selection"""
    telegram_id = callback.from_user.id
    
    plan = callback.data.replace("premium_", "")
    plan_text = ""
    price = 0
    
    if plan == "1_month":
        plan_text = "1 oy"
        price = config.PREMIUM_1_MONTH
    elif plan == "3_month":
        plan_text = "3 oy"
        price = config.PREMIUM_3_MONTH
    elif plan == "6_month":
        plan_text = "6 oy"
        price = config.PREMIUM_6_MONTH
    elif plan == "1_year":
        plan_text = "1 yil"
        price = config.PREMIUM_1_YEAR
    
    # Add premium request
    add_premium_request(telegram_id, plan_text)
    
    await callback.message.answer(
        f"Siz {plan_text} ta'rifini tanladingiz.\n\n"
        f"Narx: {price} so'm\n\n"
        f"To'lovni tasdiqlash uchun @{config.ADMIN_USERNAME} bilan bog'laning.",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()

# ============= Analysis Callbacks =============

@router.callback_query(F.data.startswith("analyze_test_"))
async def callback_analyze_test(callback: CallbackQuery):
    """Handle analysis of specific test"""
    telegram_id = callback.from_user.id
    
    test_id = int(callback.data.replace("analyze_test_", ""))
    test = get_mock_test(test_id)
    result = get_mock_test_result(telegram_id, test_id)
    
    if not result:
        await callback.answer("Natijalar topilmadi.", show_alert=True)
        return
    
    # Determine strongest and weakest sections
    sections = {
        'reading': result['reading_score'] or 0,
        'listening': result['listening_score'] or 0,
        'grammar': result['grammar_score'] or 0
    }
    
    strongest = max(sections, key=sections.get)
    weakest = min(sections, key=sections.get)
    
    # Generate recommendations
    recommendations = []
    if sections['reading'] < sections['listening']:
        recommendations.append("📖 Reading bo'yicha ko'proq mashq qilish tavsiya etiladi.")
    if sections['listening'] < sections['reading']:
        recommendations.append("👂 Listening bo'yicha ko'proq mashq qilish tavsiya etiladi.")
    if sections['grammar'] < 5:
        recommendations.append("📝 Grammar asoslarini takrorlash tavsiya etiladi.")
    if sections[strongest] > sections[weakest] + 1:
        recommendations.append(f"⭐ {strongest.title()} sizning eng kuchli tomoningiz!")
    
    rec_text = "\n".join(recommendations) if recommendations else "Yaxshi natija! Shunday davom eting!"
    
    section_names_uz = {
        'reading': 'Reading',
        'listening': 'Listening',
        'grammar': 'Grammar'
    }
    
    await callback.message.answer(
        f"📊 {test['title']} - Analiz\n\n"
        f"📈 Umumiy ball: {result['total_score']}\n"
        f"📖 Reading: {sections['reading']}\n"
        f"👂 Listening: {sections['listening']}\n"
        f"📝 Grammar: {sections['grammar']}\n\n"
        f"🏆 Eng kuchli section: {section_names_uz[strongest]}\n"
        f"📉 Eng zaif section: {section_names_uz[weakest]}\n\n"
        f"💡 Tavsiyalar:\n{rec_text}",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()

# ============= Vocabulary Callbacks =============

@router.callback_query(F.data == "vocab_add")
async def callback_vocab_add(callback: CallbackQuery, state: FSMContext):
    """Handle vocabulary add"""
    telegram_id = callback.from_user.id
    
    if not is_premium(telegram_id):
        await callback.answer("Bu bo'lim Premium foydalanuvchilar uchun.", show_alert=True)
        return
    
    await state.set_state(VocabularyState.adding_words)
    
    await callback.message.answer(
        "📝 So'zlar qo'shish\n\n"
        "Istalgan formatda so'zlar yuboring!\n\n"
        "Har bir so'z yangi qatorda bo'lishi kerak."
    )
    await callback.answer()

@router.callback_query(F.data == "vocab_flashcards")
async def callback_vocab_flashcards(callback: CallbackQuery):
    """Handle vocabulary flashcards"""
    telegram_id = callback.from_user.id
    
    if not is_premium(telegram_id):
        await callback.answer("Bu bo'lim Premium foydalanuvchilar uchun.", show_alert=True)
        return
    
    words = get_user_vocabulary(telegram_id)
    
    if not words:
        await callback.answer("Sizda hali so'zlar yo'q. Iltimos, avval so'zlar qo'shing.", show_alert=True)
        return
    
    # Store in cache
    vocabulary_cache[telegram_id] = [dict(w) for w in words]
    
    # Show first word
    word = words[0]
    vocabulary_cache[telegram_id]['current_index'] = 0
    
    await callback.message.answer(
        f"🎴 Flashcard 1/{len(words)}\n\n"
        f"Sizning so'zingiz:\n\n"
        f"👉 {word['word']}\n\n"
        f"Ma'nosini ko'rish uchun tugmani bosing:",
        reply_markup=get_flashcard_navigation_keyboard(0, len(words))
    )
    await callback.answer()

@router.callback_query(F.data.startswith("vocab_"))
async def callback_vocab_navigation(callback: CallbackQuery, state: FSMContext):
    """Handle vocabulary navigation"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in vocabulary_cache:
        await callback.answer("Sessiya tugadi. Qaytadan urinib ko'ring.", show_alert=True)
        return
    
    words = vocabulary_cache[telegram_id]
    current_index = vocabulary_cache.get(telegram_id, {}).get('current_index', 0)
    total_words = len(words)
    
    if callback.data.startswith("vocab_known_"):
        # Mark as known
        idx = int(callback.data.replace("vocab_known_", ""))
        if idx < len(words):
            word_id = words[idx]['id']
            update_vocabulary_status(telegram_id, word_id, True)
        await callback.answer("Bilaman deb belgilandi!")
    
    elif callback.data.startswith("vocab_unknown_"):
        # Mark as unknown
        idx = int(callback.data.replace("vocab_unknown_", ""))
        if idx < len(words):
            word_id = words[idx]['id']
            update_vocabulary_status(telegram_id, word_id, False)
        await callback.answer("Bilmayman deb belgilandi!")
    
    elif callback.data.startswith("vocab_next_"):
        current_index = min(current_index + 1, total_words - 1)
        vocabulary_cache[telegram_id]['current_index'] = current_index
    
    elif callback.data.startswith("vocab_prev_"):
        current_index = max(current_index - 1, 0)
        vocabulary_cache[telegram_id]['current_index'] = current_index
    
    elif callback.data.startswith("vocab_show_meaning_"):
        # Show meaning
        show_meaning = True
    
    elif callback.data == "vocab_back_to_menu":
        await callback.message.answer(
            "📚 Lug'at Yodlash bo'limi",
            reply_markup=get_vocabulary_main_keyboard()
        )
        await callback.answer()
        return
    
    # Refresh the current flashcard
    if current_index < len(words):
        word = words[current_index]
        
        # Check what action was taken
        callback_data = callback.data
        
        # Determine if meaning should be shown
        show_meaning = False
        if callback_data.startswith("vocab_show_meaning_"):
            show_meaning = True
        elif callback_data.startswith("vocab_known_") or callback_data.startswith("vocab_unknown_"):
            show_meaning = False
        elif callback_data.startswith("vocab_next_") or callback_data.startswith("vocab_prev_"):
            show_meaning = False
        
        if show_meaning:
            await callback.message.answer(
                f"🎴 Flashcard {current_index + 1}/{total_words}\n\n"
                f"👉 {word['word']}\n\n"
                f"🇺🇿 {word['translation']}",
                reply_markup=get_flashcard_navigation_keyboard(current_index, total_words, show_meaning=True)
            )
        else:
            await callback.message.answer(
                f"🎴 Flashcard {current_index + 1}/{total_words}\n\n"
                f"Sizning so'zingiz:\n\n"
                f"👉 {word['word']}\n\n"
                f"Tarjimasini ko'rish uchun tugmani bosing:",
                reply_markup=get_flashcard_navigation_keyboard(current_index, total_words, show_meaning=False)
            )
    
    await callback.answer()

@router.callback_query(F.data == "vocab_stats")
async def callback_vocab_stats(callback: CallbackQuery):
    """Handle vocabulary statistics"""
    telegram_id = callback.from_user.id
    
    if not is_premium(telegram_id):
        await callback.answer("Bu bo'lim Premium foydalanuvchilar uchun.", show_alert=True)
        return
    
    stats = get_vocabulary_stats(telegram_id)
    
    if not stats:
        await callback.message.answer(
            "Sizda hali statistika yo'q. Iltimos, avval so'zlar qo'shing.",
            reply_markup=get_vocabulary_main_keyboard()
        )
    else:
        await callback.message.answer(
            f"📈 Lug'at Statistikasi\n\n"
            f"📚 Jami so'zlar: {stats['total_words']}\n"
            f"✅ Bilaman: {stats['known_words']}\n"
            f"❌ Bilmayman: {stats['unknown_words']}\n"
            f"📊 Progress: {stats['progress_percent']:.1f}%",
            reply_markup=get_vocabulary_main_keyboard()
        )
    
    await callback.answer()

@router.callback_query(F.data == "vocab_clear")
async def callback_vocab_clear(callback: CallbackQuery):
    """Handle vocabulary clear"""
    telegram_id = callback.from_user.id
    
    if not is_premium(telegram_id):
        await callback.answer("Bu bo'lim Premium foydalanuvchilar uchun.", show_alert=True)
        return
    
    clear_user_vocabulary(telegram_id)
    
    await callback.message.answer(
        "Barcha so'zlar o'chirildi.",
        reply_markup=get_vocabulary_main_keyboard()
    )
    await callback.answer()

# ============= Admin Callbacks =============

@router.callback_query(F.data == "admin_users")
async def callback_admin_users(callback: CallbackQuery):
    """Handle admin users list"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    users = get_all_users()
    
    users_text = "👥 Foydalanuvchilar ro'yxati:\n\n"
    for user in users[:20]:  # Show first 20
        users_text += f"• {user['first_name']} {user['last_name'] or ''} (@{user['username'] or 'yoq'})\n"
    
    if len(users) > 20:
        users_text += f"\n... va yana {len(users) - 20} ta foydalanuvchi"
    
    await callback.message.answer(
        users_text,
        reply_markup=get_admin_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "admin_premium_requests")
async def callback_admin_premium_requests(callback: CallbackQuery):
    """Handle admin premium requests"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    requests = get_pending_premium_requests()
    
    if not requests:
        await callback.message.answer(
            "Premium so'rovlar yo'q.",
            reply_markup=get_admin_keyboard()
        )
    else:
        await callback.message.answer(
            "💎 Premium so'rovlar",
            reply_markup=get_approve_premium_keyboard(requests[0]['id'])
        )
    
    await callback.answer()

@router.callback_query(F.data.startswith("approve_premium_"))
async def callback_approve_premium(callback: CallbackQuery):
    """Handle premium approval"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    parts = callback.data.split('_')
    days = int(parts[2])
    request_id = int(parts[3])
    
    success = approve_premium_request(request_id)
    
    if success:
        await callback.message.answer(
            f"Premium {days} kun ga faellashtirildi!",
            reply_markup=get_admin_keyboard()
        )
    else:
        await callback.answer("Xatolik yuz berdi.", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("reject_premium_"))
async def callback_reject_premium(callback: CallbackQuery):
    """Handle premium rejection"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    await callback.message.answer(
        "Premium so'ov rad etildi.",
        reply_markup=get_admin_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "admin_mock_tests")
async def callback_admin_mock_tests(callback: CallbackQuery):
    """Handle admin mock tests management"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    from bot.keyboards import get_admin_mock_tests_keyboard
    tests = get_all_mock_tests()
    
    tests_text = "📝 Mock Testlar ro'yxati:\n\n"
    for test in tests:
        status = "✅ Bepul" if test['is_free'] else "💎 Premium"
        tests_text += f"{test['id']}. {test['title']} - {status}\n"
    
    await callback.message.answer(
        tests_text,
        reply_markup=get_admin_mock_tests_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "admin_delete_mock_test_select")
async def callback_admin_delete_mock_test_select(callback: CallbackQuery):
    """Admin selects mock test to delete"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    tests = get_all_mock_tests()
    
    if not tests:
        await callback.message.answer(
            "Mock testlar yo'q.",
            reply_markup=get_admin_keyboard()
        )
    else:
        from bot.keyboards import get_delete_mock_test_keyboard
        await callback.message.answer(
            "O'chirish uchun mock testni tanlang:",
            reply_markup=get_delete_mock_test_keyboard(tests)
        )
    
    await callback.answer()

@router.callback_query(F.data.startswith("delete_mock_test_"))
async def callback_delete_mock_test(callback: CallbackQuery):
    """Delete mock test"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    mock_test_id = int(callback.data.replace("delete_mock_test_", ""))
    
    from bot.database import delete_mock_test
    success = delete_mock_test(mock_test_id)
    
    if success:
        await callback.message.answer(
            "✅ Mock test muvaffaqiyatli o'chirildi!",
            reply_markup=get_admin_keyboard()
        )
    else:
        await callback.answer("Xatolik yuz berdi.", show_alert=True)
    
    await callback.answer()
