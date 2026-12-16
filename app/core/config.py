import os

from dotenv import load_dotenv
from sqlalchemy import URL

load_dotenv()


class Settings:
    app_name: str = os.getenv("APP_NAME", "Red Barnet Churn API")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    db_host: str = os.getenv("DB_HOST", "127.0.0.1")
    db_port: int = int(os.getenv("DB_PORT", "3307"))
    db_name: str = os.getenv("DB_NAME", "red_barnet_churn")
    db_user: str = os.getenv("DB_USER", "red_barnet_api")
    db_password: str = os.getenv("DB_PASSWORD", "")
    api_key: str = os.getenv("API_KEY", "")
    admin_email: str = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password: str = os.getenv("ADMIN_PASSWORD", "")
    admin_name: str = os.getenv("ADMIN_NAME", "Systemadministrator")
    session_cookie_secure: bool = (
        os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    )

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="mysql+pymysql",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


settings = Settings()
