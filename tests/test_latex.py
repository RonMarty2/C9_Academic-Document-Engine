import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from academic_document_engine.latex import escape_latex, markdown_to_latex  # noqa: E402


class LatexConversionTests(unittest.TestCase):
    def test_headings_and_special_characters_are_escaped(self) -> None:
        response = markdown_to_latex("# Introduccion\n\nCosto & valor 50% con A_B.", "Tesis & prueba")

        self.assertIn(r"\title{Tesis \& prueba}", response.latex)
        self.assertIn(r"\section{Introduccion}", response.latex)
        self.assertIn(r"Costo \& valor 50\% con A\_B.", response.latex)

    def test_markdown_table_becomes_longtable(self) -> None:
        response = markdown_to_latex(
            "| Variable | Valor |\n| --- | --- |\n| Mercado | 10% |\n",
            "Tabla",
        )

        self.assertIn(r"\begin{longtable}{ll}", response.latex)
        self.assertIn(r"Variable & Valor \\", response.latex)
        self.assertIn(r"Mercado & 10\% \\", response.latex)
        self.assertIn(r"\end{longtable}", response.latex)

    def test_citations_become_latex_cite_commands(self) -> None:
        response = markdown_to_latex("Texto con evidencia [@garcia2023; @perez2024, p. 18].", "Citas")

        self.assertIn(r"\cite{garcia2023}", response.latex)
        self.assertIn(r"\cite[p. 18]{perez2024}", response.latex)

    def test_lists_and_figures_are_rendered(self) -> None:
        response = markdown_to_latex("- Uno\n- Dos\n\n![Figura de prueba](figures/a.png)", "Figura")

        self.assertIn(r"\begin{itemize}", response.latex)
        self.assertIn(r"\item Uno", response.latex)
        self.assertIn(r"\includegraphics[width=0.85\textwidth]{figures/a.png}", response.latex)
        self.assertIn(r"\caption{Figura de prueba}", response.latex)

    def test_escape_latex_covers_reserved_characters(self) -> None:
        self.assertEqual(
            escape_latex(r"\&%$#_{}~^"),
            r"\textbackslash{}\&\%\$\#\_\{\}\textasciitilde{}\textasciicircum{}",
        )


if __name__ == "__main__":
    unittest.main()

