from pathlib import Path

UPLOAD_DIR = Path("storage/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILES = 5
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024