"""
FSM States for Registration and Other Flows
"""
from aiogram.fsm.state import State, StatesGroup

class RegistrationState(StatesGroup):
    """Registration states"""
    target_score = State()
    current_score = State()
    phone = State()

class MockTestState(StatesGroup):
    """Mock test states"""
    selecting_test = State()
    answering = State()

class VocabularyState(StatesGroup):
    """Vocabulary flashcard states"""
    main_menu = State()
    adding_words = State()
    flashcard = State()
    viewing = State()

class AdminState(StatesGroup):
    """Admin states"""
    main_menu = State()
    uploading_mock_test = State()
    editing_mock_test_name = State()
    setting_mock_test_price = State()

class PremiumRequestState(StatesGroup):
    """Premium request states"""
    selecting_plan = State()
