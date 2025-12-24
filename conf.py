import os
from pydantic import ConfigDict
from pydantic_settings import BaseSettings
from typing import List

PATH = os.path.dirname(os.path.abspath(__file__))


class Settings(BaseSettings):
    api_key: str
    model_name: str
    base_url: str

    host: str
    port: int
    user: str
    password: str
    database: str

    es_host: List[str]
    es_user: str
    es_password: str

    auth: str

    redis_host: str
    redis_port: int
    redis_password: str

    milvus_host: str
    milvus_port: int
    milvus_user: str
    milvus_password: str

    dashscope_api_key: str

    model_config = ConfigDict(
        extra="allow",
        env_file=f'{PATH}/.env',
        case_sensitive=False
    )

    @property
    def url(self):
        mysql_url = f"mysql+pymysql://{settings.user}:{settings.password}@{settings.host}:{settings.port}/{settings.database}?charset=utf8mb4"
        return mysql_url


settings = Settings()

if __name__ == "__main__":
    print(settings.model_name)
