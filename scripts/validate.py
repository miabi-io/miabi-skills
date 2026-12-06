#!/usr/bin/env python3
"""Check that every skill is well-formed and every manifest example matches the Miabi schema."""

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_URL = "https://docs.miabi.io/schema/miabi.io-v1.schema.json"
# Pipeline and Template documents have their own formats that the resource schema does not cover.
UNSCHEMED_KINDS = {"Pipeline", "Template"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
YAML_BLOCK_RE = re.compile(r"^```ya?ml[^\n]*\n(.*?)^```", re.S | re.M)
LINK_RE = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
FORBIDDEN = [
    (re.compile(r"\bnip\.io\b"), "private test host"),
    (re.compile(r"\b10\.25\.\d+\.\d+\b"), "private test IP"),
    (re.compile(r"\bmb_[0-9a-f]{16,}"), "Miabi API token"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
]


class Report:
    def __init__(self):
        self.errors = []
        self.checked = 0

    def error(self, path, message):
        self.errors.append(f"{path.relative_to(ROOT)}: {message}")


def load_schema(source):
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source, timeout=30) as resp:
            return json.load(resp)
    return json.loads(Path(source).read_text())


def frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end < 0:
        return None
    return yaml.safe_load(text[4:end])


def check_skill(skill_dir, report):
    path = skill_dir / "SKILL.md"
    if not path.is_file():
        report.error(skill_dir, "missing SKILL.md")
        return
    meta = frontmatter(path.read_text())
    if not isinstance(meta, dict):
        report.error(path, "missing YAML frontmatter")
        return
    name, description = meta.get("name"), meta.get("description")
    if name != skill_dir.name:
        report.error(path, f"frontmatter name {name!r} must equal the directory name {skill_dir.name!r}")
    if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > 64:
        report.error(path, "name must be kebab-case, at most 64 characters")
    if not isinstance(description, str) or not description.strip():
        report.error(path, "description is required")
    elif len(description) > 1024:
        report.error(path, f"description is {len(description)} characters; the limit is 1024")


def validate_doc(doc, where, validator, report):
    report.checked += 1
    for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        location = "/".join(map(str, err.absolute_path)) or "(document)"
        report.error(where, f"{doc.get('kind')}/{doc.get('metadata', {}).get('name')}: {location}: {err.message[:300]}")


def check_examples(path, validator, report):
    text = path.read_text()
    section_kind = None
    sections = re.split(r"^## (\w+)\s*$", text, flags=re.M)
    # re.split with one group yields [preamble, kind, body, kind, body, ...].
    chunks = [(None, sections[0])] + list(zip(sections[1::2], sections[2::2]))
    for section_kind, body in chunks:
        for block in YAML_BLOCK_RE.findall(body):
            try:
                docs = [d for d in yaml.safe_load_all(block) if d is not None]
            except yaml.YAMLError as exc:
                report.error(path, f"YAML does not parse: {exc}")
                continue
            for doc in docs:
                if not isinstance(doc, dict):
                    continue
                if doc.get("apiVersion") == "miabi.io/v1":
                    if doc.get("kind") not in UNSCHEMED_KINDS:
                        validate_doc(doc, path, validator, report)
                elif set(doc) <= {"spec", "metadata"} and "spec" in doc and section_kind:
                    # A field-reference fragment under a "## <Kind>" heading: validate it as that kind.
                    wrapped = {
                        "apiVersion": "miabi.io/v1",
                        "kind": section_kind,
                        "metadata": doc.get("metadata") or {"name": "example"},
                        "spec": doc["spec"],
                    }
                    validate_doc(wrapped, path, validator, report)


def check_links(path, report):
    for target in LINK_RE.findall(path.read_text()):
        if re.match(r"^[a-z]+:", target):
            continue
        if not (path.parent / target).exists():
            report.error(path, f"broken link: {target}")


def check_forbidden(path, report):
    text = path.read_text()
    for pattern, label in FORBIDDEN:
        if pattern.search(text):
            report.error(path, f"contains a {label}; public skills must use example values")


def check_indexes(skill_names, report):
    for index in ("README.md", "SKILLS.md"):
        text = (ROOT / index).read_text()
        for name in skill_names:
            if f"skills/{name}/" not in text:
                report.error(ROOT / index, f"does not list skill {name!r}")


def check_plugin(report):
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    names = [p.get("name") for p in market.get("plugins", [])]
    if plugin.get("name") not in names:
        report.error(ROOT / ".claude-plugin/marketplace.json", f"does not list plugin {plugin.get('name')!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", default=SCHEMA_URL, help="schema URL or file (default: %(default)s)")
    args = parser.parse_args()

    validator = jsonschema.Draft202012Validator(load_schema(args.schema))
    report = Report()

    skill_dirs = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    for skill_dir in skill_dirs:
        check_skill(skill_dir, report)
    check_indexes([d.name for d in skill_dirs], report)
    check_plugin(report)

    for path in sorted(ROOT.rglob("*.md")):
        if any(part in {".git", "results", "node_modules"} for part in path.parts):
            continue
        check_forbidden(path, report)
        check_links(path, report)
        if "skills" in path.parts:
            check_examples(path, validator, report)

    for line in report.errors:
        print(f"error: {line}")
    print(f"{len(skill_dirs)} skills, {report.checked} manifest documents, {len(report.errors)} errors")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
