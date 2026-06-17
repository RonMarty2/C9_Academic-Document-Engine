from __future__ import annotations

import re

from .models import EditorialTraceItem, LatexResponse, TraceSeverity


LATEX_SPECIALS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def escape_latex(value: str) -> str:
    return "".join(LATEX_SPECIALS.get(char, char) for char in value)


def _citation_to_latex(content: str) -> str:
    commands: list[str] = []
    for part in re.split(r";\s*", content):
        item = part.strip()
        key_match = re.match(r"@?([A-Za-z0-9_.:-]+)(?:,\s*(.+))?$", item)
        if not key_match:
            continue
        key = key_match.group(1)
        locator = key_match.group(2)
        if locator:
            commands.append(rf"\cite[{escape_latex(locator)}]{{{key}}}")
        else:
            commands.append(rf"\cite{{{key}}}")
    return "".join(commands)


def inline_markdown_to_latex(text: str) -> str:
    citation_tokens: dict[str, str] = {}

    def citation_replacer(match: re.Match[str]) -> str:
        token = f"ADECITATIONTOKEN{len(citation_tokens)}"
        citation_tokens[token] = _citation_to_latex(match.group(1))
        return token

    with_citation_tokens = re.sub(r"\[([^\]]*@[^\]]+)\]", citation_replacer, text)
    escaped = escape_latex(with_citation_tokens)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", escaped)
    escaped = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\\emph{\1}", escaped)
    escaped = re.sub(r"`([^`]+)`", r"\\texttt{\1}", escaped)
    for token, latex in citation_tokens.items():
        escaped = escaped.replace(token, latex)
    return escaped


def _heading_command(level: int) -> str:
    if level <= 1:
        return "section"
    if level == 2:
        return "subsection"
    if level == 3:
        return "subsubsection"
    return "paragraph"


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        return False
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells)


def _is_table_start(lines: list[str], index: int) -> bool:
    return (
        index + 1 < len(lines)
        and lines[index].strip().startswith("|")
        and lines[index].strip().endswith("|")
        and _is_table_separator(lines[index + 1])
    )


def _parse_table(lines: list[str], index: int) -> tuple[str, int]:
    rows: list[list[str]] = []
    cursor = index
    while cursor < len(lines):
        line = lines[cursor]
        if not line.strip().startswith("|") or not line.strip().endswith("|"):
            break
        if not _is_table_separator(line):
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
        cursor += 1
    if not rows:
        return "", cursor
    width = max(len(row) for row in rows)
    column_spec = "l" * width
    latex_rows = [rf"\begin{{longtable}}{{{column_spec}}}", r"\toprule"]
    for row_index, row in enumerate(rows):
        padded = row + [""] * (width - len(row))
        latex_rows.append(" & ".join(inline_markdown_to_latex(cell) for cell in padded) + r" \\")
        if row_index == 0:
            latex_rows.append(r"\midrule")
    latex_rows.extend([r"\bottomrule", r"\end{longtable}"])
    return "\n".join(latex_rows), cursor


def _flush_list(output: list[str], list_kind: str | None) -> None:
    if list_kind == "itemize":
        output.append(r"\end{itemize}")
    elif list_kind == "enumerate":
        output.append(r"\end{enumerate}")


def markdown_body_to_latex(markdown: str) -> str:
    lines = markdown.splitlines()
    output: list[str] = []
    list_kind: str | None = None
    cursor = 0

    while cursor < len(lines):
        line = lines[cursor]
        stripped = line.strip()

        if _is_table_start(lines, cursor):
            _flush_list(output, list_kind)
            list_kind = None
            table_latex, next_cursor = _parse_table(lines, cursor)
            output.append(table_latex)
            cursor = next_cursor
            continue

        image_match = re.match(r"!\[(.*?)\]\((.*?)\)", stripped)
        if image_match:
            _flush_list(output, list_kind)
            list_kind = None
            caption, path = image_match.groups()
            output.extend(
                [
                    r"\begin{figure}[htbp]",
                    r"\centering",
                    rf"\includegraphics[width=0.85\textwidth]{{{escape_latex(path)}}}",
                    rf"\caption{{{inline_markdown_to_latex(caption)}}}",
                    r"\end{figure}",
                ]
            )
            cursor += 1
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading_match:
            _flush_list(output, list_kind)
            list_kind = None
            level = len(heading_match.group(1))
            title = heading_match.group(2)
            command = _heading_command(level)
            output.append(rf"\{command}{{{inline_markdown_to_latex(title)}}}")
            cursor += 1
            continue

        bullet_match = re.match(r"^[-*]\s+(.+)$", stripped)
        if bullet_match:
            if list_kind != "itemize":
                _flush_list(output, list_kind)
                output.append(r"\begin{itemize}")
                list_kind = "itemize"
            output.append(rf"\item {inline_markdown_to_latex(bullet_match.group(1))}")
            cursor += 1
            continue

        number_match = re.match(r"^\d+\.\s+(.+)$", stripped)
        if number_match:
            if list_kind != "enumerate":
                _flush_list(output, list_kind)
                output.append(r"\begin{enumerate}")
                list_kind = "enumerate"
            output.append(rf"\item {inline_markdown_to_latex(number_match.group(1))}")
            cursor += 1
            continue

        if stripped == "":
            _flush_list(output, list_kind)
            list_kind = None
            output.append("")
            cursor += 1
            continue

        _flush_list(output, list_kind)
        list_kind = None
        output.append(inline_markdown_to_latex(stripped))
        cursor += 1

    _flush_list(output, list_kind)
    return "\n".join(output).strip()


def markdown_to_latex(markdown: str, title: str | None = None) -> LatexResponse:
    trace = [
        EditorialTraceItem(
            code="LATEX_CONVERSION",
            severity=TraceSeverity.INFO,
            message="Markdown convertido a LaTeX sin generar contenido sustantivo.",
        )
    ]
    safe_title = escape_latex(title or "Documento academico")
    body = markdown_body_to_latex(markdown)
    latex = "\n".join(
        [
            r"\documentclass[12pt]{article}",
            r"\usepackage[spanish]{babel}",
            r"\usepackage[utf8]{inputenc}",
            r"\usepackage[T1]{fontenc}",
            r"\usepackage{csquotes}",
            r"\usepackage{graphicx}",
            r"\usepackage{longtable}",
            r"\usepackage{booktabs}",
            r"\usepackage{hyperref}",
            rf"\title{{{safe_title}}}",
            r"\date{}",
            r"\begin{document}",
            r"\maketitle",
            r"\tableofcontents",
            r"\listoftables",
            r"\listoffigures",
            "",
            body,
            "",
            r"\end{document}",
        ]
    )
    return LatexResponse(latex=latex, trace=trace)
