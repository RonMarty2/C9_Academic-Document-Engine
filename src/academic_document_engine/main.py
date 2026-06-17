from __future__ import annotations

import uvicorn


def main() -> None:
    uvicorn.run("academic_document_engine.api:app", host="0.0.0.0", port=8080)


if __name__ == "__main__":
    main()

