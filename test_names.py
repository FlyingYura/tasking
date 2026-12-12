import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document

from parsers.students_parser import parse_students_tables
from parsers.teachers_parser import parse_teachers_list


class NameImportTests(unittest.TestCase):
    def test_double_names(self):
        doc = Document()
        table = doc.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "КН-21"
        for dash in ("-", " ‐ ", "‑", "– ", " —", "-\n"):
            table.add_row().cells[0].text = f"1) Коваль Анна{dash}Анастасія Іванівна"
        table.add_row().cells[0].text = "Коваль-Бондар Олена"
        doc.add_paragraph("Петренко Марта - Марія Петрівна — викладач математики")
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "names.docx")
            doc.save(path)
            students = parse_students_tables(path)["КН-21"]["students"]
            teachers = parse_teachers_list(path)
        expected = ["Коваль Анна-Анастасія Іванівна", "Коваль-Бондар Олена"]
        self.assertEqual([s["full_name"] for s in students], expected)
        self.assertEqual([t["full_name"] for t in teachers],
                         expected + ["Петренко Марта-Марія Петрівна"])
