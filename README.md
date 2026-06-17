# academic-document-engine

Servicio headless para ensamblar, validar, normalizar, citar, convertir a LaTeX y preparar paquetes Overleaf para documentos academicos.

El servicio actua como cerebro documental, editorial, bibliografico y de compilacion. Consume secciones aprobadas generadas por otros cerebros, pero no inventa contenido sustantivo: solo ensambla, corrige tono, valida, formatea y marca hallazgos en un trace editorial.

## Alcance

Soporta:

- Monografias.
- Tesis.
- Proyecto de Grado.
- Planes de negocio.
- Factibilidad.
- Pre-factibilidad.

Funciones incluidas:

- Ensamblar secciones aprobadas.
- Normalizar tono academico con reglas deterministicas.
- Validar estructura por perfil universitario.
- Generar indice, indice de tablas, figuras y graficos.
- Consolidar citas.
- Consolidar bibliografia APA 7.
- Convertir Markdown a LaTeX.
- Preparar paquete Overleaf en ZIP base64.
- Validar referencias cruzadas.
- Detectar tablas, figuras y graficos huerfanos.
- Detectar secciones incompletas.
- Devolver trace editorial en cada respuesta.

## Ejecucion local

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .
uvicorn academic_document_engine.api:app --reload --host 0.0.0.0 --port 8080
```

Documentacion interactiva:

- Swagger UI: `http://localhost:8080/docs`
- OpenAPI JSON: `http://localhost:8080/openapi.json`

Tambien se incluye una version exportada en `openapi/openapi.json`.

## Docker

```bash
docker build -t academic-document-engine .
docker run --rm -p 8080:8080 academic-document-engine
```

## Endpoints

- `POST /v1/document/assemble`
- `POST /v1/document/validate-structure`
- `POST /v1/document/citations`
- `POST /v1/document/references`
- `POST /v1/document/to-latex`
- `POST /v1/document/overleaf-package`
- `POST /v1/document/audit`

## Perfiles universitarios

El motor incluye perfiles base para:

- `UCATEC`
- `UMSS`
- `UCB`
- `UNIFRANZ`

Los perfiles definen secciones obligatorias por tipo documental y sirven para validar estructura. Son editables desde `src/academic_document_engine/profiles.py`.

## Ejemplos

La carpeta `examples/` contiene payloads listos para probar:

- `examples/ucatec_assemble.json`
- `examples/umss_audit.json`
- `examples/ucb_to_latex.json`
- `examples/unifranz_overleaf_package.json`

Ejemplo con `curl`:

```bash
curl -X POST http://localhost:8080/v1/document/audit ^
  -H "Content-Type: application/json" ^
  --data @examples/umss_audit.json
```

## Reglas editoriales

El servicio aplica estas garantias:

- No genera contenido sustantivo nuevo.
- Solo incorpora secciones con `status = "approved"` en el ensamblado.
- Si una seccion aprobada no declara evidencia en `evidence_refs`, devuelve warning.
- Si una cita no tiene fuente asociada en `sources`, devuelve error.
- Si un perfil universitario no existe, devuelve error.
- Si faltan secciones obligatorias del perfil, devuelve warning.
- Si existen referencias cruzadas sin destino, devuelve error.
- Si tablas, figuras o graficos no son referenciados por su `id`, `label` o `caption`, devuelve warning.

## Contrato minimo de seccion

```json
{
  "id": "intro",
  "title": "Introduccion",
  "content": "Texto aprobado con una cita [@garcia2023].",
  "status": "approved",
  "source_brain": "research-brain",
  "evidence_refs": ["garcia2023"],
  "assets": [
    {
      "id": "tabla-contexto",
      "kind": "table",
      "caption": "Resumen del contexto institucional"
    }
  ]
}
```

## Pruebas

Las pruebas usan `unittest` para no exigir dependencias de desarrollo:

```bash
python -m unittest discover -s tests
```

Incluyen pruebas de conversion LaTeX para encabezados, tablas Markdown, citas, imagenes, listas y escape de caracteres especiales.

