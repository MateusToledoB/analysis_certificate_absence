import cv2
import shutil

from core.settings import settings


class FileUtils:
    @staticmethod
    def clean_storage() -> None:
        storage = settings.STORAGE_DIR
        if storage.exists():
            shutil.rmtree(storage)
        storage.mkdir(parents=True, exist_ok=True)

