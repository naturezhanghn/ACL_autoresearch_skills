"""Read literal LaTeX inputs and bibliography declarations from the working manuscript."""
import re
from pathlib import Path

INPUT = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")


def manuscript_text(main: Path) -> str:
    """Resolve relative paths from the TeX build directory. Reject incomplete static audits."""
    main = Path(main).resolve()

    def expand(path: Path, ancestors: set[Path]) -> str:
        if path in ancestors:
            raise ValueError(f"Circular TeX input: {path}")
        source = re.sub(r"(?<!\\)%[^\n]*", "", path.read_text(encoding="utf-8"))

        def include(match: re.Match) -> str:
            name = match[1].strip()
            if "\\" in name or "#" in name:
                raise ValueError(f"Dynamic TeX input in {path}; supply expanded source")
            target = main.parent / name
            if not target.is_file() and not name.endswith(".tex"):
                target = Path(str(target) + ".tex")
            return expand(target.resolve(), ancestors | {path})

        return INPUT.sub(include, source)

    return expand(main, set())


def bibliography_files(main: Path, text: str) -> list[Path]:
    declarations = re.findall(r"\\(?:bibliography|addbibresource)(?:\[[^\]]*\])?\s*\{([^}]+)\}", text)
    files = []
    for declaration in declarations:
        for value in declaration.split(","):
            name = value.strip()
            path = main.parent / (name if name.endswith(".bib") else name + ".bib")
            if path not in files:
                files.append(path)
    return files
