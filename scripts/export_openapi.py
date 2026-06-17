from __future__ import annotations

import json
from pathlib import Path

from academic_document_engine.api import app


def main() -> None:
    target = Path("openapi/openapi.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()

