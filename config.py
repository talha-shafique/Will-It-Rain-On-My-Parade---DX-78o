import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key'
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    
    NASA_POWER_BASE_URL = 'https://power.larc.nasa.gov/api/temporal/daily/point'
    
    TEMPERATURE_HOT_THRESHOLD = 30.0
    TEMPERATURE_COLD_THRESHOLD = 5.0
    PRECIPITATION_THRESHOLD = 1.0
    WIND_SPEED_THRESHOLD = 10.0
    
    HISTORICAL_YEARS_RANGE = (1981, 2023)
    MIN_DATA_POINTS = 10
    
    MAX_UPLOAD_SIZE = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'csv', 'json'}
    
    CACHE_TIMEOUT = 3600
    RATE_LIMIT_PER_MINUTE = 60

class DevelopmentConfig(Config):
    DEBUG = True
    
class ProductionConfig(Config):
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError("No SECRET_KEY set for production")

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
