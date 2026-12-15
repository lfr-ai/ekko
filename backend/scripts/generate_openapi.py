"""OpenAPI specification generator for EKKO.

Writes the FastAPI app's OpenAPI 3.1 document to ``docs/api`` as JSON, YAML,
and a standalone Swagger UI page.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from typing import TYPE_CHECKING

import yaml

_BACKEND_DIR = Path(__file__).resolve().parents[1]
# The backend is not an installed package (`tool.uv.package = false`).
sys.path.insert(0, str(_BACKEND_DIR / "src"))
# Exporting the schema builds the app; keep that out of the runtime log file.
os.environ.setdefault("EKKO_LOG_TO_FILE", "false")

from ekko.composition.app_factory import create_app
from ekko.config.openapi_config import OPENAPI_TITLE

if TYPE_CHECKING:
    from yaml.nodes import ScalarNode

_OUTPUT_DIR = _BACKEND_DIR.parent / "docs" / "api"
_OPENAPI_JSON = _OUTPUT_DIR / "openapi.json"
_OPENAPI_YAML = _OUTPUT_DIR / "openapi.yaml"
_OPENAPI_HTML = _OUTPUT_DIR / "index.html"
_SWAGGER_UI_CDN = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5"


class _OpenAPIDumper(yaml.SafeDumper):
    """YAML dumper tuned for human-readable OpenAPI artifacts."""


def _represent_openapi_string(dumper: yaml.SafeDumper, data: str) -> ScalarNode:
    """Represent multiline strings as block scalars."""
    style = "|" if "\n" in data else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


_OpenAPIDumper.add_representer(str, _represent_openapi_string)


def generate_openapi_spec() -> dict[str, object]:
    """Build the OpenAPI document from the composed FastAPI app.

    Returns:
        dict[str, object]: OpenAPI specification document.
    """
    return create_app().openapi()


def write_json_spec(spec: dict[str, object]) -> None:
    """Write the OpenAPI document as JSON.

    Args:
        spec (dict[str, object]): OpenAPI specification document.
    """
    _OPENAPI_JSON.write_text(
        json.dumps(spec, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"✓ Generated OpenAPI JSON: {_OPENAPI_JSON}")


def write_yaml_spec(spec: dict[str, object]) -> None:
    """Write the OpenAPI document as YAML.

    Args:
        spec (dict[str, object]): OpenAPI specification document.
    """
    with _OPENAPI_YAML.open("w", encoding="utf-8", newline="\n") as f:
        yaml.dump(
            spec,
            f,
            Dumper=_OpenAPIDumper,
            default_flow_style=False,
            allow_unicode=True,
            sort_keys=False,
        )
    print(f"✓ Generated OpenAPI YAML: {_OPENAPI_YAML}")


def write_html_docs(spec: dict[str, object], *, title: str) -> None:
    """Write a standalone Swagger UI page embedding the OpenAPI document.

    Args:
        spec (dict[str, object]): OpenAPI specification document.
        title (str): Page title.
    """
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - API Documentation</title>
    <link rel="stylesheet" href="{_SWAGGER_UI_CDN}/swagger-ui.css">
    <style>
        body {{
            margin: 0;
            padding: 0;
        }}
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="{_SWAGGER_UI_CDN}/swagger-ui-bundle.js"></script>
    <script src="{_SWAGGER_UI_CDN}/swagger-ui-standalone-preset.js"></script>
    <script>
        window.onload = function() {{
            window.ui = SwaggerUIBundle({{
                spec: {json.dumps(spec)},
                dom_id: '#swagger-ui',
                deepLinking: true,
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIStandalonePreset
                ],
                plugins: [
                    SwaggerUIBundle.plugins.DownloadUrl
                ],
                layout: "StandaloneLayout",
                defaultModelsExpandDepth: 1,
                defaultModelExpandDepth: 1,
                docExpansion: "list",
                filter: true,
                showExtensions: true,
                showCommonExtensions: true
            }});
        }};
    </script>
</body>
</html>
"""

    _OPENAPI_HTML.write_text(html_content, encoding="utf-8", newline="\n")
    print(f"✓ Generated HTML docs: {_OPENAPI_HTML}")


def main() -> None:
    """Generate the OpenAPI specification in JSON, YAML, and HTML."""
    _OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Generating OpenAPI specification in {_OUTPUT_DIR}")

    spec = generate_openapi_spec()
    write_json_spec(spec)
    write_yaml_spec(spec)
    write_html_docs(spec, title=OPENAPI_TITLE)

    print(f"Done. Open {_OPENAPI_HTML.as_uri()} to browse the docs.")


if __name__ == "__main__":
    main()
