import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    # Paths computados
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    STORAGE_DIR: Path = Path(__file__).resolve().parent.parent / "storage"
    STORAGE_TESTE_DIR: Path = Path(__file__).resolve().parent.parent / "storage_teste"
    DATABASE_DIR: Path = Path(__file__).resolve().parent.parent / "database"
    PROJECT_DIR: str = str(Path(__file__).resolve().parent.parent)

    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-6-luna")
    OPENAI_REASONING_EFFORT: str = os.getenv("OPENAI_REASONING_EFFORT", "medium")
    OPENAI_MODEL_EDICAO: str = os.getenv("OPENAI_MODEL_EDICAO", "gpt-6.1-terra")
    OPENAI_REASONING_EFFORT_EDICAO: str = os.getenv("OPENAI_REASONING_EFFORT_EDICAO", "low")

    # Smartsheet
    SMARTSHEET_TOKEN: str = os.getenv("SMARTSHEET_TOKEN", "")
    BASE_SHEET_ID: str = os.getenv("BASE_SHEET_ID", "")

    # Portal
    USERNAME_PORTAL: str = os.getenv("USERNAME_PORTAL", "")
    PASSWORD_PORTAL: str = os.getenv("PASSWORD_PORTAL", "")
    PORTAL_URL: str = os.getenv("PORTAL_URL", "")
    APONTAMENTO_URL: str = os.getenv("APONTAMENTO_URL", "")
    CAMPO_BUSCA: str = os.getenv("CAMPO_BUSCA", "")
    NOME_FUNCIONARIO: str = os.getenv("NOME_FUNCIONARIO", "")

    # Selenium
    EDGE_DRIVER_PATH: str = os.getenv("EDGE_DRIVER_PATH", "")
    FORCE_HEADLESS: bool = os.getenv("FORCE_HEADLESS", "false").lower() == "true"
    HEADLESS_WINDOW_WIDTH: int = int(os.getenv("HEADLESS_WINDOW_WIDTH", "1920"))
    HEADLESS_WINDOW_HEIGHT: int = int(os.getenv("HEADLESS_WINDOW_HEIGHT", "1080"))

    # Excel
    CAMINHO_EXCEL: str = os.getenv("CAMINHO_EXCEL", "")

    # Timeouts (segundos)
    MASK_TIMEOUT: int = int(os.getenv("MASK_TIMEOUT", "30"))
    SHORT_WAIT_TIMEOUT: int = int(os.getenv("SHORT_WAIT_TIMEOUT", "5"))
    POST_ACTION_SLEEP: int = int(os.getenv("POST_ACTION_SLEEP", "2"))
    GRID_RELOAD_WAIT: int = int(os.getenv("GRID_RELOAD_WAIT", "5"))


settings = Settings()
