from dataclasses import dataclass
from getpass import getpass
import os

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None
    gemini_model: str
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str | None
    mysql_database: str
    row_limit: int
    query_timeout_ms: int
    approval_complexity: int
    audit_enabled: bool
    tool_mode: str


def get_settings(prompt_for_mysql_password: bool = False) -> Settings:
    password = os.getenv("MYSQL_PASSWORD")

    if prompt_for_mysql_password and not password:
        password = getpass("Enter your MySQL password: ")

    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        gemini_model=os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite",
        ),
        mysql_host=os.getenv("MYSQL_HOST", "localhost"),
        mysql_port=int(os.getenv("MYSQL_PORT", "3306")),
        mysql_user=os.getenv("MYSQL_USER", "root"),
        mysql_password=password,
        mysql_database=os.getenv(
            "MYSQL_DATABASE",
            "hospital_management",
        ),
        row_limit=max(1, int(os.getenv("NL2SQL_ROW_LIMIT", "100"))),
        query_timeout_ms=max(1000, int(os.getenv("NL2SQL_QUERY_TIMEOUT_MS", "10000"))),
        approval_complexity=max(1, int(os.getenv("NL2SQL_APPROVAL_COMPLEXITY", "5"))),
        audit_enabled=os.getenv("NL2SQL_AUDIT_ENABLED", "true").lower() == "true",
        tool_mode=os.getenv("NL2SQL_TOOL_MODE", "mock"),
    )
