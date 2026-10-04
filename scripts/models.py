"""List the model ids a provider key can use. Example: python scripts/models.py openrouter"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from council.providers import known_providers, list_models  # noqa: E402

if len(sys.argv) != 2:
    print("usage: python scripts/models.py <provider>\nproviders:", ", ".join(known_providers()))
    sys.exit(1)
print("\n".join(asyncio.run(list_models(sys.argv[1]))))
