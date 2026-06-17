from __future__ import annotations

from fastapi import FastAPI

from .editorial import (
    assemble_document,
    audit_document,
    consolidate_citations,
    create_overleaf_package,
    validate_structure,
)
from .latex import markdown_to_latex
from .models import (
    AssembleRequest,
    AssemblyResponse,
    AuditRequest,
    AuditResponse,
    CitationsRequest,
    CitationsResponse,
    LatexResponse,
    OverleafPackageRequest,
    OverleafPackageResponse,
    ReferencesRequest,
    ReferencesResponse,
    ToLatexRequest,
    ValidateStructureRequest,
    ValidationResponse,
)
from .references import consolidate_references


app = FastAPI(
    title="academic-document-engine",
    version="0.1.0",
    description=(
        "Servicio headless para ensamblaje, validacion, normalizacion editorial, "
        "bibliografia APA 7, conversion LaTeX y paquetes Overleaf."
    ),
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "academic-document-engine"}


@app.post("/v1/document/assemble", response_model=AssemblyResponse)
def post_assemble(request: AssembleRequest) -> AssemblyResponse:
    return assemble_document(request)


@app.post("/v1/document/validate-structure", response_model=ValidationResponse)
def post_validate_structure(request: ValidateStructureRequest) -> ValidationResponse:
    return validate_structure(request)


@app.post("/v1/document/citations", response_model=CitationsResponse)
def post_citations(request: CitationsRequest) -> CitationsResponse:
    return consolidate_citations(request)


@app.post("/v1/document/references", response_model=ReferencesResponse)
def post_references(request: ReferencesRequest) -> ReferencesResponse:
    return consolidate_references(request.sources)


@app.post("/v1/document/to-latex", response_model=LatexResponse)
def post_to_latex(request: ToLatexRequest) -> LatexResponse:
    return markdown_to_latex(request.markdown, request.title)


@app.post("/v1/document/overleaf-package", response_model=OverleafPackageResponse)
def post_overleaf_package(request: OverleafPackageRequest) -> OverleafPackageResponse:
    return create_overleaf_package(request)


@app.post("/v1/document/audit", response_model=AuditResponse)
def post_audit(request: AuditRequest) -> AuditResponse:
    return audit_document(request)

