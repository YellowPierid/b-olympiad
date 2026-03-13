import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://localhost/phylogeny_weaver')
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB max upload size

    OPENROUTER_MODELS = {
        'ocr': 'qwen/qwen-vl-max',
        'grading': 'meta-llama/llama-3.1-70b-instruct',
        'parsing': 'meta-llama/llama-3.1-70b-instruct',
    }

    OPENROUTER_BASE_URL = 'https://openrouter.ai/api/v1/chat/completions'
