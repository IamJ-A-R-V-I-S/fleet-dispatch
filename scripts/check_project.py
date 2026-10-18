"""Small repo sanity check. This is not a security audit or live DB test."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "docs/START_HERE.md",
    "docs/KNOWN_ISSUES.md",
    "backend/app/main.py",
    "backend/tests/test_health.py",
    "mobile/README.md",
    "compose.yaml",
]


def main() -> None:
    missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit(f"Missing required files: {missing}")

    for compose_path in [ROOT / "compose.yaml", ROOT / "infra/compose.production.example.yaml"]:
        data = yaml.safe_load(compose_path.read_text())
        if not isinstance(data, dict) or not isinstance(data.get("services"), dict):
            raise SystemExit(f"Invalid Compose structure: {compose_path.relative_to(ROOT)}")
        print(f"OK Compose YAML: {compose_path.relative_to(ROOT)} ({len(data['services'])} services)")

    print("OK required starter files present")
    print("NOTE: this check does not run PostgreSQL, migrations, Flutter, or production-security tests")


if __name__ == "__main__":
    main()
