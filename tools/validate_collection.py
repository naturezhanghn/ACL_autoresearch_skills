#!/usr/bin/env python3
"""Validate the ACL autoresearch skill collection structure and local references."""

from __future__ import annotations

import ast
import json
from jsonschema import Draft202012Validator
import re
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "SKILLS.yaml"
TEXT_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".tex", ".txt", ".csv", ".jsonl", ".json"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
LOCAL_CODE_PATH_RE = re.compile(
    r"`((?:references|scripts|assets|agents)/[^`\n]+)`"
)
_ROOT_PREFIX = "/" + "root"
_HOME_PREFIX = "/" + "home"
_USERS_PREFIX = "/" + "Users"
ABSOLUTE_PATH_RE = re.compile(
    rf"(?:{_ROOT_PREFIX}/|{_HOME_PREFIX}/[^/\s]+/|{_USERS_PREFIX}/[^/\s]+/|/inspire/)"
)
SECRET_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{20,}|github_pat_|hf_[A-Za-z0-9]{30,}|"
    r"BEGIN [A-Z ]*PRIVATE KEY|Bearer [A-Za-z0-9._-]{20,})"
)
PLACEHOLDER_RE = re.compile(r"\b(?:TBD|FIXME)\b")
SCAN_EXEMPT = {
    Path("README.md"),
    Path("tools/validate_collection.py"),
    Path("acl-autoresearch/scripts/contract_lib.py"),
}


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def load_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("unterminated YAML frontmatter")
    data = yaml.safe_load(text[4:end])
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a mapping")
    return data


def resolve_local_reference(
    target: str,
    source_file: Path,
    skill_dir: Path,
) -> Path | None:
    target = target.strip().strip("<>")
    if not target or target.startswith(("http://", "https://", "mailto:", "#")):
        return None
    if any(marker in target for marker in ("<", ">", "*", "$", " ")):
        return None
    target = target.split("#", 1)[0]
    if not target:
        return None
    as_source_relative = (source_file.parent / target).resolve()
    if as_source_relative.exists():
        return as_source_relative
    as_skill_relative = (skill_dir / target).resolve()
    if as_skill_relative.exists():
        return as_skill_relative
    return as_source_relative


def check_markdown_links(
    skill_dir: Path,
    errors: list[str],
    checked: list[Path],
) -> None:
    for md_file in sorted(skill_dir.rglob("*.md")):
        text = md_file.read_text(encoding="utf-8")
        targets = MARKDOWN_LINK_RE.findall(text)
        targets.extend(LOCAL_CODE_PATH_RE.findall(text))
        for target in targets:
            resolved = resolve_local_reference(target, md_file, skill_dir)
            if resolved is None:
                continue
            if not resolved.exists():
                fail(
                    errors,
                    f"{md_file.relative_to(ROOT)}: missing local target {target!r}",
                )
            else:
                checked.append(resolved)


def check_examples(errors: list[str]) -> None:
    """Keep distributed templates and offline fixtures aligned with their input schemas."""
    skill = ROOT / "acl-autoresearch"
    examples = {
        "experiment-contract": "experiment_contract",
        "program-driven-contract": "experiment_contract",
        "paper-claim-map": "claim_map",
        "idea-lab": "idea_report",
        "derivation-spec": "derivation_spec",
        "figure-spec": "figure_spec",
        "math-checks": "math_checks",
    }
    for folder in (skill / "assets", skill / "tests/fixtures/assets"):
        for path in sorted(folder.glob("*.example.yaml")):
            schema_name = examples.get(path.name.split(".")[0])
            if schema_name is None:
                continue
            schema = json.loads((skill / "schemas" / f"{schema_name}.schema.json").read_text())
            for problem in Draft202012Validator(schema).iter_errors(yaml.safe_load(path.read_text())):
                fail(errors, f"{path.relative_to(ROOT)}: {problem.json_path}: {problem.message}")


def main() -> int:
    errors: list[str] = []
    checked_paths: list[Path] = []

    for readme_name in ("README.md", "README.en.md"):
        root_readme = ROOT / readme_name
        if not root_readme.is_file():
            fail(errors, f"missing {readme_name}")
        else:
            text = root_readme.read_text(encoding="utf-8")
            for target in MARKDOWN_LINK_RE.findall(text):
                resolved = resolve_local_reference(target, root_readme, ROOT)
                if resolved is not None and not resolved.exists():
                    fail(errors, f"{readme_name}: missing local target {target!r}")
                elif resolved is not None:
                    checked_paths.append(resolved)

    check_examples(errors)
    if (ROOT / "docs").exists():
        check_markdown_links(ROOT / "docs", errors, checked_paths)
    for schema in ROOT.glob("acl-*/schemas/*.schema.json"):
        try:Draft202012Validator.check_schema(json.loads(schema.read_text()))
        except Exception as exc:fail(errors, f"{schema.relative_to(ROOT)}: invalid schema ({type(exc).__name__})")

    if not MANIFEST.is_file():
        print(f"ERROR: missing {MANIFEST.name}")
        return 1

    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        print("ERROR: SKILLS.yaml must be a mapping")
        return 1
    skills = manifest.get("skills")
    if not isinstance(skills, list) or not skills:
        print("ERROR: SKILLS.yaml must define a non-empty skills list")
        return 1

    manifest_names: set[str] = set()
    for entry in skills:
        if not isinstance(entry, dict):
            fail(errors, "SKILLS.yaml entry is not a mapping")
            continue
        name = entry.get("name")
        path = entry.get("path")
        if not isinstance(name, str) or not isinstance(path, str):
            fail(errors, "SKILLS.yaml entry needs string name and path")
            continue
        if name in manifest_names:
            fail(errors, f"duplicate manifest skill {name}")
        manifest_names.add(name)
        if not name.startswith("acl-"):
            fail(errors, f"{name}: skill name must start with 'acl-'")
        if not NAME_RE.fullmatch(name):
            fail(errors, f"{name}: skill name is not lowercase kebab-case")
        skill_dir = ROOT / path
        skill_file = skill_dir / "SKILL.md"
        if not skill_dir.is_dir():
            fail(errors, f"{name}: missing directory {path}")
            continue
        if not skill_file.is_file():
            fail(errors, f"{name}: missing {path}/SKILL.md")
            continue
        try:
            frontmatter = load_frontmatter(skill_file)
        except (ValueError, yaml.YAMLError) as exc:
            fail(errors, f"{name}: invalid frontmatter: {exc}")
            continue
        if frontmatter.get("name") != name:
            fail(
                errors,
                f"{name}: frontmatter name is {frontmatter.get('name')!r}",
            )
        if Path(path).name != name:
            fail(errors, f"{name}: folder name and manifest path disagree")
        description = frontmatter.get("description")
        if not isinstance(description, str) or len(description.strip()) < 40:
            fail(errors, f"{name}: description is missing or too short")
        body = skill_file.read_text(encoding="utf-8")
        if PLACEHOLDER_RE.search(body):
            fail(errors, f"{name}: unfinished placeholder in SKILL.md")

        agent_file = skill_dir / "agents" / "openai.yaml"
        if not agent_file.is_file():
            fail(errors, f"{name}: missing agents/openai.yaml")
        else:
            try:
                agent = yaml.safe_load(agent_file.read_text(encoding="utf-8"))
            except yaml.YAMLError as exc:
                fail(errors, f"{name}: invalid openai.yaml: {exc}")
            else:
                prompt = (
                    agent.get("interface", {}).get("default_prompt", "")
                    if isinstance(agent, dict)
                    else ""
                )
                if f"${name}" not in prompt:
                    fail(errors, f"{name}: default_prompt must reference ${name}")

        for upstream in entry.get("upstream", []):
            if upstream not in manifest_names and upstream not in {
                item.get("name") for item in skills if isinstance(item, dict)
            }:
                fail(errors, f"{name}: unknown upstream skill {upstream}")
        for downstream in entry.get("downstream", []):
            if downstream not in {
                item.get("name") for item in skills if isinstance(item, dict)
            }:
                fail(errors, f"{name}: unknown downstream skill {downstream}")
        returns_to = entry.get("returns_to")
        if returns_to is not None and returns_to not in {
            item.get("name") for item in skills if isinstance(item, dict)
        }:
            fail(errors, f"{name}: unknown returns_to skill {returns_to}")

        check_markdown_links(skill_dir, errors, checked_paths)

        for py_file in sorted(skill_dir.rglob("*.py")):
            try:
                ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            except SyntaxError as exc:
                fail(errors, f"{py_file.relative_to(ROOT)}: Python syntax error: {exc}")

        if (skill_dir / "README.md").exists():
            fail(errors, f"{name}: remove duplicate skill-local README.md")
        if list(skill_dir.rglob("__pycache__")):
            fail(errors, f"{name}: remove __pycache__ before delivery")
        if list(skill_dir.rglob("*.pyc")):
            fail(errors, f"{name}: remove .pyc files before delivery")

    gates = manifest.get("gates")
    if gates is not None and not isinstance(gates, dict):
        fail(errors, "SKILLS.yaml gates must be a mapping")
    elif isinstance(gates, dict):
        arr = gates.get("arr_readiness")
        if not isinstance(arr, dict):
            fail(errors, "SKILLS.yaml must define the arr_readiness gate")
        else:
            owner = arr.get("owner")
            if owner not in manifest_names and owner not in {
                item.get("name") for item in skills if isinstance(item, dict)
            }:
                fail(errors, f"arr_readiness: unknown owner {owner!r}")
            script = arr.get("script")
            if not isinstance(script, str) or not (ROOT / script).is_file():
                fail(errors, "arr_readiness: script must point to an existing file")
            receipt = arr.get("receipt")
            if not isinstance(receipt, str) or not receipt.strip():
                fail(errors, "arr_readiness: receipt path is missing")
            if arr.get("terminal") is not True:
                fail(errors, "arr_readiness: terminal must be true (no automatic submission)")
            body_pages = arr.get("body_pages")
            if not isinstance(body_pages, dict) or body_pages.get("long") != 8 or body_pages.get("short") != 4:
                fail(errors, "arr_readiness: body_pages must be long=8 and short=4")
            evidence = arr.get("evidence")
            if not isinstance(evidence, list) or not evidence:
                fail(errors, "arr_readiness: evidence list is missing")
            else:
                for target in evidence:
                    if (
                        not isinstance(target, str)
                        or not target
                        or Path(target).is_absolute()
                        or ".." in Path(target).parts
                    ):
                        fail(errors, f"arr_readiness: invalid evidence path {target!r}")

    root_skill_dirs = {
        child.name
        for child in ROOT.iterdir()
        if child.is_dir() and not child.name.startswith(".") and (child / "SKILL.md").is_file()
    }
    if root_skill_dirs != manifest_names:
        fail(
            errors,
            "root SKILL.md directories do not match manifest: "
            f"extra={sorted(root_skill_dirs - manifest_names)}, "
            f"missing={sorted(manifest_names - root_skill_dirs)}",
        )

    text_files = [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and not any(part.startswith(".") for part in path.relative_to(ROOT).parts)
        and path.suffix.lower() in TEXT_SUFFIXES
    ]
    for path in text_files:
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(ROOT)
        if rel in SCAN_EXEMPT:
            continue
        if ABSOLUTE_PATH_RE.search(text):
            fail(errors, f"{rel}: personal or machine-specific absolute path")
        if SECRET_RE.search(text):
            fail(errors, f"{rel}: possible credential material")

    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"  - {error}")
        return 1

    unique_targets = {path.resolve() for path in checked_paths}
    print(
        "Validation passed: "
        f"{len(skills)} skills, "
        f"{len(unique_targets)} local targets, "
        f"{len(text_files)} text files."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
