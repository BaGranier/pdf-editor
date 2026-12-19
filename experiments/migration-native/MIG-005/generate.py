"""Generate TypeScript and Rust declarations from the two neutral schemas."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FILES = ("legacy.schema.json", "contract.schema.json")
SCALAR_TS = {
    "string": "string",
    "boolean": "boolean",
    "integer": "number",
    "number": "number",
    "null": "null",
}
SCALAR_RS = {
    "string": "String",
    "boolean": "bool",
    "integer": "i64",
    "number": "f64",
    "null": "Null",
}


def schemas() -> tuple[dict, dict]:
    legacy, contract = [json.loads((HERE / file).read_text()) for file in FILES]
    assert not legacy["$defs"].keys() & contract["$defs"].keys()
    return legacy, contract


def reference(node: dict) -> str:
    return node["$ref"].rsplit("/", 1)[-1]


def arms(node: dict) -> list:
    return node.get("oneOf", node.get("anyOf", []))


def pascal(word: str) -> str:
    word = "".join(
        part[0].upper() + part[1:] for part in re.findall(r"[a-zA-Z0-9]+", word)
    )
    return "N" + word if word[:1].isdigit() else word


def field_name(word: str) -> str:
    value = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", word)
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    value = value.replace("-", "_").lower()
    return (
        "r#" + value
        if value in {"type", "ref", "match", "struct", "enum", "async"}
        else value
    )


def typescript(node: dict) -> str:
    if "$ref" in node:
        return reference(node)
    if "const" in node:
        return json.dumps(node["const"])
    if "enum" in node:
        return " | ".join(json.dumps(value) for value in node["enum"])
    if variants := arms(node):
        return " | ".join(typescript(member) for member in variants)
    kind = node.get("type")
    if kind == "object":
        required = node.get("required", [])
        fields = (
            f'{json.dumps(key)}{"" if key in required else "?"}: {typescript(value)}'
            for key, value in node.get("properties", {}).items()
        )
        return "{ " + "; ".join(fields) + " }"
    if kind == "array":
        return f"Array<{typescript(node['items'])}>"
    if kind in SCALAR_TS:
        return SCALAR_TS[kind]
    raise ValueError(f"Unknown TypeScript schema form {node}")


class RustTypes:
    def __init__(self) -> None:
        self.declarations: dict[str, str] = {}

    def add(self, name: str, declaration: str) -> None:
        if name in self.declarations and self.declarations[name] != declaration:
            raise ValueError(f"Colliding Rust type {name}")
        self.declarations[name] = declaration

    def type_name(self, name: str, node: dict) -> str:
        if "$ref" in node:
            return reference(node)
        if "const" in node:
            wire = json.dumps(node["const"])
            self.add(
                name,
                f"/// Wire literal {wire}.\n#[derive(Debug, Clone)]\npub struct {name};",
            )
            return name
        if "enum" in node:
            variants = [
                f"    /// Wire value {json.dumps(value)}.\n    Value{pascal(str(value))},"
                for value in node["enum"]
            ]
            self.enum(name, variants)
            return name
        if variants := arms(node):
            values = [value for value in variants if value.get("type") != "null"]
            if len(values) == 1 and len(variants) == 2:
                return f"Nullable<{self.type_name(name, values[0])}>"
            members = []
            for index, member in enumerate(variants, start=1):
                child = self.type_name(f"{name}Variant{index}", member)
                members.append(f"    Variant{index}({child}),")
            self.enum(name, members)
            return name
        kind = node.get("type")
        if kind == "object":
            fields = []
            required = node.get("required", [])
            for key, value in node.get("properties", {}).items():
                child = self.type_name(name + pascal(key), value)
                if key not in required:
                    child = f"Option<{child}>"
                fields.append(
                    f"    /// Wire key {json.dumps(key)}.\n    pub {field_name(key)}: {child},"
                )
            heading = f"#[derive(Debug, Clone)]\npub struct {name} {{"
            self.add(name, "\n".join([heading, *fields, "}"]))
            return name
        if kind == "array":
            return f"Vec<{self.type_name(name + 'Item', node['items'])}>"
        if kind in SCALAR_RS:
            minimum = node.get("minimum", -1)
            return "u64" if kind == "integer" and minimum >= 0 else SCALAR_RS[kind]
        raise ValueError(f"Unknown Rust schema form {node}")

    def enum(self, name: str, members: list[str]) -> None:
        heading = f"#[derive(Debug, Clone)]\npub enum {name} {{"
        self.add(name, "\n".join([heading, *members, "}"]))


def render() -> dict[str, str]:
    historical, contract = schemas()
    defs = {
        **historical["$defs"],
        **contract["$defs"],
        "WireMessage": {"oneOf": contract["oneOf"]},
    }
    rust = RustTypes()
    lines = ["// Generated by generate.py. Edit the JSON schemas.\n"]
    for name in sorted(defs):
        node = defs[name]
        lines.append(f"export type {name} = {typescript(node)};")
        output = rust.type_name(name, node)
        if output != name:
            rust.add(name, f"pub type {name} = {output};")
    head = (
        "// Generated by generate.py. Edit the JSON schemas.\n"
        "// Field shapes only. Decode and validate the neutral wire contract before use.\n"
        "#[derive(Debug, Clone)]\npub struct Null;\n"
        "#[derive(Debug, Clone)]\npub enum Nullable<T> { Null, Value(T) }"
    )
    return {
        "contract.ts": "\n".join(lines) + "\n",
        "contract.rs": "\n\n".join([head, *rust.declarations.values()]) + "\n",
    }


def compile_examples() -> str:
    _, contract = schemas()
    fixtures = json.loads((HERE / "examples.json").read_text())
    declarations = {"Ready", "ComposeResult", "OrganizeExportPlan"}
    lines = []
    for code, spec in contract["x-operations"].items():
        case = fixtures["operations"][code]
        for label, name in (
            ("input", spec["input"] or "Ready"),
            ("output", spec["output"]),
        ):
            declarations.add(name)
            lines.append(f"const {code}_{label}: {name} = {json.dumps(case[label])};")
    for dialect in ("v1", "v2"):
        sample = json.dumps(fixtures["historicalExport"][dialect])
        lines.append(f"const historical_{dialect}: OrganizeExportPlan = {sample};")
    invalid = json.dumps(fixtures["historicalExport"]["unsafeLegacyResult"])
    lines.extend(
        [
            "// @ts-expect-error a single historical marker cannot satisfy ComposeResult",
            f"const oneMarker: ComposeResult = {invalid};",
        ]
    )
    imports = ", ".join(sorted(declarations))
    return "\n".join([f'import type {{ {imports} }} from "./contract";', *lines]) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    config = parser.parse_args()
    destination = config.destination.resolve()
    if not destination.is_relative_to(ROOT / "data/output/MIG-005"):
        parser.error("Choose a fresh directory within data/output/MIG-005.")
    destination.mkdir(parents=True, exist_ok=False)
    for name, content in {**render(), "examples.check.ts": compile_examples()}.items():
        (destination / name).write_text(content, encoding="utf-8")
