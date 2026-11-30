"""Prints the OpenAPI schema of the API, used by the frontend to generate its types.

uv run python -m app.openapi > ../frontend/openapi.json
"""

import json

from app.main import create_app

if __name__ == "__main__":
    print(json.dumps(create_app().openapi(), indent=2))
