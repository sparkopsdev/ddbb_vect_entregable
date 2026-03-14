from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    weaviate_url: str = Field(default='http://localhost', alias='WEAVIATE_URL')
    weaviate_port: int = Field(default=8080, alias='WEAVIATE_PORT')
    weaviate_grpc_port: int = Field(default='50051', alias='WEAVIATE_GRPC_PORT')
    weaviate_api_key: str | None = Field(default=None, alias='WEAVIATE_API_KEY')
    weaviate_collection: str = Field(default='ContentChunk', alias='WEAVIATE_COLLECTION')

    gemini_api_key: str = Field(alias='GEMINI_API_KEY')
    gemini_model: str = Field(default='gemini-2.5-flash', alias='GEMINI_MODEL')

    embedding_model: str = Field(default='BAAI/bge-m3', alias='EMBEDDING_MODEL')
    reranker_model: str = Field(default='BAAI/bge-reranker-v2-m3', alias='RERANKER_MODEL')
    default_language: str = Field(default='es', alias='DEFAULT_LANGUAGE')

    rss_feeds: str = Field(default='', alias='RSS_FEEDS')
    fetch_lookback_minutes: int = Field(default=30, alias='FETCH_LOOKBACK_MINUTES')
    retention_hours: int = Field(default=168, alias='RETENTION_HOURS')

    top_k: int = Field(default=12, alias='TOP_K')
    final_k: int = Field(default=5, alias='FINAL_K')
    alpha: float = Field(default=0.65, alias='ALPHA')

    @property
    def rss_feed_list(self) -> list[str]:
        return [item.strip() for item in self.rss_feeds.split(',') if item.strip()]


settings = Settings()
