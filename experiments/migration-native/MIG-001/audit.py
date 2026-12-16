"""Reconstruct the MIG-001 source inventory offline. Never build or grant rights."""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import re
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "a39a9681310ce610f82c8f454572e81ee39ce4fd"
NOTICES_REVISION = "7aea01b61b98c2273e7675a856f244738a799ee9"
WRAPPER = "mupdf-0.8.0.crate"
SYS = "mupdf-sys-0.8.0.crate"
Files = dict[str, bytes]
Rows = list[list[str]]


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def subset(files: Files, prefix: str) -> Files:
    return {k[len(prefix) :]: v for k, v in files.items() if k.startswith(prefix)}


def digest(files: Files) -> str:
    require(files, "source absente")
    return sha("".join(f"{sha(v)}  {k}\n" for k, v in sorted(files.items())).encode())


def read_inputs(cache: Path) -> Files:
    files: Files = {}
    for line in (HERE / "inputs.tsv").read_text().splitlines():
        name, expected, url = line.split("\t")
        require(Path(name).name == name and name not in files, f"entrée {name}")
        path = cache / name
        require(path.is_file() and not path.is_symlink(), f"entrée absente {name}")
        data = path.read_bytes()
        if name.endswith(".json"):
            tree = json.loads(data)
            require(not tree["truncated"] and tree["sha"] in url, name)
            items = sorted((i["type"], i["path"], i["sha"]) for i in tree["tree"])
            data = json.dumps([tree["sha"], items], separators=(",", ":")).encode()
        require(sha(data) == expected, f"SHA-256 {name}")
        files[name] = data
    return files


def unpack(name: str, data: bytes) -> Files:
    files: Files = {}
    prefix = name.removesuffix(".crate") + "/"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            if not member.isfile():
                continue
            path = member.name.removeprefix(prefix)
            stream = archive.extractfile(member)
            if path == member.name or path in files or stream is None:
                raise ValueError(f"membre {name}")
            files[path] = stream.read()
    return files


def verify_sources(files: Files, rust: Files, sys_crate: Files) -> Rows:
    trees = {k[:-5]: json.loads(v) for k, v in files.items() if k.endswith(".json")}
    indexes = {k: {p: h for _, p, h in t[1]} for k, t in trees.items()}
    for parent, path, child in [
        ("tree", "mupdf-sys/mupdf", "ctree"),
        ("freetype", "subprojects/dlg", "dlg"),
    ]:
        require(indexes[parent][path] == trees[child][0], path)
    for kind, path, commit in trees["ctree"][1]:
        if kind == "commit":
            require(trees[path.split("/")[-1]][0] == commit, path)
    groups: dict[str, Files] = {}
    for archive in (rust, sys_crate):
        meta = json.loads(archive[".cargo_vcs_info.json"])
        require(meta["git"]["sha1"] == trees["tree"][0], "révision wrapper")
        for path, data in archive.items():
            if path in {".cargo_vcs_info.json", "Cargo.lock", "Cargo.toml"}:
                continue
            key = "tree"
            if path.startswith("mupdf/thirdparty/"):
                _, _, key, path = path.split("/", 3)
                if key == "freetype" and path.startswith("subprojects/dlg/"):
                    key, path = "dlg", path.removeprefix("subprojects/dlg/")
            elif path.startswith("mupdf/"):
                key, path = "ctree", path[6:]
            else:
                path = (
                    Path(meta["path_in_vcs"]) / path.removesuffix(".orig")
                ).as_posix()
            require(indexes[key].get(path) == blob(data), f"blob {key}/{path}")
            groups.setdefault(key, {})[path] = data
    require(groups.keys() == indexes.keys(), "arbre sans preuve")
    for line in (HERE / "inputs.tsv").read_text().splitlines():
        name, _, url = line.split("\t")
        if "raw.githubusercontent.com/ArtifexSoftware/" in url:
            rev, path = url.split("/", 5)[-1].split("/", 1)
            key = next(k for k, t in trees.items() if t[0] == rev)
            require(blob(files[name]) == indexes[key].get(path), name)
    rows = [["arbre", "revision_git", "blobs_comparés", "sha256_sous_ensemble"]]
    for key, group in sorted(groups.items()):
        rows.append([key, trees[key][0], str(len(group)), digest(group)])
    return rows


def patches(sys_crate: Files) -> Rows:
    build = sys_crate["build.rs"].decode()
    strings = re.findall(
        r'^ +("(?:[^"\\]|\\.)*"),$',
        build.split("let patches = [")[1].split("];")[0],
        re.M,
    )
    require(len(strings) == 15, "correctifs de fontes")
    font_pairs = [
        (json.loads(strings[i]), json.loads(strings[i + 1])) for i in range(1, 15, 3)
    ]
    store = re.findall(r'^    let (?:old|new) = (".*");$', build, re.M)
    require(len(store) == 2, "correctif de cache")
    rows = [["cible", "fichier", "modifications", "sha256_avant", "sha256_simulé"]]
    for stem, pairs in (
        ("font", font_pairs),
        ("store", [(json.loads(store[0]), json.loads(store[1]))]),
    ):
        path = f"mupdf/source/fitz/{stem}.c"
        data = sys_crate[path]
        text = data.decode().replace("\r\n", "\n")
        for old, new in pairs:
            require(
                text.count(old) == 1 and new not in text,
                f"patch absent ou ambigu {path}",
            )
            text = text.replace(old, new, 1)
        rows.append(["toutes", path, str(len(pairs)), sha(data), sha(text.encode())])
    path = "mupdf/source/fitz/geometry.c"
    data = sys_crate[path]
    require(b"NAN" in data, "patch NAN")
    rows.append(
        [
            "MSVC",
            path,
            str(data.count(b"NAN")),
            sha(data),
            sha(data.replace(b"NAN", b"(0.0/0.0)")),
        ]
    )
    path = "mupdf/platform/win32/libresources.vcxproj"
    data = sys_crate[path]
    lines = data.decode().splitlines()
    kept = [
        line for line in lines if not re.search(r"fonts\\(han|droid|noto|sil)\\", line)
    ]
    require(len(kept) < len(lines), "patch ressources")
    rows.append(
        [
            "MSVC",
            path,
            str(len(lines) - len(kept)),
            sha(data),
            sha("\n".join(kept).encode()),
        ]
    )
    return rows


def dependency_edges(rust: Files, sys_crate: Files) -> Rows:
    """Map lock entries, including inactive platform, dev and optional edges."""
    rows = [["lock", "parent", "dépendance"]]
    for root, archive in (("mupdf", rust), ("mupdf-sys", sys_crate)):
        packages = tomllib.loads(archive["Cargo.lock"].decode())["package"]
        keys = [p["name"] + " " + p["version"] for p in packages]
        graph: dict[str, list[str]] = {}
        for key, package in zip(keys, packages, strict=True):
            graph[key] = []
            for dep in package.get("dependencies", []):
                matches = [k for k in keys if k == dep or k.startswith(dep + " ")]
                require(len(matches) == 1, f"résolution ambiguë {dep}")
                graph[key].append(matches[0])
                rows.append([root, key, matches[0]])
        seen: set[str] = set()
        todo = [root + " 0.8.0"]
        while todo:
            current = todo.pop()
            if current not in seen:
                seen.add(current)
                todo.extend(graph[current])
        require(len(seen) == len(keys), f"graphe incomplet {root}")
    return rows


def variants(rust: Files, sys_crate: Files) -> Rows:
    manifest = tomllib.loads(rust["Cargo.toml"].decode())
    dep = manifest["dependencies"]["mupdf-sys"]
    require(
        dep["version"] == "0.8.0"
        and not dep["default-features"]
        and dep["features"] == ["zerocopy"],
        "sys",
    )
    features = manifest["features"]
    require(
        features == tomllib.loads(rust["Cargo.toml.orig"].decode())["features"],
        "manifestes",
    )
    for path, markers in {
        "build.rs": [
            'self.make_bool("extract", docx_output)',
            'self.make_bool("tesseract", tesseract)',
            'self.fz_enable("DOCX_OUTPUT", docx_output)',
            "if let Self::Make(m) = self",
        ],
        "make.rs": ['self.make_bool("USE_TESSERACT", cfg!(feature = "tesseract"))'],
        "mupdf/Makerules": [
            "ifeq ($(extract),no)",
            "USE_EXTRACT := no",
            "USE_TESSERACT := yes",
        ],
        "mupdf/Makethird": [
            "USE_LEPTONICA := yes",
            "THIRD_SRC += $(EXTRACT_SRC)",
            "THIRD_SRC += $(TESSERACT_SRC)",
        ],
        "mupdf/include/mupdf/fitz/config.h": [
            "!defined(HAVE_LEPTONICA) || !defined(HAVE_TESSERACT)",
            "#define OCR_DISABLED",
        ],
    }.items():
        require(all(m.encode() in sys_crate[path] for m in markers), f"règles {path}")
    xml = sys_crate["mupdf/platform/win32/libmupdf.vcxproj"].decode()
    release = re.search(
        r'<ItemDefinitionGroup Condition="[^"]*Release\|x64[^"]*">(.*?)</ItemDefinitionGroup>',
        xml,
        re.S,
    )
    require(
        release
        and all(
            s in release[1]
            for s in ["HAVE_TESSERACT", "HAVE_LEPTONICA", "MultiThreadedDLL"]
        ),
        "MSVC",
    )
    require(
        "libextract.vcxproj" in xml and "libtesseract.vcxproj" in xml, "références MSVC"
    )
    rows = [
        [
            "triple",
            "minimum_proposé",
            "variante",
            "features_wrapper",
            "features_sys",
            "Make_tesseract",
            "Make_extract",
            "FZ_ENABLE_DOCX_OUTPUT",
            "références_OCR_Extract_MSBuild",
            "binaire",
        ]
    ]
    for triple, minimum in [
        ("x86_64-pc-windows-msvc", "Windows 11 x64"),
        ("x86_64-unknown-linux-gnu", "Ubuntu 22.04 x64"),
        ("aarch64-apple-darwin", "macOS 14 arm64"),
        ("x86_64-apple-darwin", "macOS 14 Intel"),
    ]:
        msvc = triple.endswith("msvc")
        for variant in ["B", "T", "D", "TD", "DEF"]:
            flags = ["base14-fonts"]
            if variant == "DEF":
                flags = features["default"]
            else:
                if "T" in variant:
                    flags.append("tesseract")
                if "D" in variant:
                    flags.append("docx-output")
            forwarded = [
                v.removeprefix("mupdf-sys/")
                for f in flags
                for v in features[f]
                if v.startswith("mupdf-sys/")
            ]
            ocr, docx = "tesseract" in forwarded, "docx-output" in forwarded
            require(
                (ocr, docx)
                == (variant in ("T", "TD", "DEF"), variant in ("D", "TD", "DEF")),
                variant,
            )
            rows.append(
                [
                    triple,
                    minimum,
                    variant,
                    ",".join(flags),
                    ",".join(["zerocopy", *forwarded]),
                    "N/A" if msvc else str(int(ocr)),
                    "N/A" if msvc else str(int(docx)),
                    str(int(docx)),
                    "oui" if msvc else "N/A",
                    "INCONNU",
                ]
            )
    return rows


def literal(script: str, field: str) -> object:
    module = ast.parse((ROOT / "scripts" / script).read_bytes())
    return next(
        ast.literal_eval(n.value)
        for n in module.body
        if isinstance(n, ast.Assign)
        and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id == field
    )


class Inventory:
    def __init__(self) -> None:
        self.rows: Rows = [
            [
                "artefact",
                "version",
                "empreinte",
                "source",
                "notice",
                "licence_indicative",
                "portée",
                "obligation_ou_inconnue",
                "étude_banc",
                "intégration",
                "redistribution",
                "approbateur",
            ]
        ]

    def add(
        self,
        name: str,
        version: str,
        checksum: str,
        source: str,
        notice: str,
        license_id: str,
        scope: str,
        action: str,
    ) -> None:
        self.rows.append(
            [
                name,
                version,
                checksum,
                source,
                notice,
                license_id,
                scope,
                action,
                "INCONNUE",
                "SUSPENDUE",
                "SUSPENDUE",
                "INCONNU",
            ]
        )

    def crates(self, files: Files, rust: Files, sys_crate: Files) -> None:
        locks = [
            tomllib.loads(a["Cargo.lock"].decode())["package"]
            for a in (rust, sys_crate)
        ]
        checksums = {
            f"{p['name']}-{p['version']}.crate": p["checksum"]
            for p in locks[0]
            if "checksum" in p
        }
        require(
            set(checksums) | {WRAPPER} == {k for k in files if k.endswith(".crate")},
            "fermeture lock",
        )
        for p in locks[1]:
            if "checksum" in p:
                require(
                    checksums[f"{p['name']}-{p['version']}.crate"] == p["checksum"],
                    "locks divergents",
                )
        for name in sorted(checksums.keys() | {WRAPPER}):
            if name != WRAPPER:
                require(sha(files[name]) == checksums[name], name)
            archive = unpack(name, files[name])
            package = tomllib.loads(archive["Cargo.toml"].decode())["package"]
            require(f"{package['name']}-{package['version']}.crate" == name, name)
            notices = sorted(
                k
                for k in archive
                if re.match(r"(?i)^(licen[cs]e|notice|ofl|copyright|copying)", k)
            )
            notice = " + ".join(notices) or "? texte racine absent"
            scope = "lock wrapper, sélection inconnue"
            action = "Confirmer expression, titulaires, textes et code lié/généré"
            if name in (WRAPPER, SYS):
                scope = "toutes"
                action = (
                    "Confirmer octroi wrapper et sys, AGPL, modifications et sources"
                )
            elif package["name"] in (
                "cc",
                "bindgen",
                "pkg-config",
                "regex",
                "clang-sys",
            ):
                scope = "build sys"
            elif package["name"] == "font-kit":
                scope = "DEF (system-fonts)"
            elif package["name"] in (
                "once_cell",
                "percent-encoding",
                "zerocopy",
            ) or name.startswith("bitflags-2."):
                scope = "toutes, direct wrapper"
            elif name.startswith("mupdf-fonts-"):
                scope = "hors options"
            self.add(
                name,
                package["version"],
                sha(files[name]),
                name,
                notice,
                package.get("license", "?"),
                scope,
                action,
            )
            if name.startswith("mupdf-fonts-"):
                for path, data in sorted(subset(archive, "fonts/").items()):
                    self.add(
                        name + "/" + path,
                        package["version"],
                        sha(data),
                        name + "/fonts/" + path,
                        notice,
                        package["license"],
                        scope,
                        "Confirmer famille, noms réservés, incorporation et sous-ensemble",
                    )

    def native(self, files: Files, sys_crate: Files, rust: Files, trees: Rows) -> None:
        c = subset(sys_crate, "mupdf/")
        require(
            b'FZ_VERSION "1.27.2"' in c["include/mupdf/fitz/version.h"], "FZ_VERSION"
        )
        hashes = {k: (rev, h) for k, rev, _, h in trees[1:]}
        self.add(
            "MuPDF C",
            "1.27.2",
            hashes["ctree"][1],
            "ctree + patches.tsv",
            "mupdf/COPYING",
            "AGPL-3.0-or-later (version.h)",
            "toutes",
            "Artifex, sources modifiées, dates et politique Producer",
        )
        for path in [
            "build.rs",
            "msbuild.rs",
            "make.rs",
            "docs.rs",
            "Cargo.lock",
            "Cargo.toml",
            "Cargo.toml.orig",
        ]:
            self.add(
                "sys/" + path,
                "0.8.0",
                sha(sys_crate[path]),
                SYS + "/" + path,
                "? sys",
                "AGPL-3.0 déclarée",
                "build",
                "Octroi et outils à confirmer",
            )
        for path in ["Cargo.lock", "Cargo.toml", "Cargo.toml.orig"]:
            self.add(
                "rust/" + path,
                "0.8.0",
                sha(rust[path]),
                WRAPPER + "/" + path,
                "LICENSE",
                "AGPL-3.0 déclarée",
                "build",
                "Résolution des bancs à figer",
            )
        with (HERE / "thirdparty.tsv").open() as stream:
            policies = list(csv.reader(stream, delimiter="\t"))[1:]
        require(
            {r[0] for r in policies} == set(hashes) - {"tree", "ctree"}, "tiers omis"
        )
        for key, version, scope, license_id, notice, action in policies:
            prefix = "freetype/subprojects/dlg" if key == "dlg" else key
            for n in notice.split(" + "):
                require(
                    files[n[1:]]
                    if n.startswith("@")
                    else c[f"thirdparty/{prefix}/{n}"],
                    n,
                )
            self.add(
                key,
                version + " " + hashes[key][0],
                hashes[key][1],
                "thirdparty/" + prefix,
                notice,
                license_id,
                "Make " + scope + " / MSVC à examiner",
                action,
            )
        for name in ("hexdump.sh", "runhyphen.sh", "tocff.sh"):
            self.add(
                name,
                "1.27.2",
                sha(files[name]),
                "@" + name,
                "? portée COPYING",
                "?",
                "régénération",
                "Confirmer titulaires et outils externes",
            )
        for path in (
            "Makefile",
            "Makerules",
            "Makelists",
            "Makethird",
            "include/mupdf/fitz/config.h",
            "include/mupdf/fitz/version.h",
            "platform/win32/libmupdf.vcxproj",
            "scripts/bin2coff.c",
        ):
            self.add(
                path,
                "1.27.2",
                sha(c[path]),
                "ctree/" + path,
                "mupdf/COPYING",
                "AGPL à vérifier par fichier",
                "build",
                "Confirmer modifications et outillage",
            )
        self.add(
            "wrapper C",
            "0.8.0",
            digest(subset(sys_crate, "wrapper/")),
            SYS + "/wrapper/",
            "? sys",
            "AGPL-3.0 déclarée",
            "toutes",
            "Établir titulaires et octroi des shims C",
        )
        for path, data in sorted(c.items()):
            if path.startswith("generated/resources/") and path.endswith(".c"):
                raw = bytes.fromhex(
                    "".join(re.findall(r"\\x([0-9a-f]{2})", data.decode()))
                )
                origin = path.removeprefix("generated/").removesuffix(".c")
                require(raw == c[origin], f"ressource générée {path}")
                self.add(
                    path,
                    "1.27.2",
                    sha(data),
                    origin,
                    "voir ressource source",
                    "selon ressource",
                    "Make sans objcopy",
                    "Comparer octets et objet lié",
                )
            if path.startswith("resources/fonts/urw/") and path.endswith(".cff"):
                self.add(
                    path,
                    "URW 2016",
                    sha(data),
                    "ctree/" + path,
                    "@OFL.txt",
                    "OFL-1.1",
                    "toutes",
                    "URW++, vérifier source Type 1, conversion, noms et incorporation",
                )
            elif path.startswith("source/fitz/icc/"):
                self.add(
                    path,
                    "1.27.2",
                    sha(data),
                    "ctree/" + path,
                    "? profil",
                    "?",
                    "toutes",
                    "Origine et permission du profil ICC",
                )
            elif path.startswith("thirdparty/zint/backend/fonts/"):
                license_id = (
                    "Apache-2.0 Arimo" if "normal" in path else "OCR-B droit à établir"
                )
                self.add(
                    path,
                    "zint",
                    sha(data),
                    path,
                    "en-tête",
                    license_id,
                    "barcode",
                    "Vérifier dérivation et incorporation",
                )
            elif path.endswith(
                (
                    "template.docx",
                    "template.odt",
                    "docx_template_build.py",
                    "docx_template.c",
                    "odt_template.c",
                )
            ):
                self.add(
                    path,
                    "extract",
                    sha(data),
                    path,
                    "extract/COPYING à confirmer",
                    "?",
                    "D TD DEF / MSVC ?",
                    "Droits modèles et générateur",
                )
        for prefix, license_id, scope in [
            ("source/pdf/cmaps/", "? CMaps", "toutes"),
            (
                "thirdparty/zxing-cpp/core/src/libzueci/",
                "BSD-3-Clause (zueci.c)",
                "barcode",
            ),
        ]:
            self.add(
                prefix,
                "sys 0.8.0",
                digest(subset(c, prefix)),
                prefix,
                "en-têtes à compléter",
                license_id,
                scope,
                "Vérifier avis par fichier",
            )

    def languages(self, files: Files, sys_crate: Files) -> None:
        pins = literal("prepare-ocr-resources.py", "FILES")
        revision = literal("prepare-ocr-resources.py", "REVISION")
        require(isinstance(pins, dict) and isinstance(revision, str), "OCR")
        for name, checksum in pins.items():
            require(sha(files[name]) == checksum, name)
            self.add(
                "tessdata/" + name,
                revision,
                checksum,
                "tessdata_fast/" + name,
                "@LICENSE",
                "Apache-2.0",
                "T TD DEF et historique",
                "Attribution, NOTICE applicable, entraînement et données à confirmer",
            )
        index = {p: h for _, p, h in json.loads(files["ctree.json"])[1]}
        seen: set[str] = set()
        for kind in ("std", "all"):
            path = f"resources/hyphen/hyph-{kind}.zip"
            data = sys_crate["mupdf/" + path]
            self.add(
                path,
                "CTAN-2025.06.02",
                sha(data),
                "ctree/" + path,
                "@HYPH + *.info",
                "par langue",
                "césure HTML, objet à vérifier toutes variantes",
                "Attribution et licences par motif",
            )
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for code in archive.namelist():
                    raw = archive.read(code)
                    origin = "core" if code in seen or kind == "std" else "extra"
                    source = f"resources/hyphen/{origin}/{code}"
                    require(blob(raw) == index[source], source)
                    if code in seen:
                        continue
                    seen.add(code)
                    suffix = {
                        "de": "de-1996",
                        "en": "en-us",
                        "el": "el-polyton",
                        "no": "nb",
                        "mn": "mn-cyrl",
                    }.get(code, code)
                    notice = "hyph-" + suffix + ".info"
                    block = re.split(
                        r"(?m)^% licen[cs]e:", files[notice].decode(errors="replace")
                    )[-1]
                    names = re.findall(
                        r"(?m)^% +name: (MIT(?:/X11)?|LPPL|LGPL|GPL|MPL|BSD 3-clause licence) *$",
                        block,
                    )
                    self.add(
                        "hyphen/" + code,
                        "CTAN-2025.06.02",
                        sha(raw),
                        source,
                        "@" + notice,
                        " / ".join(names) or "? texte spécifique",
                        "césure HTML, objet à vérifier toutes variantes",
                        "Relire version, alternatives et conditions par motif",
                    )
        require(len(seen) == 48, "motifs")

    def project(self) -> None:
        for path in [
            "LICENSE",
            "apps/web/scripts/pdfLinkWorker.mjs",
            "apps/web/package-lock.json",
            "apps/desktop/package-lock.json",
            "services/pdf-engine/uv.lock",
            "apps/desktop/src-tauri/Cargo.lock",
            "scripts/redistribution.py",
            "scripts/native_redistribution.py",
            "scripts/release-inventory.py",
            "scripts/prepare-ocr-resources.py",
            "scripts/audit-ocr-licenses.py",
            "docs/architecture/THIRD_PARTY_NOTICES.md",
            "docs/architecture/NOTICE.md",
        ]:
            self.add(
                path,
                NOTICES_REVISION
                if path == "docs/architecture/THIRD_PARTY_NOTICES.md"
                else BASE,
                sha((ROOT / path).read_bytes()),
                path,
                "LICENSE",
                "AGPL v3 projet, tiers séparés",
                "référence",
                "Comparer au build et conserver modifications datées",
            )
        notice = (ROOT / "docs/architecture/NOTICE.md").read_text()
        fonts = ROOT / "apps/web/public/fonts"
        for path in sorted(fonts.glob("LICENSE-*.txt")):
            self.add(
                path.name,
                BASE,
                sha(path.read_bytes()),
                "apps/web/public/fonts/" + path.name,
                "NOTICE.md",
                "voir texte",
                "UI et export",
                "Comparer au paquet final",
            )
        for path in sorted(fonts.iterdir()):
            if path.suffix not in (".otf", ".ttf"):
                continue
            row = next(line for line in notice.splitlines() if f"`{path.name}`" in line)
            _, _, _, upstream, license_id, _ = [s.strip() for s in row.split("|")]
            family = next(
                (
                    f
                    for f in ("DEJAVU", "UBUNTU", "LIBERATION")
                    if path.name.upper().startswith(f)
                ),
                "OFL-1.1",
            )
            terms = f"LICENSE-{family}.txt"
            require((fonts / terms).stat().st_size, terms)
            self.add(
                path.name,
                BASE,
                sha(path.read_bytes()),
                upstream,
                "NOTICE.md + " + terms,
                license_id,
                "UI et export",
                "Vérifier révision, attribution, noms réservés, incorporation et sous-ensemble",
            )
        historical = literal("redistribution.py", "SOURCES")
        require(isinstance(historical, dict), "sources historiques")
        for key, (url, checksum) in historical.items():
            license_id = (
                "zlib/libpng + bzip2 + CPL-1.0"
                if key.startswith("nsis")
                else "AGPL à préciser + tiers"
            )
            self.add(
                key,
                "historique",
                checksum,
                url,
                "? kit historique",
                license_id,
                "transition",
                "Hash déclaré, rapprocher du paquet et des licences exactes",
            )
        with (HERE / "unresolved.tsv").open() as stream:
            for name, scope, license_id, question in list(
                csv.reader(stream, delimiter="\t")
            )[1:]:
                self.add(name, "?", "?", "?", "?", license_id, scope, question)

    def project_locks(self) -> None:
        for scope, lock in [
            ("shell", "apps/desktop/src-tauri/Cargo.lock"),
            ("transition", "services/pdf-engine/uv.lock"),
        ]:
            for p in tomllib.loads((ROOT / lock).read_text())["package"]:
                checksum = p.get("checksum") or p.get("sdist", {}).get("hash", "?")
                self.add(
                    scope + "/" + p["name"] + "@" + p["version"],
                    p["version"],
                    checksum,
                    lock,
                    "?",
                    "?",
                    scope,
                    "Lock seul, sélectionner cible, confronter .d ou wheel et PKG, obtenir sources et textes",
                )
        for app in ("desktop", "web"):
            lock = f"apps/{app}/package-lock.json"
            for key, p in json.loads((ROOT / lock).read_bytes())["packages"].items():
                if key:
                    self.add(
                        app + "/" + key,
                        p.get("version", "?"),
                        p.get("integrity", "?"),
                        lock,
                        "?",
                        p.get("license", "?"),
                        "npm " + app,
                        "Lock seul, vérifier Rollup, worker modifié, ressources et licences",
                    )


def validate(rows: Rows, reference: Rows) -> None:
    require(rows and rows[0] == reference[0], "schéma")
    require(len(rows) == len(reference) > 1, "inventaire incomplet")
    require(len({r[0] for r in rows}) == len(rows), "doublon")
    for row, expected in zip(rows[1:], reference[1:], strict=True):
        require(len(row) == len(rows[0]), "colonnes")
        for label, value, original in zip(rows[0], row, expected, strict=True):
            require(
                value.strip() and value == original,
                f"{label} invalide pour {expected[0]}",
            )


def negative_tests(inventory: Rows, sys_crate: Files) -> None:
    validate(inventory, inventory)
    for label in [
        "notice",
        "source",
        "empreinte",
        "intégration",
        "approbateur",
        "ligne",
    ]:
        copy = [r[:] for r in inventory]
        row = next(r for r in copy if r[0] == WRAPPER)
        if label == "ligne":
            copy.remove(row)
        else:
            row[copy[0].index(label)] = (
                "" if label in ("source", "notice") else "injection"
            )
        try:
            validate(copy, inventory)
        except ValueError as exc:
            require(
                str(exc).startswith("inventaire" if label == "ligne" else label),
                "mauvais motif",
            )
            print("REFUS attendu", exc)
        else:
            raise ValueError(f"témoin accepté {label}")
    copy_files = sys_crate.copy()
    copy_files["mupdf/source/fitz/store.c"] = b"synthetic"
    try:
        patches(copy_files)
    except ValueError as exc:
        require("patch absent" in str(exc), "mauvais motif")
        print("REFUS attendu", exc)
    else:
        raise ValueError("correctif manquant accepté")


def serialize(rows: Rows) -> bytes:
    stream = io.StringIO()
    csv.writer(stream, delimiter="\t", lineterminator="\n").writerows(rows)
    return stream.getvalue().encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/MIG-001")
    parser.add_argument("--output", type=Path, default=ROOT / "data/output/MIG-001")
    parser.add_argument("--gate", action="store_true")
    args = parser.parse_args()
    require(
        args.cache.resolve().is_relative_to(ROOT / ".cache/MIG-001"), "cache non isolé"
    )
    require(
        args.output.resolve().is_relative_to(ROOT / "data/output/MIG-001"),
        "sortie non isolée",
    )
    files = read_inputs(args.cache)
    rust, sys_crate = unpack(WRAPPER, files[WRAPPER]), unpack(SYS, files[SYS])
    trees = verify_sources(files, rust, sys_crate)
    inventory = Inventory()
    inventory.crates(files, rust, sys_crate)
    inventory.native(files, sys_crate, rust, trees)
    inventory.languages(files, sys_crate)
    inventory.project()
    docs = {
        "trees": trees,
        "edges": dependency_edges(rust, sys_crate),
        "patches": patches(sys_crate),
        "variants": variants(rust, sys_crate),
        "inventory": inventory.rows,
    }
    locks = Inventory()
    locks.project_locks()
    docs["project-locks"] = locks.rows
    args.output.mkdir(parents=True, exist_ok=True)
    for name, rows in docs.items():
        data = serialize(rows)
        path = args.output / (name + ".tsv")
        require(not path.is_symlink(), "sortie invalide")
        path.write_bytes(data)
        print(name, len(rows) - 1, sha(data))
        if name == "project-locks":
            continue
        reference = (HERE / path.name).read_bytes()
        if name == "inventory":
            validate(
                list(csv.reader(io.StringIO(reference.decode()), delimiter="\t")), rows
            )
        require(data == reference, f"écart {name}")
    negative_tests(inventory.rows, sys_crate)
    print(
        "Entrées",
        len(files),
        "blobs",
        sum(int(r[2]) for r in trees[1:]),
        "binaires examinés 0",
    )
    if args.gate:
        # This dossier records open questions only. It cannot authenticate approvals.
        rows = inventory.rows[1:] + locks.rows[1:]
        pending = sum(row[-1] == "INCONNU" or "SUSPENDUE" in row[-4:] for row in rows)
        untested = sum(row[-1] == "INCONNU" for row in docs["variants"][1:])
        if pending or untested:
            print(
                f"BLOCKED — {pending} lignes sans visa, {untested} variantes sans preuve binaire"
            )
            return 2
        raise ValueError("arbitrage indépendant requis")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        ValueError,
        KeyError,
        OSError,
        tarfile.TarError,
        zipfile.BadZipFile,
    ) as error:
        sys.exit(f"REFUS documentaire — {error}")
