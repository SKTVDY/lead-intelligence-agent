"""Small JSON cache for validated company results."""
import hashlib
import json
from pathlib import Path

class CacheService:
    def __init__(self, root: str = ".cache"):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def digest(pages: list[dict]) -> str:
        payload = "lead-intelligence-schema-v2\n" + "\n".join(p["url"] + "\n" + p["text"] for p in pages)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _path(self, domain: str) -> Path:
        name = hashlib.sha256(domain.encode("utf-8")).hexdigest()
        return self.root / f"{name}.json"

    def get(self, domain: str, content_hash: str) -> dict | None:
        try:
            record = json.loads(self._path(domain).read_text(encoding="utf-8"))
            return record["result"] if record.get("content_hash") == content_hash else None
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def set(self, domain: str, content_hash: str, result: dict) -> None:
        target = self._path(domain)
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps({"content_hash": content_hash, "result": result}, ensure_ascii=False), encoding="utf-8")
        temp.replace(target)
