from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .models import DocumentType


@dataclass(frozen=True)
class UniversityProfile:
    code: str
    name: str
    required_sections: dict[str, list[str]]


COMMON_RESEARCH_STRUCTURE = [
    "Portada",
    "Resumen",
    "Introduccion",
    "Planteamiento del problema",
    "Objetivos",
    "Justificacion",
    "Marco teorico",
    "Metodologia",
    "Resultados",
    "Conclusiones",
    "Bibliografia",
    "Anexos",
]

BUSINESS_PLAN_STRUCTURE = [
    "Portada",
    "Resumen ejecutivo",
    "Descripcion del negocio",
    "Analisis de mercado",
    "Plan de marketing",
    "Plan operativo",
    "Plan financiero",
    "Evaluacion de riesgos",
    "Conclusiones",
    "Bibliografia",
    "Anexos",
]

FEASIBILITY_STRUCTURE = [
    "Portada",
    "Resumen ejecutivo",
    "Antecedentes",
    "Estudio de mercado",
    "Estudio tecnico",
    "Estudio organizacional",
    "Estudio economico financiero",
    "Evaluacion de factibilidad",
    "Conclusiones",
    "Bibliografia",
    "Anexos",
]


PROFILES: dict[str, UniversityProfile] = {
    "UCATEC": UniversityProfile(
        code="UCATEC",
        name="Perfil base UCATEC",
        required_sections={
            "monografia": COMMON_RESEARCH_STRUCTURE,
            "tesis": COMMON_RESEARCH_STRUCTURE + ["Propuesta"],
            "proyecto_de_grado": COMMON_RESEARCH_STRUCTURE + ["Propuesta"],
            "plan_de_negocio": BUSINESS_PLAN_STRUCTURE,
            "factibilidad": FEASIBILITY_STRUCTURE,
            "prefactibilidad": FEASIBILITY_STRUCTURE[:-3]
            + ["Evaluacion preliminar", "Bibliografia", "Anexos"],
        },
    ),
    "UMSS": UniversityProfile(
        code="UMSS",
        name="Universidad Mayor de San Simon",
        required_sections={
            "monografia": COMMON_RESEARCH_STRUCTURE,
            "tesis": [
                "Portada",
                "Resumen",
                "Introduccion",
                "Problema de investigacion",
                "Objetivos",
                "Hipotesis",
                "Justificacion",
                "Marco teorico",
                "Diseno metodologico",
                "Resultados",
                "Discusion",
                "Conclusiones",
                "Bibliografia",
                "Anexos",
            ],
            "proyecto_de_grado": COMMON_RESEARCH_STRUCTURE + ["Propuesta tecnica"],
            "plan_de_negocio": BUSINESS_PLAN_STRUCTURE,
            "factibilidad": FEASIBILITY_STRUCTURE,
            "prefactibilidad": FEASIBILITY_STRUCTURE[:-3]
            + ["Evaluacion preliminar", "Bibliografia", "Anexos"],
        },
    ),
    "UCB": UniversityProfile(
        code="UCB",
        name="Universidad Catolica Boliviana",
        required_sections={
            "monografia": COMMON_RESEARCH_STRUCTURE,
            "tesis": [
                "Portada",
                "Resumen",
                "Abstract",
                "Introduccion",
                "Planteamiento del problema",
                "Objetivos",
                "Justificacion",
                "Marco teorico",
                "Marco metodologico",
                "Resultados",
                "Conclusiones",
                "Referencias",
                "Anexos",
            ],
            "proyecto_de_grado": COMMON_RESEARCH_STRUCTURE + ["Propuesta"],
            "plan_de_negocio": BUSINESS_PLAN_STRUCTURE,
            "factibilidad": FEASIBILITY_STRUCTURE,
            "prefactibilidad": FEASIBILITY_STRUCTURE[:-3]
            + ["Evaluacion preliminar", "Bibliografia", "Anexos"],
        },
    ),
    "UNIFRANZ": UniversityProfile(
        code="UNIFRANZ",
        name="Universidad Privada Franz Tamayo",
        required_sections={
            "monografia": COMMON_RESEARCH_STRUCTURE,
            "tesis": COMMON_RESEARCH_STRUCTURE + ["Propuesta de solucion"],
            "proyecto_de_grado": [
                "Portada",
                "Resumen ejecutivo",
                "Introduccion",
                "Diagnostico",
                "Objetivos",
                "Justificacion",
                "Marco teorico",
                "Metodologia",
                "Propuesta de solucion",
                "Validacion",
                "Conclusiones",
                "Bibliografia",
                "Anexos",
            ],
            "plan_de_negocio": BUSINESS_PLAN_STRUCTURE,
            "factibilidad": FEASIBILITY_STRUCTURE,
            "prefactibilidad": FEASIBILITY_STRUCTURE[:-3]
            + ["Evaluacion preliminar", "Bibliografia", "Anexos"],
        },
    ),
}


def normalize_heading(value: str) -> str:
    without_accents = unicodedata.normalize("NFKD", value)
    ascii_value = "".join(ch for ch in without_accents if not unicodedata.combining(ch))
    lowered = ascii_value.lower()
    return re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")


def get_profile(code: str) -> UniversityProfile | None:
    return PROFILES.get(code.upper())


def required_sections_for(profile: UniversityProfile, document_type: DocumentType) -> list[str]:
    return profile.required_sections.get(document_type, [])
