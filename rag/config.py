from pathlib import Path
import os

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "storage/uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILES = 5
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024