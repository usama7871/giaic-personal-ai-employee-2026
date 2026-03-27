import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    def __init__(self):
        self.root_dir = Path(__file__).parent.parent
        self.config_path = self.root_dir / "config.yaml"
        self._config = self._load_config()

    def _load_config(self):
        if not self.config_path.exists():
            return {}
        with open(self.config_path, "r") as f:
            return yaml.safe_load(f)

    @property
    def channels(self):
        return self._config.get("channels", ["filesystem", "gmail", "whatsapp", "web"])

    @property
    def engine(self):
        return os.getenv("ENGINE", self._config.get("engine", "gemini"))

    @property
    def payment_threshold(self):
        return int(self._config.get("payment_threshold", 50000))

    @property
    def db_url(self):
        return os.getenv("DB_URL", self._config.get("db_url", "sqlite:///crm.db"))

    @property
    def vault_path(self):
        path_str = os.getenv("VAULT_PATH", self._config.get("vault_path", "./AI_Employee_Vault"))
        return Path(path_str).resolve()
    
    @property
    def redis_url(self):
        return os.getenv("REDIS_URL", "redis://localhost:6379/0")

    @property
    def log_level(self):
        return self._config.get("log_level", "INFO")

config = Config()
