from __future__ import annotations

import base64
import io
import re
import zipfile
from collections import Counter, defaultdict

from .latex import markdown_to_latex
from .models import (
    AssembleRequest,
    AssemblyResponse,
    AssetKind,
    AuditRequest,
    AuditResponse,
    AuditSummary,
    CitationRecord,
    CitationsRequest,
    CitationsResponse,
    DocumentStatus,
    EditorialTraceItem,
    OverleafPackageRequest,
    OverleafPackageResponse,
    SectionInput,
    TraceSeverity,
    ValidateStructureRequest,
    ValidationResponse,
)
from .profiles import get_profile, normalize_heading, required_sections_for
from .references import consolidate_references


TONE_REPLACEMENTS = [
    (re.compile(r"\byo considero que\b", re.IGNORECASE), "se considera que"),
    (re.compile(r"\byo pienso que\b", re.IGNORECASE), "se plantea que"),
    (re.compile(r"\bcreo que\b", re.IGNORECASE), "se observa que"),
    (re.compile(r"\ben este trabajo vamos a\b", re.IGNORECASE), "en este trabajo se procede a"),
    (re.compile(r"\bcosas\b", re.IGNORECASE), "elementos"),
]


def trace_item(
    code: str,
    severity: TraceSeverity,
    message: str,
    section_id: str | None = None,
    **detail: object,
) -> EditorialTraceItem:
    return EditorialTraceItem(
        code=code,
        severity=severity,
        message=message,
        section_id=section_id,
        detail={key: value for key, value in detail.items() if value is not None},
    )


def _approved_sections(sections: list[SectionInput], trace: list[EditorialTraceItem]) -> list[SectionInput]:
    approved = []
    for section in sections:
        if section.status == DocumentStatus.APPROVED:
            approved.append(section)
        else:
            trace.append(
                trace_item(
                    "SECTION_SKIPPED_NOT_APPROVED",
                    TraceSeverity.WARNING,
                    "La seccion no fue ensamblada porque no esta aprobada.",
                    section_id=section.id,
                    status=section.status.value,
                )
            )
    return approved


def _section_sort_key(section: SectionInput, profile_order: dict[str, int]) -> tuple[int, int, str]:
    slug = normalize_heading(section.title)
    expected_position = profile_order.get(slug, 10_000)
    manual_order = section.order if section.order is not None else 10_000
    return expected_position, manual_order, section.title


def _normalize_tone(content: str, section_id: str, trace: list[EditorialTraceItem]) -> str:
    normalized = content
    for pattern, replacement in TONE_REPLACEMENTS:
        normalized, count = pattern.subn(replacement, normalized)
        if count:
            trace.append(
                trace_item(
                    "ACADEMIC_TONE_NORMALIZED",
                    TraceSeverity.INFO,
                    "Se aplico normalizacion deterministica de tono academico sin agregar contenido.",
                    section_id=section_id,
                    replacements=count,
                    replacement=replacement,
                )
            )
    first_person = re.search(r"\b(yo|nosotros|nuestra opinion|mi opinion)\b", normalized, re.IGNORECASE)
    if first_person:
        trace.append(
            trace_item(
                "ACADEMIC_TONE_REVIEW_REQUIRED",
                TraceSeverity.WARNING,
                "La seccion conserva marcas de primera persona que requieren revision editorial.",
                section_id=section_id,
                match=first_person.group(0),
            )
        )
    return normalized


def _asset_title(kind: AssetKind, plural: bool = False) -> str:
    labels = {
        AssetKind.TABLE: ("tabla", "tablas"),
        AssetKind.FIGURE: ("figura", "figuras"),
        AssetKind.CHART: ("grafico", "graficos"),
    }
    singular, plural_label = labels[kind]
    return plural_label if plural else singular


def _collect_assets(sections: list[SectionInput]) -> list[tuple[SectionInput, str, str, AssetKind]]:
    collected: list[tuple[SectionInput, str, str, AssetKind]] = []
    for section in sections:
        for asset in section.assets:
            caption = asset.caption or asset.label or asset.id
            collected.append((section, asset.id, caption, asset.kind))
    return collected


def _markdown_index(title: str, sections: list[SectionInput]) -> str:
    lines = ["## Indice", ""]
    for section in sections:
        anchor = normalize_heading(section.title)
        lines.append(f"- [{section.title}](#{anchor})")
    return "\n".join(lines)


def _asset_index(kind: AssetKind, sections: list[SectionInput]) -> str:
    assets = [item for item in _collect_assets(sections) if item[3] == kind]
    if not assets:
        return ""
    title = _asset_title(kind, plural=True).capitalize()
    lines = [f"## Indice de {title}", ""]
    for _section, asset_id, caption, _kind in assets:
        lines.append(f"- `{asset_id}`: {caption}")
    return "\n".join(lines)


def assemble_document(request: AssembleRequest) -> AssemblyResponse:
    trace: list[EditorialTraceItem] = [
        trace_item(
            "CONTENT_GENERATION_DISABLED",
            TraceSeverity.INFO,
            "El motor esta configurado para no inventar contenido sustantivo.",
        )
    ]
    profile = get_profile(request.university_profile)
    if profile is None:
        trace.append(
            trace_item(
                "UNIVERSITY_PROFILE_NOT_FOUND",
                TraceSeverity.ERROR,
                "No existe el perfil universitario solicitado.",
                profile=request.university_profile,
            )
        )
        return AssemblyResponse(document_markdown="", included_sections=[], trace=trace)

    approved = _approved_sections(request.sections, trace)
    required = required_sections_for(profile, request.document_type)
    profile_order = {normalize_heading(title): index for index, title in enumerate(required)}
    ordered = sorted(approved, key=lambda section: _section_sort_key(section, profile_order))

    body_parts: list[str] = []
    if request.title:
        body_parts.append(f"# {request.title}")
        body_parts.append("")
    if request.include_generated_indexes:
        body_parts.append(_markdown_index(request.title or "Documento academico", ordered))
        for kind in (AssetKind.TABLE, AssetKind.FIGURE, AssetKind.CHART):
            index_block = _asset_index(kind, ordered)
            if index_block:
                body_parts.extend(["", index_block])
        body_parts.append("")

    included = []
    for section in ordered:
        if not section.content.strip():
            trace.append(
                trace_item(
                    "SECTION_CONTENT_INCOMPLETE",
                    TraceSeverity.WARNING,
                    "La seccion aprobada no tiene contenido textual.",
                    section_id=section.id,
                )
            )
        if not section.evidence_refs:
            trace.append(
                trace_item(
                    "EVIDENCE_MISSING",
                    TraceSeverity.WARNING,
                    "La seccion aprobada no declara evidencia; no se agrega contenido para suplirla.",
                    section_id=section.id,
                )
            )
        content = section.content.strip()
        if request.normalize_tone:
            content = _normalize_tone(content, section.id, trace)
        heading_prefix = "#" * min(section.level + 1, 5)
        body_parts.append(f"{heading_prefix} {section.title}")
        if content:
            body_parts.extend(["", content])
        body_parts.append("")
        included.append(section.id)

    trace.append(
        trace_item(
            "DOCUMENT_ASSEMBLED",
            TraceSeverity.INFO,
            "Documento ensamblado solo con secciones aprobadas.",
            included_sections=len(included),
        )
    )
    return AssemblyResponse(
        document_markdown="\n".join(body_parts).strip() + "\n",
        included_sections=included,
        trace=trace,
    )


def validate_structure(request: ValidateStructureRequest) -> ValidationResponse:
    trace: list[EditorialTraceItem] = []
    profile = get_profile(request.university_profile)
    if profile is None:
        trace.append(
            trace_item(
                "UNIVERSITY_PROFILE_NOT_FOUND",
                TraceSeverity.ERROR,
                "No existe el perfil universitario solicitado.",
                profile=request.university_profile,
            )
        )
        return ValidationResponse(
            valid=False,
            profile=request.university_profile,
            document_type=request.document_type,
            required_sections=[],
            present_sections=[],
            missing_sections=[],
            trace=trace,
        )

    required = required_sections_for(profile, request.document_type)
    required_slugs = {normalize_heading(title): title for title in required}
    present = [section.title for section in request.sections]
    present_slugs = {normalize_heading(title) for title in present}
    missing = [title for slug, title in required_slugs.items() if slug not in present_slugs]

    for section in request.sections:
        if section.status == DocumentStatus.APPROVED and not section.content.strip():
            trace.append(
                trace_item(
                    "SECTION_CONTENT_INCOMPLETE",
                    TraceSeverity.WARNING,
                    "La seccion aprobada esta incompleta.",
                    section_id=section.id,
                )
            )
    for section_title in missing:
        trace.append(
            trace_item(
                "REQUIRED_SECTION_MISSING",
                TraceSeverity.WARNING,
                "Falta una seccion obligatoria del perfil universitario.",
                section=section_title,
            )
        )
    if not missing:
        trace.append(
            trace_item(
                "STRUCTURE_VALID",
                TraceSeverity.INFO,
                "La estructura contiene todas las secciones obligatorias del perfil.",
                profile=profile.code,
            )
        )

    return ValidationResponse(
        valid=not missing and not any(item.severity == TraceSeverity.ERROR for item in trace),
        profile=profile.code,
        document_type=request.document_type,
        required_sections=required,
        present_sections=present,
        missing_sections=missing,
        trace=trace,
    )


def _parse_markdown_citations(content: str) -> list[tuple[str, str | None, str]]:
    found = []
    for match in re.finditer(r"\[@([^\]]+)\]", content):
        raw = match.group(0)
        for part in re.split(r";\s*", match.group(1)):
            item = part.strip()
            key_match = re.match(r"([A-Za-z0-9_.:-]+)(?:,\s*(.+))?", item)
            if key_match:
                found.append((key_match.group(1), key_match.group(2), raw))
    return found


def consolidate_citations(request: CitationsRequest) -> CitationsResponse:
    trace: list[EditorialTraceItem] = []
    source_ids = {source.id for source in request.sources}
    records: dict[str, CitationRecord] = {}

    for section in request.sections:
        mentions = [(mention.key, mention.locator, mention.source_id or mention.key, mention.raw) for mention in section.citations]
        mentions.extend((key, locator, key, raw) for key, locator, raw in _parse_markdown_citations(section.content))
        for key, locator, source_id, raw in mentions:
            if key not in records:
                records[key] = CitationRecord(key=key, source_id=source_id, occurrences=0)
            record = records[key]
            record.occurrences += 1
            if locator:
                record.locators.append(locator)
            if section.id not in record.section_ids:
                record.section_ids.append(section.id)
            if source_id not in source_ids:
                trace.append(
                    trace_item(
                        "CITATION_SOURCE_MISSING",
                        TraceSeverity.ERROR,
                        "La cita no tiene fuente asociada en sources.",
                        section_id=section.id,
                        citation_key=key,
                        source_id=source_id,
                        raw=raw,
                    )
                )

    unresolved = sorted(
        {
            item.detail.get("citation_key", "")
            for item in trace
            if item.code == "CITATION_SOURCE_MISSING" and item.detail.get("citation_key")
        }
    )
    trace.append(
        trace_item(
            "CITATIONS_CONSOLIDATED",
            TraceSeverity.INFO,
            "Citas consolidadas desde metadata y Markdown.",
            count=len(records),
            unresolved=len(unresolved),
        )
    )
    return CitationsResponse(
        citations=sorted(records.values(), key=lambda item: item.key),
        unresolved_citations=unresolved,
        trace=trace,
    )


def _validate_cross_references(sections: list[SectionInput]) -> list[EditorialTraceItem]:
    trace: list[EditorialTraceItem] = []
    labels = set()
    refs: list[tuple[str, str]] = []
    for section in sections:
        content = section.content
        labels.update(re.findall(r"\\label\{([^}]+)\}", content))
        labels.update(re.findall(r"\{#([A-Za-z0-9_.:-]+)\}", content))
        labels.update(asset.label or asset.id for asset in section.assets)
        refs.extend((section.id, ref) for ref in re.findall(r"\\ref\{([^}]+)\}", content))
        refs.extend((section.id, ref) for ref in re.findall(r"\]\(#([A-Za-z0-9_.:-]+)\)", content))

    for section_id, ref in refs:
        if ref not in labels:
            trace.append(
                trace_item(
                    "CROSS_REFERENCE_TARGET_MISSING",
                    TraceSeverity.ERROR,
                    "La referencia cruzada no tiene destino declarado.",
                    section_id=section_id,
                    reference=ref,
                )
            )
    if not refs:
        trace.append(
            trace_item(
                "CROSS_REFERENCES_NOT_DECLARED",
                TraceSeverity.INFO,
                "No se declararon referencias cruzadas verificables.",
            )
        )
    return trace


def _detect_orphan_assets(sections: list[SectionInput]) -> list[EditorialTraceItem]:
    trace: list[EditorialTraceItem] = []
    all_content = "\n".join(section.content for section in sections).lower()
    for section in sections:
        for asset in section.assets:
            tokens = [asset.id, asset.label or "", asset.caption or ""]
            if not any(token and token.lower() in all_content for token in tokens):
                trace.append(
                    trace_item(
                        "ORPHAN_ASSET",
                        TraceSeverity.WARNING,
                        "El recurso declarado no parece estar referenciado en el texto.",
                        section_id=section.id,
                        asset_id=asset.id,
                        kind=asset.kind.value,
                    )
                )
            if not asset.caption:
                trace.append(
                    trace_item(
                        "ASSET_CAPTION_MISSING",
                        TraceSeverity.WARNING,
                        "El recurso no tiene caption declarado.",
                        section_id=section.id,
                        asset_id=asset.id,
                        kind=asset.kind.value,
                    )
                )
    return trace


def audit_document(request: AuditRequest) -> AuditResponse:
    trace: list[EditorialTraceItem] = [
        trace_item(
            "CONTENT_GENERATION_DISABLED",
            TraceSeverity.INFO,
            "Auditoria ejecutada sin generar contenido sustantivo.",
        )
    ]
    structure = validate_structure(
        ValidateStructureRequest(
            university_profile=request.university_profile,
            document_type=request.document_type,
            sections=request.sections,
        )
    )
    citations = consolidate_citations(CitationsRequest(sections=request.sections, sources=request.sources))
    references = consolidate_references(request.sources)

    for section in request.sections:
        if section.status == DocumentStatus.APPROVED and not section.evidence_refs:
            trace.append(
                trace_item(
                    "EVIDENCE_MISSING",
                    TraceSeverity.WARNING,
                    "La seccion aprobada no declara evidencia.",
                    section_id=section.id,
                )
            )

    trace.extend(structure.trace)
    trace.extend(citations.trace)
    trace.extend(references.trace)
    trace.extend(_validate_cross_references(request.sections))
    trace.extend(_detect_orphan_assets(request.sections))

    counts = Counter(item.severity for item in trace)
    approved_count = sum(1 for section in request.sections if section.status == DocumentStatus.APPROVED)
    skipped_count = len(request.sections) - approved_count
    summary = AuditSummary(
        errors=counts[TraceSeverity.ERROR],
        warnings=counts[TraceSeverity.WARNING],
        infos=counts[TraceSeverity.INFO],
        approved_sections=approved_count,
        skipped_sections=skipped_count,
        unresolved_citations=len(citations.unresolved_citations),
        missing_required_sections=len(structure.missing_sections),
    )
    return AuditResponse(ok=summary.errors == 0, summary=summary, trace=trace)


def create_overleaf_package(request: OverleafPackageRequest) -> OverleafPackageResponse:
    trace: list[EditorialTraceItem] = []
    latex = markdown_to_latex(request.markdown, request.title)
    trace.extend(latex.trace)

    bibliography = request.bibliography_markdown
    if bibliography is None and request.sources:
        references = consolidate_references(request.sources)
        bibliography = references.references_markdown
        trace.extend(references.trace)

    files: dict[str, str] = {
        "main.tex": latex.latex,
        "README.md": (
            "# Overleaf package\n\n"
            "Paquete generado por academic-document-engine. Revise warnings y errores del trace editorial antes de entrega final.\n"
        ),
    }
    if bibliography:
        files["references.md"] = bibliography

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zip_file:
        for filename, content in files.items():
            zip_file.writestr(filename, content)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    trace.append(
        trace_item(
            "OVERLEAF_PACKAGE_CREATED",
            TraceSeverity.INFO,
            "Paquete Overleaf generado como ZIP base64.",
            files=list(files),
        )
    )
    return OverleafPackageResponse(
        filename="academic-document-engine-overleaf.zip",
        content_base64=encoded,
        files=sorted(files),
        trace=trace,
    )

