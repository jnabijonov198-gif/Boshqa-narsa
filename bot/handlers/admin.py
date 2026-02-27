"""
Admin Handlers Module
Handles admin panel and mock test upload
"""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, Document
from aiogram.fsm.context import FSMContext
from datetime import datetime

from bot.config import config
from bot.database import add_mock_test, update_mock_test, get_mock_test
from bot.states import AdminState
from bot.keyboards import (
    get_admin_keyboard, get_mock_test_upload_keyboard,
    get_mock_test_price_keyboard, get_main_menu_keyboard
)

logger = logging.getLogger(__name__)
router = Router()

# Temporary storage for mock test upload - supports multiple files
mock_test_temp_storage = {}

@router.callback_query(F.data == "admin_add_mock_test")
async def callback_admin_add_mock_test(callback: CallbackQuery, state: FSMContext):
    """Handle adding new mock test"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    # Reset temp storage for new upload
    mock_test_temp_storage[telegram_id] = {
        'files': [],
        'title': '',
        'waiting_for_title': False
    }
    
    await state.set_state(AdminState.uploading_mock_test)
    
    await callback.message.edit_text(
        "Iltimos, mock test fayllarini yuboring.\n\n"
        "Bir nechta fayl (Listening, Reading, Writing) birga yuborishingiz mumkin.\n\n"
        "Qo'llab-quvvatlanadigan formatlar: PDF, DOCX, TXT, HTML, RAR, ZIP\n\n"
        "Fayllarni yuborgandan so'ng, test nomini kiriting."
    )
    await callback.answer()

@router.message(AdminState.uploading_mock_test, F.document)
async def handle_mock_test_upload(message: Message, state: FSMContext):
    """Handle mock test file upload"""
    telegram_id = message.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await message.answer("Sizda ushbu bo'limga ruxsat yo'q.")
        return
    
    if telegram_id not in mock_test_temp_storage:
        mock_test_temp_storage[telegram_id] = {
            'files': [],
            'title': '',
            'waiting_for_title': False
        }
    
    document = message.document
    file_id = document.file_id
    file_name = document.file_name or "Untitled"
    
    # Check file type - allow PDF, DOCX, TXT, HTML, RAR, ZIP
    allowed_types = [
        'application/pdf', 
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 
        'text/plain',
        'application/html',
        'application/x-rar-compressed',
        'application/vnd.rar',
        'application/zip',
        'application/x-zip-compressed'
    ]
    
    # Also check by extension
    allowed_extensions = ['.pdf', '.docx', '.txt', '.html', '.rar', '.zip']
    file_ext = '.' + file_name.split('.')[-1].lower() if '.' in file_name else ''
    
    if document.mime_type not in allowed_types and file_ext not in allowed_extensions:
        await message.answer(
            "Noto'g'ri fayl formati. Iltimos, PDF, DOCX, TXT, HTML, RAR yoki ZIP fayl yuboring."
        )
        return
    
    # Add file to storage
    mock_test_temp_storage[telegram_id]['files'].append({
        'file_id': file_id,
        'file_name': file_name
    })
    
    files_count = len(mock_test_temp_storage[telegram_id]['files'])
    
    await message.answer(
        f"✅ Fayl qabul qilindi: {file_name}\n"
        f"Jami fayllar: {files_count}\n\n"
        "Yana fayl qo'shish uchun yuboring, yoki test nomini kiriting."
    )

@router.message(AdminState.uploading_mock_test)
async def handle_mock_test_title(message: Message, state: FSMContext):
    """Handle mock test title input"""
    telegram_id = message.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await message.answer("Sizda ushbu bo'limga ruxsat yo'q.")
        return
    
    if telegram_id not in mock_test_temp_storage:
        await message.answer(
            "Iltimos, avval fayllarni yuboring.",
            reply_markup=get_admin_keyboard()
        )
        await state.clear()
        return
    
    title = message.text.strip()
    if len(title) < 3:
        await message.answer("Nom juda qisqa. Iltimos, kamida 3 ta belgi kiriting.")
        return
    
    # Save title
    mock_test_temp_storage[telegram_id]['title'] = title
    
    files = mock_test_temp_storage[telegram_id]['files']
    
    # Show files and ask for confirmation
    files_text = "\n".join([f"{i+1}. {f['file_name']}" for i, f in enumerate(files)])
    
    await message.answer(
        f"📝 Test nomi: {title}\n\n"
        f"📁 Fayllar:\n{files_text}\n\n"
        f"Quyidagilardan birini tanlang:",
        reply_markup=get_mock_test_upload_keyboard()
    )

@router.callback_query(F.data == "mock_edit_name")
async def callback_mock_edit_name(callback: CallbackQuery, state: FSMContext):
    """Handle mock test name editing"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    if telegram_id not in mock_test_temp_storage or not mock_test_temp_storage[telegram_id].get('files'):
        await callback.answer("Fayllar topilmadi. Iltimos, fayllarni qayta yuboring.", show_alert=True)
        return
    
    await state.set_state(AdminState.editing_mock_test_name)
    
    await callback.message.edit_text(
        "Yangi mock test nomini kiriting:"
    )
    await callback.answer()

@router.message(AdminState.editing_mock_test_name)
async def handle_mock_test_name_edit(message: Message, state: FSMContext):
    """Handle mock test name edit"""
    telegram_id = message.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await message.answer("Sizda ushbu bo'limga ruxsat yo'q.")
        return
    
    if telegram_id not in mock_test_temp_storage:
        await message.answer(
            "Sessiya tugadi. Iltimos, fayllarni qayta yuboring.",
            reply_markup=get_admin_keyboard()
        )
        await state.clear()
        return
    
    new_name = message.text.strip()
    if len(new_name) < 3:
        await message.answer("Nom juda qisqa. Iltimos, kamida 3 ta belgi kiriting.")
        return
    
    mock_test_temp_storage[telegram_id]['title'] = new_name
    
    files = mock_test_temp_storage[telegram_id]['files']
    files_text = "\n".join([f"{i+1}. {f['file_name']}" for i, f in enumerate(files)])
    
    await message.answer(
        f"📝 Test nomi: {new_name}\n\n"
        f"📁 Fayllar:\n{files_text}\n\n"
        f"Quyidagilardan birini tanlang:",
        reply_markup=get_mock_test_upload_keyboard()
    )
    
    await state.set_state(AdminState.uploading_mock_test)

@router.callback_query(F.data == "mock_publish")
async def callback_mock_publish(callback: CallbackQuery):
    """Handle mock test publishing"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    if telegram_id not in mock_test_temp_storage or not mock_test_temp_storage[telegram_id].get('files'):
        await callback.answer("Fayllar topilmadi. Iltimos, fayllarni qayta yuboring.", show_alert=True)
        return
    
    temp_data = mock_test_temp_storage[telegram_id]
    
    # Store file IDs as JSON in the title field (or we could create a new table)
    # For now, we'll store all file IDs in the file_id field separated by comma
    file_ids = [f['file_id'] for f in temp_data['files']]
    file_names = [f['file_name'] for f in temp_data['files']]
    
    # Create a combined title with file names
    title = temp_data['title'] + " (" + ", ".join(file_names) + ")"
    
    # Add to database (default is_free = 0 for premium)
    mock_test_id = add_mock_test(
        title=title,
        file_id=",".join(file_ids),  # Store multiple file IDs
        is_free=False
    )
    
    # Clear temp storage
    del mock_test_temp_storage[telegram_id]
    
    # Ask if free or premium
    await callback.message.edit_text(
        f"Mock test muvaffaqiyatli qo'shildi!\n\n"
        f"ID: {mock_test_id}\n"
        f"Nom: {temp_data['title']}\n"
        f"Fayllar soni: {len(file_names)}\n\n"
        f"Ushbu mock test bepulmi yoki Premium?",
        reply_markup=get_mock_test_price_keyboard(mock_test_id)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("mock_free_"))
async def callback_mock_free(callback: CallbackQuery):
    """Handle setting mock test as free"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    mock_test_id = int(callback.data.replace("mock_free_", ""))
    
    update_mock_test(mock_test_id, is_free=True)
    
    await callback.message.edit_text(
        "Mock test bepul qilindi!",
        reply_markup=get_admin_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data.startswith("mock_premium_"))
async def callback_mock_premium(callback: CallbackQuery):
    """Handle setting mock test as premium"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    mock_test_id = int(callback.data.replace("mock_premium_", ""))
    
    update_mock_test(mock_test_id, is_free=False)
    
    await callback.message.edit_text(
        "Mock test Premium qilindi!",
        reply_markup=get_admin_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "mock_cancel")
async def callback_mock_cancel(callback: CallbackQuery):
    """Handle mock test upload cancel"""
    telegram_id = callback.from_user.id
    
    if telegram_id not in config.ADMIN_IDS:
        await callback.answer("Sizda ushbu bo'limga ruxsat yo'q.", show_alert=True)
        return
    
    # Clear temp storage
    if telegram_id in mock_test_temp_storage:
        del mock_test_temp_storage[telegram_id]
    
    await callback.message.edit_text(
        "Amal bekor qilindi.",
        reply_markup=get_admin_keyboard()
    )
    await callback.answer()

# Fallback handler for non-document messages in upload state
@router.message(AdminState.uploading_mock_test)
async def handle_upload_fallback(message: Message):
    """Handle non-document messages in upload state"""
    # This is handled by the title handler above
    pass
