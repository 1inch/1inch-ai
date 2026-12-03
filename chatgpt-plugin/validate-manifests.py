#!/usr/bin/env python3
"""Validate the ChatGPT plugin manifests against the published Agent Plugins schemas.

Run before packaging:  python3 chatgpt-plugin/validate-manifests.py

Both manifests are validated against the JSON Schemas they declare in their own `$schema`
field, which is the same document a host reads. `mcp.json` is strict about its server
objects — `additionalProperties: false` on every variant — so a single unrecognised key
there silently invalidates the whole file, and a host that rejects the file lists no tools
while the skills still load. That is the failure this check exists to catch.

The schemas say nothing about the directory submission rules — `displayName` is any string
to the schema and must be 30 characters or fewer to submit. Those limits are checked here
too, so a package that uploads cleanly but blocks at submission fails locally instead.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

try:
    import jsonschema
except ImportError:  # pragma: no cover - dependency guidance, not a validation path
    sys.exit("jsonschema is required: pip install jsonschema")

ROOT = Path(__file__).resolve().parent
MANIFESTS = ("plugin.json", "mcp.json")

# Limits from the plugin reference and the directory submission checks. Submission is
# stricter than an upload, and only submission rules gate publication.
DISPLAY_NAME_MAX = 30
SHORT_DESCRIPTION_MAX = 30
LONG_DESCRIPTION_MAX = 4000
DEVELOPER_NAME_MAX = 80
CAPABILITY_MAX = 120
CAPABILITIES_MAX = 20
PROMPT_MAX = 128
PROMPTS_MAX = 3
URL_MAX = 1024
POSITIVE_CASES_REQUIRED = 5
NEGATIVE_CASES_REQUIRED = 3
LISTING_URLS = ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL")
POSITIVE_CASE_FIELDS = ("description", "prompt", "tools_triggered", "expected_behavior")


def load_schema(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.load(response)


def check_submission(document: dict) -> list[str]:
    """Return the directory submission violations in a plugin.json document."""
    problems: list[str] = []
    extension = document.get("extensions", {}).get("com.openai", {})
    interface = extension.get("interface", {}) if isinstance(extension, dict) else {}

    def too_long(field: str, value: object, limit: int) -> None:
        if isinstance(value, str) and len(value) > limit:
            problems.append(f"interface/{field}: {len(value)} characters, the limit is {limit}")

    too_long("displayName", interface.get("displayName"), DISPLAY_NAME_MAX)
    too_long("shortDescription", interface.get("shortDescription"), SHORT_DESCRIPTION_MAX)
    too_long("longDescription", interface.get("longDescription"), LONG_DESCRIPTION_MAX)
    too_long("developerName", interface.get("developerName"), DEVELOPER_NAME_MAX)

    for url_field in LISTING_URLS:
        url = interface.get(url_field)
        if not isinstance(url, str):
            problems.append(f"interface/{url_field}: required for a remote MCP submission")
        elif not url.startswith("https://"):
            problems.append(f"interface/{url_field}: must be an HTTPS URL")
        elif len(url) > URL_MAX:
            problems.append(f"interface/{url_field}: {len(url)} characters, the limit is {URL_MAX}")

    capabilities = interface.get("capabilities", [])
    if isinstance(capabilities, list):
        if len(capabilities) > CAPABILITIES_MAX:
            problems.append(f"interface/capabilities: {len(capabilities)} entries, the limit is {CAPABILITIES_MAX}")
        for index, capability in enumerate(capabilities):
            too_long(f"capabilities/{index}", capability, CAPABILITY_MAX)

    prompts = interface.get("defaultPrompt", [])
    if isinstance(prompts, str):
        prompts = [prompts]
    if isinstance(prompts, list):
        if len(prompts) > PROMPTS_MAX:
            problems.append(f"interface/defaultPrompt: {len(prompts)} prompts, the limit is {PROMPTS_MAX}")
        for index, prompt in enumerate(prompts):
            too_long(f"defaultPrompt/{index}", prompt, PROMPT_MAX)

    review = extension.get("review", {}) if isinstance(extension, dict) else {}
    test_cases = review.get("test_cases", {}) if isinstance(review, dict) else {}
    positive = test_cases.get("positive", [])
    negative = test_cases.get("negative", [])

    # A partial list uploads but cannot be submitted, so an exact count is the useful check.
    if len(positive) != POSITIVE_CASES_REQUIRED:
        problems.append(
            f"review/test_cases/positive: {len(positive)} cases, the directory requires exactly "
            f"{POSITIVE_CASES_REQUIRED}"
        )
    if len(negative) != NEGATIVE_CASES_REQUIRED:
        problems.append(
            f"review/test_cases/negative: {len(negative)} cases, the directory requires exactly "
            f"{NEGATIVE_CASES_REQUIRED}"
        )
    for index, case in enumerate(positive):
        for field in POSITIVE_CASE_FIELDS:
            if not case.get(field):
                problems.append(f"review/test_cases/positive/{index}: {field} is required")
    for index, case in enumerate(negative):
        for field in ("description", "prompt"):
            if not case.get(field):
                problems.append(f"review/test_cases/negative/{index}: {field} is required")
    if isinstance(review, dict) and "commerce" not in review:
        problems.append("review/commerce: required, set false when the plugin sells nothing")

    publication = extension.get("publication", {}) if isinstance(extension, dict) else {}
    if not isinstance(publication, dict) or not publication.get("release_notes"):
        problems.append("publication/release_notes: required for a release")

    return problems


def main() -> int:
    schemas: dict[str, dict] = {}
    failed = False

    for name in MANIFESTS:
        path = ROOT / name
        if not path.is_file():
            print(f"FAIL {name}: missing")
            failed = True
            continue

        document = json.loads(path.read_text())
        url = document.get("$schema")
        if not isinstance(url, str):
            print(f"FAIL {name}: no $schema declared")
            failed = True
            continue

        if url not in schemas:
            try:
                schemas[url] = load_schema(url)
            except Exception as exc:  # network failure is a real failure, not a skip
                print(f"FAIL {name}: could not fetch {url} ({exc})")
                failed = True
                continue

        errors = sorted(
            jsonschema.Draft202012Validator(schemas[url]).iter_errors(document),
            key=lambda error: list(error.path),
        )
        if errors:
            failed = True
            print(f"FAIL {name}: {len(errors)} schema error(s)")
            for error in errors:
                location = "/".join(str(part) for part in error.path) or "(root)"
                print(f"  {location}: {error.message}")
        else:
            print(f"OK   {name}")

        if name == "plugin.json":
            problems = check_submission(document)
            if problems:
                failed = True
                print(f"FAIL {name}: {len(problems)} submission error(s)")
                for problem in problems:
                    print(f"  {problem}")
            else:
                print(f"OK   {name} (submission fields)")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
