#!/usr/bin/env python
"""Production & development launcher: initializes DB, seeds demo data idempotently, and runs Uvicorn."""
import os
import sys
import uvicorn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.config import settings


def main():
    port = int(os.environ.get("PORT", "8000"))
    is_dev = os.environ.get("ENVIRONMENT", settings.ENVIRONMENT).lower() == "development"
    enable_reload = is_dev and os.environ.get("RELOAD", "false").lower() == "true"

    print("=" * 60)
    print(f"BOOTSTRAPPING {settings.PROJECT_NAME} (v{settings.VERSION})")
    print(f"Environment: {settings.ENVIRONMENT} | Port: {port} | Reload: {enable_reload}")
    print("=" * 60)

    uvicorn.run(
        "backend.app:app",
        host="0.0.0.0",
        port=port,
        reload=enable_reload,
        log_level="info"
    )


if __name__ == "__main__":
    main()
