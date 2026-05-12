from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Results Manager"
    API_V1_STR: str = "/api/v1"
    
    # MongoDB Config
    MONGO_INITDB_ROOT_USERNAME: str = "admin"
    MONGO_INITDB_ROOT_PASSWORD: str = "password"
    MONGO_HOST: str = "localhost"
    MONGO_PORT: int = 27017
    MONGO_DB_NAME: str = "pollux_results"
    
    @property
    def MONGO_URI(self) -> str:
        """Build the MongoDB connection URI from the configured settings."""
        # User provided: mongodb://root:bossqe@192.128.10.230:27017/pollux_data?authSource=admin
        return f"mongodb://{self.MONGO_INITDB_ROOT_USERNAME}:{self.MONGO_INITDB_ROOT_PASSWORD}@{self.MONGO_HOST}:{self.MONGO_PORT}/{self.MONGO_DB_NAME}?authSource=admin"

    class Config:
        env_file = ".env"

settings = Settings()
