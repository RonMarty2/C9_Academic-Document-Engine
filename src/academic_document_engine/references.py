from __future__ import annotations

from .models import (
    CitationSource,
    EditorialTraceItem,
    ReferencesResponse,
    SourceType,
    TraceSeverity,
)


def _format_author_name(author: str) -> str:
    cleaned = " ".join(author.split())
    if "," in cleaned:
        return cleaned
    parts = cleaned.split()
    if len(parts) <= 1:
        return cleaned
    surname = parts[-1]
    initials = " ".join(f"{part[0]}." for part in parts[:-1] if part)
    return f"{surname}, {initials}"


def _format_authors(authors: list[str]) -> str:
    formatted = [_format_author_name(author) for author in authors]
    if not formatted:
        return ""
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) == 2:
        return f"{formatted[0]} & {formatted[1]}"
    return f"{', '.join(formatted[:-1])}, & {formatted[-1]}"


def _source_trace(source: CitationSource) -> list[EditorialTraceItem]:
    trace: list[EditorialTraceItem] = []
    if not source.authors:
        trace.append(
            EditorialTraceItem(
                code="REFERENCE_AUTHOR_MISSING",
                severity=TraceSeverity.WARNING,
                message="La fuente no declara autores; se mantiene el titulo sin inventar autoria.",
                detail={"source_id": source.id},
            )
        )
    if not source.year:
        trace.append(
            EditorialTraceItem(
                code="REFERENCE_YEAR_MISSING",
                severity=TraceSeverity.WARNING,
                message="La fuente no declara anio; se usa marcador APA 's. f.' y se registra warning.",
                detail={"source_id": source.id},
            )
        )
    if not source.title.strip():
        trace.append(
            EditorialTraceItem(
                code="REFERENCE_TITLE_MISSING",
                severity=TraceSeverity.ERROR,
                message="La fuente no tiene titulo y no puede formatearse de manera confiable.",
                detail={"source_id": source.id},
            )
        )
    return trace


def format_apa7_source(source: CitationSource) -> str:
    authors = _format_authors(source.authors)
    year = source.year or "s. f."
    title = source.title.strip()
    prefix = f"{authors} ({year})." if authors else f"{title} ({year})."

    if source.type == SourceType.ARTICLE:
        journal_bits = []
        if source.journal:
            journal_bits.append(source.journal)
        if source.volume:
            volume = source.volume
            if source.issue:
                volume += f"({source.issue})"
            journal_bits.append(volume)
        if source.pages:
            journal_bits.append(source.pages)
        journal_text = ", ".join(journal_bits)
        reference = f"{prefix} {title}. {journal_text}.".strip()
    elif source.type == SourceType.WEB:
        site = source.publisher or source.institution
        reference = f"{prefix} {title}."
        if site:
            reference += f" {site}."
    elif source.type == SourceType.THESIS:
        institution = source.institution or source.publisher
        reference = f"{prefix} {title} [Tesis]."
        if institution:
            reference += f" {institution}."
    elif source.type == SourceType.REPORT:
        publisher = source.publisher or source.institution
        reference = f"{prefix} {title}."
        if publisher:
            reference += f" {publisher}."
    else:
        reference = f"{prefix} {title}."
        if source.publisher:
            reference += f" {source.publisher}."

    if source.doi:
        reference += f" https://doi.org/{source.doi.removeprefix('https://doi.org/')}"
    elif source.url:
        reference += f" {source.url}"
    return " ".join(reference.split())


def consolidate_references(sources: list[CitationSource]) -> ReferencesResponse:
    trace: list[EditorialTraceItem] = []
    references = []
    for source in sorted(sources, key=lambda item: (_format_authors(item.authors), item.year or "", item.title)):
        trace.extend(_source_trace(source))
        if source.title.strip():
            references.append(format_apa7_source(source))
    markdown = "\n".join(f"- {reference}" for reference in references)
    trace.append(
        EditorialTraceItem(
            code="APA7_REFERENCES_CONSOLIDATED",
            severity=TraceSeverity.INFO,
            message="Bibliografia APA 7 consolidada a partir de fuentes declaradas.",
            detail={"count": len(references)},
        )
    )
    return ReferencesResponse(references_markdown=markdown, references=references, trace=trace)

