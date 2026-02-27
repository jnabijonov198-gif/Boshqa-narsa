"""
Keyboard Definitions
Reply and Inline keyboards for the bot
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from bot.config import config

# ============= Reply Keyboards =============

def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Main menu reply keyboard"""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="📝 Mock Testlar"),
        KeyboardButton(text="👑 Premium")
    )
    builder.row(
        KeyboardButton(text="📊 Analiz"),
        KeyboardButton(text="📈 Mening Progressim")
    )
    builder.row(
        KeyboardButton(text="ℹ️ Akademiya haqida")
    )
    return builder.as_markup(resize_keyboard=True)

def get_registration_keyboard() -> ReplyKeyboardMarkup:
    """Registration reply keyboard"""
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True))
    return builder.as_markup(resize_keyboard=True)

def get_back_to_menu_keyboard() -> ReplyKeyboardMarkup:
    """Back to main menu keyboard"""
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="⬅️ Asosiy menyuga qaytish"))
    return builder.as_markup(resize_keyboard=True)

def get_back_keyboard() -> ReplyKeyboardMarkup:
    """Back keyboard"""
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="⬅️ Orqaga"))
    return builder.as_markup(resize_keyboard=True)

# ============= Inline Keyboards =============

def get_ielts_score_keyboard() -> InlineKeyboardMarkup:
    """IELTS target score selection keyboard"""
    builder = InlineKeyboardBuilder()
    scores = ["4.5", "5.0", "5.5", "6.0", "6.5", "7.0", "7.5", "8.0", "8.5", "9.0"]
    for score in scores:
        builder.row(InlineKeyboardButton(text=f"🎯 {score}", callback_data=f"score_target_{score}"))
    return builder.as_markup()

def get_current_score_keyboard() -> InlineKeyboardMarkup:
    """Current IELTS score selection keyboard"""
    builder = InlineKeyboardBuilder()
    scores = ["0", "3.0", "3.5", "4.0", "4.5", "5.0", "5.5", "6.0", "6.5", "7.0"]
    for score in scores:
        builder.row(InlineKeyboardButton(text=f"📊 {score}", callback_data=f"score_current_{score}"))
    return builder.as_markup()

def get_mock_tests_inline_keyboard(tests: list, user_id: int, is_premium: bool = False) -> InlineKeyboardMarkup:
    """Mock tests selection inline keyboard"""
    builder = InlineKeyboardBuilder()
    
    for test in tests:
        test_id = test['id']
        title = test['title']
        is_free = test['is_free']
        
        # Check access
        if is_free or is_premium:
            builder.row(InlineKeyboardButton(
                text=f"📝 {title}",
                callback_data=f"mock_test_{test_id}"
            ))
        else:
            builder.row(InlineKeyboardButton(
                text=f"🔒 {title}",
                callback_data=f"mock_test_locked_{test_id}"
            ))
    
    builder.row(InlineKeyboardButton(text="⬅️ Asosiy menyuga qaytish", callback_data="back_to_menu"))
    return builder.as_markup()

def get_mock_tests_keyboard(tests: list, user_id: int, is_premium: bool = False) -> InlineKeyboardMarkup:
    """Mock tests selection keyboard"""
    return get_mock_tests_inline_keyboard(tests, user_id, is_premium)

def get_premium_plans_keyboard() -> InlineKeyboardMarkup:
    """Premium plans selection keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=f"📅 1 oy — {config.PREMIUM_1_MONTH:,} so'm", callback_data="premium_1_month"))
    builder.row(InlineKeyboardButton(text=f"📅 3 oy — {config.PREMIUM_3_MONTH:,} so'm", callback_data="premium_3_month"))
    builder.row(InlineKeyboardButton(text=f"📅 6 oy — {config.PREMIUM_6_MONTH:,} so'm", callback_data="premium_6_month"))
    builder.row(InlineKeyboardButton(text=f"📅 1 yil — {config.PREMIUM_1_YEAR:,} so'm", callback_data="premium_1_year"))
    builder.row(InlineKeyboardButton(text="⬅️ Asosiy menyuga qaytish", callback_data="back_to_menu"))
    return builder.as_markup()

def get_admin_users_keyboard(users: list) -> InlineKeyboardMarkup:
    """Admin users selection keyboard for premium"""
    builder = InlineKeyboardBuilder()
    
    for user in users:
        user_id = user['telegram_id']
        name = f"{user['first_name']} {user['last_name'] or ''}"
        username = user['username'] or ""
        
        text = f"👤 {name}" + (f" (@{username})" if username else "")
        builder.row(InlineKeyboardButton(
            text=text,
            callback_data=f"admin_give_premium_{user_id}"
        ))
    
    builder.row(InlineKeyboardButton(text="⬅️ Admin panelga qaytish", callback_data="admin_back"))
    return builder.as_markup()

def get_admin_premium_plan_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Admin premium plan selection for user"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(
        text=f"📅 1 oy — {config.PREMIUM_1_MONTH:,} so'm",
        callback_data=f"admin_activate_premium_1_month"
    ))
    builder.row(InlineKeyboardButton(
        text=f"📅 3 oy — {config.PREMIUM_3_MONTH:,} so'm",
        callback_data=f"admin_activate_premium_3_month"
    ))
    builder.row(InlineKeyboardButton(
        text=f"📅 6 oy — {config.PREMIUM_6_MONTH:,} so'm",
        callback_data=f"admin_activate_premium_6_month"
    ))
    builder.row(InlineKeyboardButton(
        text=f"📅 1 yil — {config.PREMIUM_1_YEAR:,} so'm",
        callback_data=f"admin_activate_premium_1_year"
    ))
    builder.row(InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_select_user_premium"))
    return builder.as_markup()

def get_premium_requests_keyboard(requests: list) -> InlineKeyboardMarkup:
    """Premium requests keyboard for admin"""
    builder = InlineKeyboardBuilder()
    
    for req in requests:
        req_id = req['id']
        user_name = f"{req['first_name']} {req['last_name'] or ''}"
        plan = req['selected_plan']
        username = req['username'] or "Yo'q"
        phone = req['phone'] or "Yo'q"
        
        text = f"👤 {user_name} ({username})\n📱 {phone}\n📦 {plan}"
        builder.row(InlineKeyboardButton(
            text=text,
            callback_data=f"premium_req_{req_id}"
        ))
    
    return builder.as_markup()

def get_approve_premium_keyboard(request_id: int) -> InlineKeyboardMarkup:
    """Approve premium request keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(
        text="✅ Premium 30 kun faollashtirish",
        callback_data=f"approve_premium_30_{request_id}"
    ))
    builder.row(InlineKeyboardButton(
        text="✅ Premium 90 kun faollashtirish",
        callback_data=f"approve_premium_90_{request_id}"
    ))
    builder.row(InlineKeyboardButton(
        text="✅ Premium 365 kun faollashtirish",
        callback_data=f"approve_premium_365_{request_id}"
    ))
    builder.row(InlineKeyboardButton(
        text="❌ Rad etish",
        callback_data=f"reject_premium_{request_id}"
    ))
    return builder.as_markup()

def get_analysis_mock_tests_keyboard(tests: list, user_id: int) -> InlineKeyboardMarkup:
    """Mock tests for analysis selection"""
    builder = InlineKeyboardBuilder()
    
    from bot.database import get_user_results
    results = get_user_results(user_id)
    completed_ids = [r['mock_id'] for r in results]
    
    for test in tests:
        if test['id'] in completed_ids:
            builder.row(InlineKeyboardButton(
                text=f"📊 {test['title']}",
                callback_data=f"analyze_test_{test['id']}"
            ))
    
    builder.row(InlineKeyboardButton(text="⬅️ Asosiy menyuga qaytish", callback_data="back_to_menu"))
    return builder.as_markup()

def get_vocabulary_main_keyboard() -> InlineKeyboardMarkup:
    """Vocabulary main menu keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📝 So'zlar qo'shish", callback_data="vocab_add"))
    builder.row(InlineKeyboardButton(text="🎴 Flashcardlar", callback_data="vocab_flashcards"))
    builder.row(InlineKeyboardButton(text="📈 Statistika", callback_data="vocab_stats"))
    builder.row(InlineKeyboardButton(text="🗑️ Barcha so'zlarni o'chirish", callback_data="vocab_clear"))
    builder.row(InlineKeyboardButton(text="⬅️ Asosiy menyuga qaytish", callback_data="back_to_menu"))
    return builder.as_markup()

def get_flashcard_navigation_keyboard(current_index: int, total: int, show_meaning: bool = False) -> InlineKeyboardMarkup:
    """Flashcard navigation keyboard"""
    builder = InlineKeyboardBuilder()
    
    if not show_meaning:
        # Show translation button
        builder.row(InlineKeyboardButton(text="👀 Tarjimasini ko'rish", callback_data=f"vocab_show_meaning_{current_index}"))
    else:
        # Known/Unknown buttons
        builder.row(
            InlineKeyboardButton(text="✅ Bilaman", callback_data=f"vocab_known_{current_index}"),
            InlineKeyboardButton(text="❌ Bilmayman", callback_data=f"vocab_unknown_{current_index}")
        )
    
    # Navigation
    nav_buttons = []
    if current_index > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"vocab_prev_{current_index}"))
    if current_index < total - 1:
        nav_buttons.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"vocab_next_{current_index}"))
    
    if nav_buttons:
        builder.row(*nav_buttons)
    
    builder.row(InlineKeyboardButton(text="🔙 Lug'atga qaytish", callback_data="vocab_back_to_menu"))
    return builder.as_markup()

def get_admin_keyboard() -> InlineKeyboardMarkup:
    """Admin panel keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin_users"))
    builder.row(InlineKeyboardButton(text="💎 Premium berish", callback_data="admin_select_user_premium"))
    builder.row(InlineKeyboardButton(text="📝 Mock Testlar", callback_data="admin_mock_tests"))
    builder.row(InlineKeyboardButton(text="➕ Mock Test qo'shish", callback_data="admin_add_mock_test"))
    builder.row(InlineKeyboardButton(text="❌ Chiqish", callback_data="back_to_menu"))
    return builder.as_markup()

def get_admin_mock_tests_keyboard() -> InlineKeyboardMarkup:
    """Admin mock tests management keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Mock Test qo'shish", callback_data="admin_add_mock_test"))
    builder.row(InlineKeyboardButton(text="🗑️ Mock Test o'chirish", callback_data="admin_delete_mock_test_select"))
    builder.row(InlineKeyboardButton(text="🔙 Admin panelga qaytish", callback_data="admin_back"))
    return builder.as_markup()

def get_delete_mock_test_keyboard(tests: list) -> InlineKeyboardMarkup:
    """Admin select mock test to delete"""
    builder = InlineKeyboardBuilder()
    
    for test in tests:
        test_id = test['id']
        title = test['title']
        builder.row(InlineKeyboardButton(
            text=f"🗑️ {title}",
            callback_data=f"delete_mock_test_{test_id}"
        ))
    
    builder.row(InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_mock_tests"))
    return builder.as_markup()

def get_mock_test_upload_keyboard() -> InlineKeyboardMarkup:
    """Mock test upload options keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✏️ Fayl nomini tahrirlash", callback_data="mock_edit_name"))
    builder.row(InlineKeyboardButton(text="✅ Faylni joylash", callback_data="mock_publish"))
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="mock_cancel"))
    return builder.as_markup()

def get_mock_test_price_keyboard(mock_test_id: int) -> InlineKeyboardMarkup:
    """Set mock test price keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Bepul qilish", callback_data=f"mock_free_{mock_test_id}"))
    builder.row(InlineKeyboardButton(text="💎 Premium qilish", callback_data=f"mock_premium_{mock_test_id}"))
    return builder.as_markup()

def get_confirm_cancel_keyboard() -> InlineKeyboardMarkup:
    """Confirm or cancel keyboard"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Ha", callback_data="confirm_yes"))
    builder.row(InlineKeyboardButton(text="❌ Yo'q", callback_data="confirm_no"))
    return builder.as_markup()
