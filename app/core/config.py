from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Intelligent Media Processing Pipeline"
    API_V1_STR: str = "/api/v1"
    
    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "test_user"
    POSTGRES_PASSWORD: str = "test_password"
    POSTGRES_DB: str = "media_pipeline"
    POSTGRES_PORT: str = "5432"
    
    REDIS_URL: str = "redis://localhost:6379/0"
    STORAGE_DIR: str = "storage"

    # Analysis Thresholds
    BLUR_THRESHOLD: float = 100.0
    BRIGHTNESS_THRESHOLD: float = 50.0
    PHASH_HAMMING_DISTANCE_THRESHOLD: int = 10 # Hamming distance (0 = identical, 10 = max variance before different)
    OCR_CONFIDENCE_THRESHOLD: float = 60.0
    
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

settings = Settings()
