from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Настройки для Графа Данных (Основная БД)
    NEO4J_URI_DATA: str = "bolt://127.0.0.1:7687"
    NEO4J_USER_DATA: str = "neo4j"
    NEO4J_PASSWORD_DATA: str = "password"

    # Настройки для Графа Политик (БД с правилами доступа)
    NEO4J_URI_POLICY: str = "bolt://127.0.0.1:7687"
    NEO4J_USER_POLICY: str = "neo4j"
    NEO4J_PASSWORD_POLICY: str = "password"

    # Общие настройки
    APP_NAME: str = "Neo4j Security Proxy"
    APP_DEBUG: bool = True
    JWT_SECRET: str = "change-me"
    JWT_ISSUER: str = "neo4j-security-proxy"
    JWT_AUDIENCE: str = "neo4j-security-proxy-api"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
