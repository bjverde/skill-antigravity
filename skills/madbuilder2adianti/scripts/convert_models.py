"""
MadBuilder v4 -> Adianti Framework 8 Model Converter & Auditor.

Converts MadBuilder v4 audit/unit constants in TRecord models to native
Adianti Framework 8 / Template constants, standardizes comments and
ordering of constants and parent::addAttribute() calls strictly following
adianti_persistence/examples/PessoaExample.php, ensures USERBYATT is
commented for the default ('userid'), and audits common pitfalls.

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

# Standard inline comments matching adianti_persistence/examples/PessoaExample.php
STANDARD_COMMENTS = {
    "IDPOLICY": "// {max, serial, uuid, uuid7}",
    "CREATEDBY": "// Auditoria automática de usuário que incluiu o registro",
    "CREATEDAT": "// Auditoria automática de data e hora de inclusão do registro",
    "UPDATEDBY": "// Auditoria automática de usuário que alterou o registro",
    "UPDATEDAT": "// Auditoria automática de data e hora de alteração do registro",
    "DELETEDBY": "// Auditoria automática de usuário que excluiu o registro (softdelete)",
    "DELETEDAT": "// Auditoria automática de data e hora de exclusão do registro (softdelete)",
    "CREATEDIN": "// Grava TSession::getValue('userunitid') no INSERT",
}

# Canonical order defined by adianti_persistence/examples/PessoaExample.php
AUDIT_ORDER = [
    "CREATEDBY",
    "CREATEDAT",
    "UPDATEDBY",
    "UPDATEDAT",
    "DELETEDBY",
    "DELETEDAT",
    "CREATEDIN",
    "USERBYATT",
]

AUDIT_GROUPS = [
    ("CREATEDBY", "CREATEDAT", "UPDATEDBY", "UPDATEDAT", "DELETEDBY", "DELETEDAT"),
    ("CREATEDIN", "USERBYATT"),
]

USER_AUDIT_CONSTANTS = {"CREATEDBY", "UPDATEDBY", "DELETEDBY"}
ALL_AUDIT_CONSTANTS = {
    "CREATEDBY",
    "CREATEDAT",
    "UPDATEDBY",
    "UPDATEDAT",
    "DELETEDBY",
    "DELETEDAT",
    "CREATEDIN",
}

CONST_LINE_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<vis>(?:public|protected|private)\s+)?const\s+"
    r"(?P<name>[A-Z0-9_]+)(?P<eq>\s*=\s*)(?P<quote>['\"])(?P<val>[^'\"]+)(?P=quote)"
    r"(?P<rest>\s*;.*)$"
)

COMMENTED_USERBYATT_RE = re.compile(
    r"^(?P<indent>[ \t]*)//\s*(?:(?:public|protected|private)\s+)?const\s+"
    r"USERBYATT\s*=\s*(?P<quote>['\"])(?P<val>[^'\"]+)(?P=quote)\s*;.*$"
)

TRECORD_RE = re.compile(r"\bclass\s+\w+\s+extends\s+TRecord\b")
ADD_ATTR_RE = re.compile(r"addAttribute\s*\(\s*['\"]([^'\"]+)['\"]")
SIMPLE_ADD_ATTR_LINE_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?:parent::|\$this->)addAttribute\s*\(\s*['\"](?P<col>[^'\"]+)['\"]\s*\)\s*;(?P<rest>.*)$"
)
CONSTRUCT_START_RE = re.compile(r"^\s*(?:public\s+)?function\s+__construct\s*\(")


def collect_php_files(target: Path, recursive: bool) -> list[Path]:
    if target.is_file():
        return [target] if target.suffix.lower() == ".php" else []
    pattern = "**/*.php" if recursive else "*.php"
    return sorted(p for p in target.glob(pattern) if p.is_file())


def detect_newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def format_standard_const_line(indent: str, vis: str, name: str, val: str) -> str:
    """Formats a constant line matching PessoaExample.php alignment and comment."""
    comment = STANDARD_COMMENTS.get(name, "")
    base = f"{indent}{vis}const {name:<10} = '{val}';"
    return f"{base} {comment}" if comment else base


def format_userbyatt_line(indent: str, value: str) -> str:
    """USERBYATT stays commented for default 'userid' and active for non-default values."""
    if value == "userid":
        return f"{indent}//const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'"
    return f"{indent}const USERBYATT  = '{value}';       // 'userid' (padrão) | 'login' | 'usercustomcode'"


def parse_constants(lines: list[str]) -> tuple[dict[str, tuple[int, str, str, str]], tuple[int, str, str] | None]:
    """
    Returns:
      - active_consts: name -> (line_idx, value, indent, vis)
      - commented_userbyatt: (line_idx, value, indent) or None
    """
    found: dict[str, tuple[int, str, str, str]] = {}
    commented_userbyatt: tuple[int, str, str] | None = None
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
        if stripped.startswith("//"):
            m_ub = COMMENTED_USERBYATT_RE.match(line)
            if m_ub and commented_userbyatt is None:
                commented_userbyatt = (idx, m_ub.group("val"), m_ub.group("indent"))
            continue
        if stripped.startswith("#") or stripped.startswith("*"):
            continue

        match = CONST_LINE_RE.match(line)
        if match:
            found[match.group("name")] = (
                idx,
                match.group("val"),
                match.group("indent"),
                match.group("vis") or "",
            )

    return found, commented_userbyatt


def get_audit_positions(
    active_consts: dict[str, tuple[int, str, str, str]],
    commented_userbyatt: tuple[int, str, str] | None,
) -> dict[str, int]:
    positions: dict[str, int] = {}
    for name in AUDIT_ORDER:
        if name in active_consts:
            positions[name] = active_consts[name][0]
        elif name == "USERBYATT" and commented_userbyatt is not None:
            positions["USERBYATT"] = commented_userbyatt[0]
    return positions


def is_in_canonical_layout(lines: list[str], positions: dict[str, int]) -> bool:
    """Checks both strict order and expected blank-line separation between AUDIT_GROUPS."""
    present_order = [name for name in AUDIT_ORDER if name in positions]
    indices = [positions[name] for name in present_order]
    if indices != sorted(indices):
        return False

    # Also verify grouping: items in group 1 are adjacent, and separated from group 2 by 1 blank line
    g1 = [positions[n] for n in AUDIT_GROUPS[0] if n in positions]
    g2 = [positions[n] for n in AUDIT_GROUPS[1] if n in positions]

    for a, b in zip(g1, g1[1:]):
        if b != a + 1:
            return False
    for a, b in zip(g2, g2[1:]):
        if b != a + 1:
            return False
    if g1 and g2:
        # Must be separated by a single blank line (g2[0] == g1[-1] + 2 and line between is blank)
        if g2[0] != g1[-1] + 2 or lines[g1[-1] + 1].strip() != "":
            return False

    return True


def collapse_extra_blank_lines(lines: list[str]) -> list[str]:
    cleaned: list[str] = []
    blank_run = 0
    for line in lines:
        if line.strip() == "":
            blank_run += 1
            if blank_run <= 1:
                cleaned.append(line)
        else:
            blank_run = 0
            cleaned.append(line)
    return cleaned


def reorder_audit_block(
    lines: list[str],
    positions: dict[str, int],
) -> list[str]:
    """Reorders existing audit constant lines into PessoaExample.php order and grouping."""
    if len(positions) < 2:
        return lines

    min_idx = min(positions.values())
    max_idx = max(positions.values())
    indices_to_remove = set(positions.values())
    captured_lines = {name: lines[idx] for name, idx in positions.items()}

    # If there is a section comment like "//Padrão Adianti" inside the span,
    # anchor right after it so the heading stays above the reordered constants.
    anchor_idx = min_idx
    for idx in range(min_idx + 1, max_idx):
        stripped = lines[idx].strip().lower()
        if stripped.startswith("//") and "adianti" in stripped:
            anchor_idx = idx + 1
            break

    block: list[str] = []
    for group in AUDIT_GROUPS:
        group_lines = [captured_lines[name] for name in group if name in captured_lines]
        if group_lines:
            if block:
                block.append("")
            block.extend(group_lines)

    new_lines: list[str] = []
    inserted = False
    for idx, line in enumerate(lines):
        if idx == anchor_idx and not inserted:
            new_lines.extend(block)
            inserted = True
        if idx in indices_to_remove:
            continue
        # Drop orphaned blank lines inside the old moved audit span
        if anchor_idx < idx < max_idx and line.strip() == "":
            continue
        new_lines.append(line)

    if not inserted:
        new_lines.extend(block)

    return collapse_extra_blank_lines(new_lines)


def find_construct_range(lines: list[str]) -> tuple[int, int] | None:
    """Finds the (start_idx, end_idx) line indices of __construct()."""
    start_idx = None
    for idx, line in enumerate(lines):
        if CONSTRUCT_START_RE.match(line):
            start_idx = idx
            break
    if start_idx is None:
        return None

    depth = 0
    started = False
    for idx in range(start_idx, len(lines)):
        for ch in lines[idx]:
            if ch == "{":
                depth += 1
                started = True
            elif ch == "}":
                depth -= 1
                if started and depth == 0:
                    return (start_idx, idx)
    return None


def reorder_add_attributes(
    lines: list[str],
    existing_consts: dict[str, tuple[int, str, str, str]],
) -> tuple[list[str], bool, str | None]:
    """
    Reorders single-line parent::addAttribute() calls in __construct() to match
    PessoaExample.php:
      1. Domain FK columns (*_id, excluding CREATEDIN and user audit columns)
      2. Regular columns (original relative order preserved)
      3. CREATEDIN column (e.g. system_unit_id)
      4. Timestamp / soft delete columns (CREATEDAT, UPDATEDAT, DELETEDAT)
      5. User audit columns (CREATEDBY, UPDATEDBY, DELETEDBY)
    """
    bounds = find_construct_range(lines)
    if bounds is None:
        return lines, False, None

    c_start, c_end = bounds
    attr_entries: list[tuple[int, str, str]] = []

    for idx in range(c_start, c_end + 1):
        line = lines[idx]
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*"):
            continue
        if "addAttribute(" in line:
            m = SIMPLE_ADD_ATTR_LINE_RE.match(line)
            if not m:
                return (
                    lines,
                    False,
                    "addAttribute() multi-linha/com callback detectado em __construct(); ordenação de atributos ignorada por segurança.",
                )
            attr_entries.append((idx, m.group("col"), line))

    if len(attr_entries) < 2:
        return lines, False, None

    createdin_col = existing_consts["CREATEDIN"][1] if "CREATEDIN" in existing_consts else None
    ts_cols = [
        existing_consts[c][1]
        for c in ("CREATEDAT", "UPDATEDAT", "DELETEDAT")
        if c in existing_consts
    ]
    user_cols = [
        existing_consts[c][1]
        for c in ("CREATEDBY", "UPDATEDBY", "DELETEDBY")
        if c in existing_consts
    ]
    ts_set = set(ts_cols)
    user_set = set(user_cols)

    def sort_key(item: tuple[int, str, str]) -> tuple[int, int]:
        orig_idx, col, _ = item
        if createdin_col and col == createdin_col:
            return (2, orig_idx)
        if col in ts_set:
            return (3, ts_cols.index(col))
        if col in user_set:
            return (4, user_cols.index(col))
        if col.endswith("_id"):
            return (0, orig_idx)
        return (1, orig_idx)

    sorted_entries = sorted(attr_entries, key=sort_key)
    if [e[1] for e in sorted_entries] == [e[1] for e in attr_entries]:
        return lines, False, None

    anchor_idx = attr_entries[0][0]
    last_attr_idx = attr_entries[-1][0]
    indices_to_remove = {e[0] for e in attr_entries}

    new_lines: list[str] = []
    inserted = False
    for idx, line in enumerate(lines):
        if idx == anchor_idx and not inserted:
            for _, _, attr_line in sorted_entries:
                new_lines.append(attr_line)
            inserted = True
        if idx in indices_to_remove:
            continue
        if anchor_idx < idx < last_attr_idx and line.strip() == "":
            continue
        new_lines.append(line)

    return collapse_extra_blank_lines(new_lines), True, None


def process_file(
    file_path: Path,
    dry_run: bool,
    forced_userbyatt: str | None,
    add_userbyatt: bool,
    reorder: bool,
    reorder_attributes: bool,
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

    existing_consts, commented_userbyatt = parse_constants(lines)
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

            indent = match.group("indent")
            vis = match.group("vis") or ""
            val = match.group("val")
            lines[idx] = format_standard_const_line(indent, vis, new_name, val)
            existing_consts[new_name] = (idx, val, indent, vis)
            existing_consts.pop(old_name, None)
            result["changes"].append(
                f"Linha {idx + 1}: {old_name} -> {new_name} ('{val}')"
            )
            if suggested_att and inferred_userbyatt is None:
                inferred_userbyatt = suggested_att

    # Pass 2: Standardize comments & formatting on existing IDPOLICY and audit constants
    comments_updated = 0
    for const_name in ("IDPOLICY", *ALL_AUDIT_CONSTANTS):
        if const_name in existing_consts:
            c_idx, c_val, c_indent, c_vis = existing_consts[const_name]
            expected = format_standard_const_line(c_indent, c_vis, const_name, c_val)
            if lines[c_idx] != expected:
                lines[c_idx] = expected
                comments_updated += 1

    if comments_updated:
        result["changes"].append(
            f"Padronizados formato e comentários de {comments_updated} constante(s) conforme PessoaExample.php"
        )

    # Pass 3: Normalize USERBYATT (commented for default 'userid', standard comment) or insert if missing
    if "USERBYATT" in existing_consts:
        ub_idx, ub_val, ub_indent, _ = existing_consts["USERBYATT"]
        desired_val = forced_userbyatt or ub_val
        expected_ub = format_userbyatt_line(ub_indent, desired_val)
        if lines[ub_idx] != expected_ub:
            lines[ub_idx] = expected_ub
            if desired_val == "userid":
                result["changes"].append(
                    f"Linha {ub_idx + 1}: const USERBYATT = 'userid' comentada conforme PessoaExample.php"
                )
            else:
                result["changes"].append(
                    f"Linha {ub_idx + 1}: padronizado comentário de const USERBYATT = '{desired_val}'"
                )
            existing_consts, commented_userbyatt = parse_constants(lines)
    elif commented_userbyatt is not None:
        ub_idx, ub_val, ub_indent = commented_userbyatt
        desired_val = forced_userbyatt or ub_val
        expected_ub = format_userbyatt_line(ub_indent, desired_val)
        if lines[ub_idx] != expected_ub:
            lines[ub_idx] = expected_ub
            result["changes"].append(
                f"Linha {ub_idx + 1}: padronizado formato/comentário de //const USERBYATT"
            )
            existing_consts, commented_userbyatt = parse_constants(lines)

    active_user_consts = [c for c in USER_AUDIT_CONSTANTS if c in existing_consts]
    has_any_userbyatt = ("USERBYATT" in existing_consts) or (commented_userbyatt is not None)

    if active_user_consts and not has_any_userbyatt and add_userbyatt:
        target_att = forced_userbyatt or inferred_userbyatt or "userid"
        anchor_candidates = [existing_consts[c][0] for c in active_user_consts]
        if "CREATEDIN" in existing_consts:
            anchor_candidates.append(existing_consts["CREATEDIN"][0])
        last_idx = max(anchor_candidates)
        ref_line = lines[last_idx]
        indent_match = re.match(r"^([ \t]*)", ref_line)
        indent = indent_match.group(1) if indent_match else "    "
        insert_line = format_userbyatt_line(indent, target_att)
        lines.insert(last_idx + 1, insert_line)
        mode_desc = "comentada (padrão)" if target_att == "userid" else "ativa"
        result["changes"].append(
            f"Linha {last_idx + 2}: adicionada USERBYATT = '{target_att}' ({mode_desc})"
        )
        existing_consts, commented_userbyatt = parse_constants(lines)

    # Pass 4: Reorder audit constants to match PessoaExample.php layout
    if reorder:
        positions = get_audit_positions(existing_consts, commented_userbyatt)
        if len(positions) >= 2 and not is_in_canonical_layout(lines, positions):
            lines = reorder_audit_block(lines, positions)
            present_order = [n for n in AUDIT_ORDER if n in positions]
            result["changes"].append(
                "Reordenadas constantes de auditoria conforme PessoaExample.php: "
                + " -> ".join(present_order)
            )
            existing_consts, commented_userbyatt = parse_constants(lines)

    # Pass 5: Reorder parent::addAttribute() calls in __construct()
    if reorder and reorder_attributes:
        lines, attr_reordered, attr_warn = reorder_add_attributes(lines, existing_consts)
        if attr_reordered:
            result["changes"].append(
                "Reordenados parent::addAttribute() em __construct() conforme PessoaExample.php (FKs -> campos -> CREATEDIN -> timestamps -> auditoria)"
            )
        if attr_warn:
            result["warnings"].append(attr_warn)

    # Pass 6: Audits (DELETEDBY without DELETEDAT, and missing addAttribute)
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
        description="Converte, padroniza comentários, ordena (padrão PessoaExample.php) e audita Models do MadBuilder v4 para Adianti Framework 8."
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
        help="Define explicitamente USERBYATT ('userid' comentada; 'login'/'usercustomcode' ativa).",
    )
    parser.add_argument(
        "--no-add-userbyatt",
        action="store_true",
        help="Não adiciona USERBYATT automaticamente quando ausente.",
    )
    parser.add_argument(
        "--no-reorder",
        action="store_true",
        help="Não reordena constantes nem parent::addAttribute().",
    )
    parser.add_argument(
        "--no-reorder-attributes",
        action="store_true",
        help="Mantém a reordenação das constantes, mas não reordena parent::addAttribute().",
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
            reorder=not args.no_reorder,
            reorder_attributes=not args.no_reorder_attributes,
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
