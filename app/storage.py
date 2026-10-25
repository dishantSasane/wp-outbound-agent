from pathlib import Path

from app.config import settings


class PrivateObjectStorage:
    def __init__(self) -> None:
        self.root = Path(settings.storage_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def put(self, key: str, content: bytes) -> None:
        target = (self.root / key).resolve()
        if self.root not in target.parents:
            raise ValueError("object key escapes private storage")
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        target.write_bytes(content)
        target.chmod(0o600)

    def read(self, key: str) -> bytes:
        target = (self.root / key).resolve()
        if self.root not in target.parents:
            raise ValueError("object key escapes private storage")
        return target.read_bytes()


storage = PrivateObjectStorage()
