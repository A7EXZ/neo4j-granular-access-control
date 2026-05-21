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

    # Настройки брокера событий безопасности
    EVENT_BROKER_BACKEND: str = "in_memory"
    EVENT_BROKER_URL: str = "redis://localhost:6379/0"
    EVENT_BROKER_QUEUE: str = "neo4j.security.audit"
    EVENT_BROKER_MAXSIZE: int = 10000
    AUDIT_LOG_PATH: str = "artifacts/audit_log.csv"

    # Настройки брокера выполнения запросов к Neo4j.
    # direct сохраняет прежний синхронный режим, redis включает очередь основного контура.
    REQUEST_BROKER_BACKEND: str = "direct"
    REQUEST_BROKER_URL: str = "redis://localhost:6379/0"
    REQUEST_BROKER_QUEUE: str = "neo4j.security.requests"
    REQUEST_BROKER_WORKERS: int = 4
    REQUEST_BROKER_EMBEDDED_WORKERS: bool = True
    REQUEST_BROKER_MAX_QUEUE: int = 10000
    REQUEST_BROKER_TIMEOUT_SECONDS: float = 10.0
    REQUEST_BROKER_RESULT_TTL_SECONDS: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
