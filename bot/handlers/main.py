"""
Main Handlers Module
Registration, Main Menu, and other core handlers
"""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from datetime import datetime

from bot.database import (
    get_user, add_user, update_user_phone, update_user_scores,
    get_all_mock_tests, is_premium, get_users_count
)
from bot.states import RegistrationState, AdminState
from bot.keyboards import (
    get_main_menu_keyboard, get_registration_keyboard,
    get_ielts_score_keyboard, get_current_score_keyboard,
    get_admin_keyboard
)
from bot.config import config

logger = logging.getLogger(__name__)
router = Router()

# ============= Command Handlers =============

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Start command handler"""
    telegram_id = message.from_user.id
    
    # Check if user is admin - show admin menu directly
    if telegram_id in config.ADMIN_IDS:
        await message.answer(
            "🔧 Admin Panel\n\nQuyidagi bo'limlardan birini tanlang:",
            reply_markup=get_admin_keyboard()
        )
        return
    
    # Check if user exists
    user = get_user(telegram_id)
    
    if user:
        # User already registered, show main menu
        await message.answer(
            "Assalomu alaykum! Enzo Academiyasiga yana bir bor xush kelibsiz!",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        # Start registration flow
        await state.set_state(RegistrationState.target_score)
        await message.answer(
            """Assalomu alaykum va Enzo Academiyasiga xush kelibsiz!

Enzo Academiyasi — zamonaviy ta'lim markazi bo'lib, o'quvchilarga sifatli va natijaga yo'naltirilgan ta'lim beradi.

🎓 Yo'nalishlar:
- IELTS tayyorlov kurslari
- General English
- IT asoslari

📚 Darslar online va offline shaklda olib boriladi.
👩‍🎓👨‍🎓 Qizlar va o'g'il bolalar alohida guruhlarda tahsil olishadi.
📊 Har bir o'quvchi doimiy monitoring qilinadi.
📈 Mock testlar orqali real imtihon muhitida tayyorgarlik olib boriladi.

Iltimos, ro'yxatdan o'tish uchun quyidagi savollarga javob bering.""",
            reply_markup=get_main_menu_keyboard()
        )
        
        await message.answer(
            "🎯 Qaysi IELTS ballni maqsad qilgansiz?",
            reply_markup=get_ielts_score_keyboard()
        )

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    """Admin command handler"""
    telegram_id = message.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await message.answer("Sizda ushbu bo'limga ruxsat yo'q.")
        return
    
    users_count = get_users_count()
    
    await message.answer(
        f"""🔧 Admin Panel

👥 Foydalanuvchilar soni: {users_count}

Quyidagi bo'limlardan birini tanlang:""",
        reply_markup=get_admin_keyboard()
    )

# ============= Callback Handlers for Registration =============

@router.callback_query(F.data.startswith("score_target_"))
async def callback_target_score(callback: CallbackQuery, state: FSMContext):
    """Handle target score selection"""
    score = callback.data.replace("score_target_", "")
    await state.update_data(target_score=float(score))
    
    await callback.message.delete()
    await callback.message.answer(
        "📊 Hozirgi IELTS ballingiz nechchi?",
        reply_markup=get_current_score_keyboard()
    )
    
    await state.set_state(RegistrationState.current_score)
    await callback.answer()

@router.callback_query(F.data.startswith("score_current_"))
async def callback_current_score(callback: CallbackQuery, state: FSMContext):
    """Handle current score selection"""
    score = callback.data.replace("score_current_", "")
    await state.update_data(current_score=float(score))
    
    await callback.message.delete()
    await callback.message.answer(
        "📱 Iltimos, telefon raqamingizni yuboring:",
        reply_markup=get_registration_keyboard()
    )
    
    await state.set_state(RegistrationState.phone)
    await callback.answer()

# ============= Message Handlers for Registration =============

@router.message(RegistrationState.phone, F.contact)
async def handle_phone_contact(message: Message, state: FSMContext):
    """Handle phone number contact"""
    telegram_id = message.from_user.id
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    username = message.from_user.username
    phone = message.contact.phone_number
    
    # Get stored data
    data = await state.get_data()
    target_score = data.get('target_score', 5.5)
    current_score = data.get('current_score', 0)
    
    # Add user to database
    success = add_user(
        telegram_id=telegram_id,
        first_name=first_name,
        last_name=last_name,
        username=username,
        phone=phone,
        target_score=target_score,
        current_score=current_score
    )
    
    if success:
        await message.answer(
            "Ro'yxatdan muvaffaqiyatli o'tdingiz! 🎉",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        # User might already exist, try to update
        user = get_user(telegram_id)
        if user:
            update_user_phone(telegram_id, phone)
            update_user_scores(telegram_id, target_score, current_score)
            await message.answer(
                "Ro'yxatdan muvaffaqiyatli o'tdingiz! 🎉",
                reply_markup=get_main_menu_keyboard()
            )
        else:
            await message.answer(
                "Xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring.",
                reply_markup=get_main_menu_keyboard()
            )
    
    await state.clear()

@router.message(RegistrationState.phone)
async def handle_phone_text(message: Message):
    """Handle non-contact message in phone state"""
    await message.answer(
        "Iltimos, telefon raqamingizni yuborish uchun quyidagi tugmani bosing:",
        reply_markup=get_registration_keyboard()
    )

# ============= Main Menu Handlers =============

@router.message(F.text == "📝 Mock Testlar")
async def menu_mock_tests(message: Message):
    """Mock tests menu handler"""
    telegram_id = message.from_user.id
    
    user = get_user(telegram_id)
    if not user:
        await message.answer("Iltimos, avval ro'yxatdan o'ting /start")
        return
    
    tests = get_all_mock_tests()
    premium = is_premium(telegram_id)
    
    from bot.keyboards import get_mock_tests_keyboard
    await message.answer(
        "📝 Mock Testlar ro'yxati:\n\n"
        "✅ - Tugatilgan testlar\n"
        "📝 - Yangi testlar\n"
        "🔒 - Premium testlar",
        reply_markup=get_mock_tests_keyboard(tests, telegram_id, premium)
    )

@router.message(F.text == "👑 Premium")
async def menu_premium(message: Message):
    """Premium menu handler"""
    telegram_id = message.from_user.id
    
    user = get_user(telegram_id)
    if not user:
        await message.answer("Iltimos, avval ro'yxatdan o'ting /start")
        return
    
    from bot.database import is_premium
    premium = is_premium(telegram_id)
    
    if premium:
        from datetime import datetime
        expiry = user['premium_expiry']
        if expiry:
            expiry_date = datetime.fromisoformat(expiry)
            days_left = (expiry_date - datetime.now()).days
            await message.answer(
                f"💎 Siz Premium foydalanuvchisiz!\n\n"
                f"Muddati: {days_left} kun qolgan",
                reply_markup=get_main_menu_keyboard()
            )
    else:
        from bot.keyboards import get_premium_plans_keyboard
        await message.answer(
            "👑 Premium ta'riflar\n\n"
            "Premium foydalanuvchilar barcha mock testlarga "
            "chegirmasiz kirish huquqiga ega bo'ladilar.",
            reply_markup=get_premium_plans_keyboard()
        )

@router.message(F.text == "📊 Analiz")
async def menu_analysis(message: Message):
    """Analysis menu handler"""
    telegram_id = message.from_user.id
    
    user = get_user(telegram_id)
    if not user:
        await message.answer("Iltimos, avval ro'yxatdan o'ting /start")
        return
    
    from bot.database import get_user_results
    results = get_user_results(telegram_id)
    
    if not results:
        await message.answer(
            "Siz hali hech qanday mock test ishlamagansiz.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    from bot.keyboards import get_analysis_mock_tests_keyboard
    tests = get_all_mock_tests()
    
    await message.answer(
        "Qaysi mock testni analiz qilmoqchisiz?",
        reply_markup=get_analysis_mock_tests_keyboard(tests, telegram_id)
    )

@router.message(F.text == "📈 Mening Progressim")
async def menu_progress(message: Message):
    """Progress menu handler"""
    telegram_id = message.from_user.id
    
    user = get_user(telegram_id)
    if not user:
        await message.answer("Iltimos, avval ro'yxatdan o'ting /start")
        return
    
    from bot.database import get_user_stats
    stats = get_user_stats(telegram_id)
    
    target_score = user['target_score'] or 0
    highest_score = stats['highest_score'] or 0
    remaining = target_score - highest_score
    
    # Build last 5 results text
    last_5_text = ""
    for i, result in enumerate(stats['last_5_results'], 1):
        last_5_text += f"{i}. {result['mock_title']}: {result['total_score']}\n"
    
    if remaining > 0:
        progress_text = f"""🎯 Maqsad balingiz: {target_score}
🏆 Eng yuqori natijangiz: {highest_score}
📉 Maqsadgacha qolgan ball: {remaining}

Siz maqsadingizga juda yaqinlashyapsiz! Harakatni davom ettiring 💪"""
    else:
        progress_text = f"""🎉 Tabriklaymiz!
Siz maqsad qilgan balingizga yetdingiz yoki undan oshdingiz!

Endi yanada yuqori natijalarni maqsad qiling 🚀"""
    
    await message.answer(
        f"""📈 Sizning Progressingiz

📊 Ishlangan mock testlar soni: {stats['total_tests']}
🏆 Eng yuqori ball: {highest_score}
📈 O'rtacha ball: {stats['average_score']}

📝 So'nggi 5 natija:
{last_5_text}

{progress_text}""",
        reply_markup=get_main_menu_keyboard()
    )

@router.message(F.text == "ℹ️ Akademiya haqida")
async def menu_about(message: Message):
    """About academy menu handler"""
    await message.answer(
        """Enzo Academiyasi — zamonaviy ta'lim markazi.

Bizning asosiy maqsadimiz — o'quvchilarni yuqori natijaga olib chiqish va ularning kelajagiga mustahkam poydevor yaratish.

Biz taklif qilamiz:
✔️ Kuchli IELTS tayyorlov
✔️ Real imtihon darajasidagi mock testlar
✔️ Professional ustozlar
✔️ Individual yondashuv
✔️ Doimiy natija nazorati

Darslar online va offline shaklda mavjud.
Guruhlar alohida tashkil qilinadi.

📞 Murojaat uchun: +998889977746""",
        reply_markup=get_main_menu_keyboard()
    )

@router.message(F.text == "⬅️ Asosiy menyuga qaytish")
async def menu_back_to_main(message: Message):
    """Back to main menu handler"""
    telegram_id = message.from_user.id
    
    # Check if admin
    if telegram_id in config.ADMIN_IDS:
        await message.answer(
            "🔧 Admin Panel:",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            "Asosiy menyu:",
            reply_markup=get_main_menu_keyboard()
        )

@router.message(F.text == "⬅️ Orqaga")
async def menu_back(message: Message):
    """Back handler"""
    telegram_id = message.from_user.id
    
    # Check if admin
    if telegram_id in config.ADMIN_IDS:
        await message.answer(
            "🔧 Admin Panel:",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            "Asosiy menyu:",
            reply_markup=get_main_menu_keyboard()
        )
