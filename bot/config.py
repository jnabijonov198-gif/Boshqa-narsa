"""
Bot Configuration Module
Loads settings from config.env
"""
import os
from dotenv import load_dotenv
from dataclasses import dataclass
from typing import List

# Load environment variables from config.env
load_dotenv('config.env')

@dataclass
class Config:
    """Bot configuration"""
    BOT_TOKENS: List[str]
    ADMIN_IDS: List[int]
    ADMIN_USERNAME: str
    PREMIUM_1_MONTH: int
    PREMIUM_3_MONTH: int
    PREMIUM_6_MONTH: int
    PREMIUM_1_YEAR: int
    
    @classmethod
    def from_env(cls) -> 'Config':
        """Load configuration from environment variables"""
        # Get all bot tokens (BOT_TOKEN_1, BOT_TOKEN_2, etc.)
        tokens = []
        for key, value in os.environ.items():
            if key.startswith('BOT_TOKEN_'):
                token = os.getenv(key, '').strip()
                if token:
                    tokens.append(token)
        
        # Fallback to old BOT_TOKEN if no numbered tokens
        if not tokens:
            token = os.getenv('BOT_TOKEN', '').strip()
            if token:
                tokens = [token]
        
        admin_ids_str = os.getenv('ADMIN_IDS', '')
        admin_ids = [int(uid.strip()) for uid in admin_ids_str.split(',') if uid.strip().isdigit()]
        
        return cls(
            BOT_TOKENS=tokens,
            ADMIN_IDS=admin_ids,
            ADMIN_USERNAME=os.getenv('ADMIN_USERNAME', 'admin'),
            PREMIUM_1_MONTH=int(os.getenv('PREMIUM_1_MONTH', 15000)),
            PREMIUM_3_MONTH=int(os.getenv('PREMIUM_3_MONTH', 40000)),
            PREMIUM_6_MONTH=int(os.getenv('PREMIUM_6_MONTH', 70000)),
            PREMIUM_1_YEAR=int(os.getenv('PREMIUM_1_YEAR', 120000))
        )

# Create global config instance
config = Config.from_env()
