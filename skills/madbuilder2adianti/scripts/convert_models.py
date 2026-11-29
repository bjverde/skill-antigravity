"""
MadBuilder v4 -> Adianti Framework 8 Model Converter & Auditor.

Converts MadBuilder v4 audit/unit constants in TRecord models to native
Adianti Framework 8 / Template constants and audits common pitfalls.

Usage:
    python convert_models.py --path system/app/model --recursive --dry-run
    python convert_models.py --path system/app/model --recursive --userbyatt userid
"""

import argparse
import os
import re
import sys
from pathlib import Path

# Direct 1:1 constant mappings from MadBuilder v4 to Adianti 8 TRecord
CONSTANT_MAP = {
    "CREATED_BY_USER_ID": ("CREATEDBY", "userid"),
    "UPDATED_BY_USER_ID": ("UPDATEDBY", "userid"),
    "DELETED_BY_USER_ID": ("DELETEDBY", "userid"),
    "CREATED_BY": ("CREATEDBY", "login"),
    "UPDATED_BY": ("UPDATEDBY", "login"),
    "DELETED_BY": ("DELETEDBY", "login"),
    "CREATED_BY_UNIT_ID": ("CREATEDIN", None),
}

UNSUPPORTED_CONSTANTS = {
    "UPDATED_BY_UNIT_ID": "TRecord nativo não possui constante automática para unidade no UPDATE; use hook onBeforeStore se necessário.",
    "DELETED_BY_UNIT_ID": "TRecord nativo não possui constante automática para unidade no DELETE; use hook onBeforeDelete se necessário.",
}

USER_AUDIT_CONSTANTS = {"CREATEDBY", "UPDATEDBY", "DELETEDBY"}
ALL_AUDIT_CONSTANTS = {
    "CREATEDAT",
    "UPDATEDAT",
    "DELETEDAT",
    "CREATEDBY",
    "UPDATEDBY",
    "DELETEDBY",
    "CREATEDIN",
}

CONST_LINE_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<vis>(?:public|protected|private)\s+)?const\s+"
    r"(?P<name>[A-Z0-9_]+)(?P<eq>\s*=\s*)(?P<quote>['\"])(?P<val>[^'\"]+)(?P=quote)"
    r"(?P<rest>\s*;.*)$"
)

TRECORD_RE = re.compile(r"\bclass\s+\w+\s+extends\s+TRecord\b")
ADD_ATTR_RE = re.compile(r"addAttribute\s*\(\s*['\"]([^'\"]+)['\"]")


def collect_php_files(target: Path, recursive: bool) -> list[Path]:
    if target.is_file():
        return [target] if target.suffix.lower() == ".php" else []
    pattern = "**/*.php" if recursive else "*.php"
    return sorted(p for p in target.glob(pattern) if p.is_file())


def detect_newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def parse_active_constants(lines: list[str]) -> dict[str, tuple[int, str]]:
    """Returns active (non-commented) const declarations: name -> (line_idx, value)."""
    found: dict[str, tuple[int, str]] = {}
    in_block_comment = False

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if in_block_comment:
            if "*/" in stripped:
                in_block_comment = False
            continue
        if stripped.startswith("/*"):
            if "*/" not in stripped:
                in_block_comment = True
            continue
        if stripped.startswith("//") or stripped.startswith("#") or stripped.startswith("*"):
            continue

        match = CONST_LINE_RE.match(line)
        if match:
            found[match.group("name")] = (idx, match.group("val"))

    return found


def process_file(
    file_path: Path,
    dry_run: bool,
    forced_userbyatt: str | None,
    add_userbyatt: bool,
) -> dict:
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    result = {
        "file": str(file_path),
        "is_trecord": False,
        "changes": [],
        "warnings": [],
        "modified": False,
    }

    if not TRECORD_RE.search(raw):
        return result

    result["is_trecord"] = True
    newline = detect_newline(raw)
    ends_with_newline = raw.endswith("\n")
    lines = raw.splitlines()

    existing_consts = parse_active_constants(lines)
    inferred_userbyatt: str | None = None
    in_block_comment = False

    # Pass 1: Convert MadBuilder constants on active lines
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if in_block_comment:
            if "*/" in stripped:
                in_block_comment = False
            continue
        if stripped.startswith("/*"):
            if "*/" not in stripped:
                in_block_comment = True
            continue
        if stripped.startswith("//") or stripped.startswith("#") or stripped.startswith("*"):
            continue

        match = CONST_LINE_RE.match(line)
        if not match:
            continue

        old_name = match.group("name")

        if old_name in UNSUPPORTED_CONSTANTS:
            result["warnings"].append(
                f"Linha {idx + 1}: constante '{old_name}' detectada — {UNSUPPORTED_CONSTANTS[old_name]}"
            )
            continue

        if old_name in CONSTANT_MAP:
            new_name, suggested_att = CONSTANT_MAP[old_name]
            if new_name in existing_consts:
                result["warnings"].append(
                    f"Linha {idx + 1}: '{old_name}' não foi renomeada porque '{new_name}' já existe na linha {existing_consts[new_name][0] + 1}. Revise manualmente."
                )
                continue

            vis = match.group("vis") or ""
            new_line = (
                f"{match.group('indent')}{vis}const {new_name}"
                f"{match.group('eq')}{match.group('quote')}{match.group('val')}"
                f"{match.group('quote')}{match.group('rest')}"
            )
            lines[idx] = new_line
            existing_consts[new_name] = (idx, match.group("val"))
            existing_consts.pop(old_name, None)
            result["changes"].append(
                f"Linha {idx + 1}: {old_name} -> {new_name} ('{match.group('val')}')"
            )
            if suggested_att and inferred_userbyatt is None:
                inferred_userbyatt = suggested_att

    # Pass 2: Add USERBYATT if any user audit constant is active and USERBYATT is missing
    active_user_consts = [c for c in USER_AUDIT_CONSTANTS if c in existing_consts]
    if active_user_consts and "USERBYATT" not in existing_consts and add_userbyatt:
        target_att = forced_userbyatt or inferred_userbyatt or "userid"
        last_idx = max(existing_consts[c][0] for c in active_user_consts)
        ref_line = lines[last_idx]
        indent_match = re.match(r"^([ \t]*)", ref_line)
        indent = indent_match.group(1) if indent_match else "    "
        insert_line = (
            f"{indent}const USERBYATT = '{target_att}'; "
            f"// 'userid' | 'login' | 'usercustomcode' (Template)"
        )
        lines.insert(last_idx + 1, insert_line)
        result["changes"].append(
            f"Linha {last_idx + 2}: adicionada const USERBYATT = '{target_att}'"
        )
        existing_consts = parse_active_constants(lines)

    # Pass 3: Audits (DELETEDBY without DELETEDAT, and missing addAttribute)
    if "DELETEDBY" in existing_consts and "DELETEDAT" not in existing_consts:
        result["warnings"].append(
            "Constante DELETEDBY definida sem DELETEDAT: no Adianti 8, DELETEDBY só é preenchido quando Soft Delete (DELETEDAT) está ativo."
        )

    final_content = newline.join(lines) + (newline if ends_with_newline else "")
    declared_attrs = set(ADD_ATTR_RE.findall(final_content))
    if declared_attrs:
        for const_name in sorted(ALL_AUDIT_CONSTANTS):
            if const_name in existing_consts:
                col_name = existing_consts[const_name][1]
                if col_name not in declared_attrs:
                    result["warnings"].append(
                        f"Coluna '{col_name}' ({const_name}) não encontrada em parent::addAttribute()."
                    )

    if result["changes"]:
        result["modified"] = True
        if not dry_run:
            file_path.write_text(final_content, encoding="utf-8")

    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Converte e audita Models geradas pelo MadBuilder v4 para o padrão Adianti Framework 8."
    )
    parser.add_argument(
        "--path",
        "-p",
        required=True,
        help="Arquivo .php ou diretório contendo as Models.",
    )
    parser.add_argument(
        "--recursive",
        "-r",
        action="store_true",
        help="Percorre subdiretórios recursivamente.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simula a conversão e exibe o relatório sem gravar alterações.",
    )
    parser.add_argument(
        "--userbyatt",
        choices=["userid", "login", "usercustomcode"],
        default=None,
        help="Define explicitamente o valor de USERBYATT quando inserido.",
    )
    parser.add_argument(
        "--no-add-userbyatt",
        action="store_true",
        help="Não adiciona const USERBYATT automaticamente quando ausente.",
    )

    args = parser.parse_args()
    target = Path(args.path)

    if not target.exists():
        print(f"Erro: caminho não encontrado: {target}", file=sys.stderr)
        return 1

    php_files = collect_php_files(target, args.recursive)
    if not php_files:
        print(f"Nenhum arquivo .php encontrado em: {target}")
        return 0

    mode = "DRY-RUN (simulação)" if args.dry_run else "APLICADO"
    print(f"=== madbuilder2adianti :: {mode} ===")
    print(f"Arquivos PHP analisados: {len(php_files)}\n")

    trecord_count = 0
    modified_count = 0
    warning_count = 0

    for php_file in php_files:
        res = process_file(
            file_path=php_file,
            dry_run=args.dry_run,
            forced_userbyatt=args.userbyatt,
            add_userbyatt=not args.no_add_userbyatt,
        )
        if not res["is_trecord"]:
            continue

        trecord_count += 1
        if res["modified"]:
            modified_count += 1
        warning_count += len(res["warnings"])

        if res["changes"] or res["warnings"]:
            try:
                rel = os.path.relpath(php_file, Path.cwd())
            except ValueError:
                rel = str(php_file)
            print(f"[{rel}]")
            for ch in res["changes"]:
                prefix = "  ~ " if args.dry_run else "  + "
                print(f"{prefix}{ch}")
            for warn in res["warnings"]:
                print(f"  ! AVISO: {warn}")
            print()

    print("=== Resumo ===")
    print(f"Models TRecord encontradas : {trecord_count}")
    action_label = "Models a alterar" if args.dry_run else "Models alteradas"
    print(f"{action_label:27}: {modified_count}")
    print(f"Avisos para revisão manual : {warning_count}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
