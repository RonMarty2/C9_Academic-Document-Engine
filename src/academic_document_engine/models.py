from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class TraceSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class DocumentStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AssetKind(str, Enum):
    TABLE = "table"
    FIGURE = "figure"
    CHART = "chart"


class SourceType(str, Enum):
    BOOK = "book"
    ARTICLE = "article"
    WEB = "web"
    THESIS = "thesis"
    REPORT = "report"
    OTHER = "other"


DocumentType = Literal[
    "monografia",
    "tesis",
    "proyecto_de_grado",
    "plan_de_negocio",
    "factibilidad",
    "prefactibilidad",
]


class EditorialTraceItem(BaseModel):
    code: str
    severity: TraceSeverity
    message: str
    section_id: str | None = None
    detail: dict[str, Any] = Field(default_factory=dict)


class DocumentAsset(BaseModel):
    id: str
    kind: AssetKind
    caption: str | None = None
    label: str | None = None


class CitationMention(BaseModel):
    key: str
    source_id: str | None = None
    locator: str | None = None
    raw: str | None = None


class CitationSource(BaseModel):
    id: str
    type: SourceType = SourceType.OTHER
    authors: list[str] = Field(default_factory=list)
    year: str | None = None
    title: str
    publisher: str | None = None
    journal: str | None = None
    volume: str | None = None
    issue: str | None = None
    pages: str | None = None
    doi: str | None = None
    url: str | None = None
    institution: str | None = None
    accessed_at: str | None = None


class SectionInput(BaseModel):
    id: str
    title: str
    content: str = ""
    status: DocumentStatus = DocumentStatus.APPROVED
    order: int | None = None
    level: int = Field(default=1, ge=1, le=4)
    source_brain: str | None = None
    evidence_refs: list[str] = Field(default_factory=list)
    citations: list[CitationMention] = Field(default_factory=list)
    assets: list[DocumentAsset] = Field(default_factory=list)


class DocumentRequestBase(BaseModel):
    university_profile: str
    document_type: DocumentType
    title: str | None = None
    sections: list[SectionInput] = Field(default_factory=list)
    sources: list[CitationSource] = Field(default_factory=list)


class AssembleRequest(DocumentRequestBase):
    normalize_tone: bool = True
    include_generated_indexes: bool = True


class ValidateStructureRequest(BaseModel):
    university_profile: str
    document_type: DocumentType
    sections: list[SectionInput] = Field(default_factory=list)


class CitationsRequest(BaseModel):
    sections: list[SectionInput] = Field(default_factory=list)
    sources: list[CitationSource] = Field(default_factory=list)


class ReferencesRequest(BaseModel):
    sources: list[CitationSource] = Field(default_factory=list)
    style: Literal["apa7"] = "apa7"


class ToLatexRequest(BaseModel):
    markdown: str
    title: str | None = None
    university_profile: str | None = None


class OverleafPackageRequest(BaseModel):
    markdown: str
    title: str
    university_profile: str | None = None
    sources: list[CitationSource] = Field(default_factory=list)
    bibliography_markdown: str | None = None


class AuditRequest(DocumentRequestBase):
    pass


class AssemblyResponse(BaseModel):
    document_markdown: str
    included_sections: list[str]
    trace: list[EditorialTraceItem]


class ValidationResponse(BaseModel):
    valid: bool
    profile: str
    document_type: str
    required_sections: list[str]
    present_sections: list[str]
    missing_sections: list[str]
    trace: list[EditorialTraceItem]


class CitationRecord(BaseModel):
    key: str
    source_id: str | None = None
    occurrences: int
    locators: list[str] = Field(default_factory=list)
    section_ids: list[str] = Field(default_factory=list)


class CitationsResponse(BaseModel):
    citations: list[CitationRecord]
    unresolved_citations: list[str]
    trace: list[EditorialTraceItem]


class ReferencesResponse(BaseModel):
    references_markdown: str
    references: list[str]
    trace: list[EditorialTraceItem]


class LatexResponse(BaseModel):
    latex: str
    trace: list[EditorialTraceItem]


class OverleafPackageResponse(BaseModel):
    filename: str
    content_base64: str
    files: list[str]
    trace: list[EditorialTraceItem]


class AuditSummary(BaseModel):
    errors: int
    warnings: int
    infos: int
    approved_sections: int
    skipped_sections: int
    unresolved_citations: int
    missing_required_sections: int


class AuditResponse(BaseModel):
    ok: bool
    summary: AuditSummary
    trace: list[EditorialTraceItem]

