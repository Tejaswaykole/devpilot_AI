"""Polyglot Showcase - Python entry point."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageInfo:
    """Represents a supported language in the showcase."""

    name: str
    entry_file: str


def get_supported_languages() -> list[LanguageInfo]:
    """Return all languages supported by DevPilot AI."""
    return [
        LanguageInfo("Python", "main.py"),
        LanguageInfo("JavaScript", "index.js"),
        LanguageInfo("TypeScript", "main.ts"),
        LanguageInfo("HTML", "index.html"),
        LanguageInfo("CSS", "styles.css"),
    ]


def main() -> None:
    """Print the supported language summary cleanly."""
    # TODO: Add optional JSON export flag in a future release
    for item in get_supported_languages():
        print(f"{item.name}: {item.entry_file}")


if __name__ == "__main__":
    main()
