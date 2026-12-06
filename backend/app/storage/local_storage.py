"""Local development storage abstraction placeholder."""

from pathlib import Path
import secrets


class LocalStorage:
    def __init__(self, root: str = "instance/uploads"):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, content: bytes) -> dict:
        if Path(filename).name != filename:
            raise ValueError("Filename must not contain a path")
        destination = self.root / filename
        destination.write_bytes(content)
        return {"provider": "local", "filename": filename, "size": len(content)}

    def save_random(self, original_name: str, content: bytes) -> dict:
        suffix = Path(original_name).suffix.lower()[:16]
        if suffix not in {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".png", ".jpg", ".jpeg", ".txt"}:
            raise ValueError("File extension is not approved")
        for _ in range(20):
            safe_name = f"{secrets.token_hex(24)}{suffix}"
            destination = self.root / safe_name
            if not destination.exists():
                destination.write_bytes(content)
                return {"provider": "local", "filename": safe_name, "size": len(content)}
        raise RuntimeError("Could not allocate a unique storage name")

    def read(self, safe_name: str) -> bytes:
        if Path(safe_name).name != safe_name or safe_name in {"", ".", ".."}:
            raise ValueError("Invalid storage name")
        destination = self.root / safe_name
        if not destination.is_file():
            raise FileNotFoundError("Stored file not found")
        return destination.read_bytes()
