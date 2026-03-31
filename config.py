"""
Configuration management for API keys and settings
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Application configuration"""
    
    # Google Gemini API (Primary - Free & Working)
    GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
    
    # OpenRouter API (Primary for LLM chat)
    OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
    OPENROUTER_MODEL = os.getenv('OPENROUTER_MODEL', 'openai/gpt-4o-mini')
    OPENROUTER_BASE_URL = os.getenv('OPENROUTER_BASE_URL', 'https://openrouter.ai/api/v1')
    OPENROUTER_APP_NAME = os.getenv('OPENROUTER_APP_NAME', 'MediCare AI')
    OPENROUTER_SITE_URL = os.getenv('OPENROUTER_SITE_URL', 'http://localhost:8000')

    # Supabase Auth (frontend-safe publishable/anon key)
    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_PUBLISHABLE_DEFAULT_KEY = os.getenv('SUPABASE_PUBLISHABLE_DEFAULT_KEY')
    SUPABASE_ANON_KEY = os.getenv('SUPABASE_ANON_KEY')

    # Hugging Face API (Legacy backup)
    HUGGINGFACE_API_KEY = os.getenv('HUGGINGFACE_API_KEY')
    HUGGINGFACE_MODEL = os.getenv('HUGGINGFACE_MODEL', 'facebook/blenderbot-400M-distill')
    
    # API settings
    MAX_TOKENS = int(os.getenv('MAX_TOKENS', 500))
    TEMPERATURE = float(os.getenv('TEMPERATURE', 0.7))
    
    @classmethod
    def validate(cls):
        """Validate that required config is present"""
        if not cls.OPENROUTER_API_KEY and not cls.GOOGLE_API_KEY and not cls.HUGGINGFACE_API_KEY:
            print(
                "No API keys found! "
                "Add OPENROUTER_API_KEY (recommended) or GOOGLE_API_KEY in .env file."
            )
            return False
        return True

    @classmethod
    def supabase_publishable_key(cls):
        """Return configured Supabase frontend key."""
        return cls.SUPABASE_PUBLISHABLE_DEFAULT_KEY or cls.SUPABASE_ANON_KEY

    @classmethod
    def has_supabase_auth(cls):
        """Check if Supabase URL + key are configured."""
        return bool(cls.SUPABASE_URL and cls.supabase_publishable_key())

# Validate on import
try:
    if Config.validate():
        print("✓ Configuration loaded successfully")
except Exception as e:
    print(f"⚠ Configuration warning: {e}")
