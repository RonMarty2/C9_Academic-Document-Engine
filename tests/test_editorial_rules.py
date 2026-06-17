import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from academic_document_engine.editorial import audit_document, consolidate_citations, validate_structure  # noqa: E402
from academic_document_engine.models import AuditRequest, CitationsRequest, SectionInput, ValidateStructureRequest  # noqa: E402


class EditorialRuleTests(unittest.TestCase):
    def test_missing_citation_source_is_error(self) -> None:
        response = consolidate_citations(
            CitationsRequest(
                sections=[
                    SectionInput(
                        id="intro",
                        title="Introduccion",
                        content="Texto con cita [@fuente_inexistente].",
                    )
                ],
                sources=[],
            )
        )

        self.assertEqual(response.unresolved_citations, ["fuente_inexistente"])
        self.assertTrue(any(item.severity == "error" for item in response.trace))

    def test_structure_validation_uses_university_profile(self) -> None:
        response = validate_structure(
            ValidateStructureRequest(
                university_profile="UMSS",
                document_type="tesis",
                sections=[SectionInput(id="portada", title="Portada", content="Datos.")],
            )
        )

        self.assertFalse(response.valid)
        self.assertIn("Resumen", response.missing_sections)

    def test_audit_warns_when_evidence_is_missing(self) -> None:
        response = audit_document(
            AuditRequest(
                university_profile="UCATEC",
                document_type="monografia",
                sections=[
                    SectionInput(
                        id="intro",
                        title="Introduccion",
                        content="Texto aprobado sin evidencia declarada.",
                    )
                ],
                sources=[],
            )
        )

        self.assertGreaterEqual(response.summary.warnings, 1)
        self.assertTrue(any(item.code == "EVIDENCE_MISSING" for item in response.trace))


if __name__ == "__main__":
    unittest.main()

