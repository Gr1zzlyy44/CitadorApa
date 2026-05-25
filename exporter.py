# exporter.py — generación del archivo Word (.docx) con citas en formato APA 7
import os
import tempfile
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING


def export_docx(referencias: list[str], nombre_archivo: str) -> str:
    """
    Genera un documento Word con las referencias APA formateadas según las
    especificaciones de la 7ma edición:
      - Título "Referencias" centrado, negrita, 14pt
      - Fuente: Times New Roman 12pt
      - Interlineado doble
      - Sangría francesa (hanging indent) de 1.27cm
      - Entradas ya ordenadas alfabéticamente

    Devuelve la ruta absoluta del archivo generado.
    """
    doc = Document()

    # Estilo base del documento
    estilo_normal = doc.styles['Normal']
    estilo_normal.font.name = 'Times New Roman'
    estilo_normal.font.size = Pt(12)

    # Márgenes APA: 2.54cm por todos los lados (1 pulgada)
    for seccion in doc.sections:
        seccion.top_margin = Cm(2.54)
        seccion.bottom_margin = Cm(2.54)
        seccion.left_margin = Cm(2.54)
        seccion.right_margin = Cm(2.54)

    # Título "Referencias"
    parrafo_titulo = doc.add_paragraph()
    parrafo_titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _configurar_espaciado(parrafo_titulo, doble=True, antes=0, despues=0)
    run_titulo = parrafo_titulo.add_run('Referencias')
    run_titulo.bold = True
    run_titulo.font.name = 'Times New Roman'
    run_titulo.font.size = Pt(14)

    # Párrafo en blanco después del título (APA requiere no dejar espacio extra,
    # pero un salto ayuda a la lectura visual)
    parrafo_espacio = doc.add_paragraph()
    _configurar_espaciado(parrafo_espacio, doble=True, antes=0, despues=0)

    # Referencias
    for cita in referencias:
        parrafo = doc.add_paragraph()
        parrafo.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        # Sangría francesa: primera línea negativa, margen izquierdo positivo
        fmt = parrafo.paragraph_format
        fmt.first_line_indent = Cm(-1.27)
        fmt.left_indent = Cm(1.27)
        _configurar_espaciado(parrafo, doble=True, antes=0, despues=0)

        run = parrafo.add_run(cita)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)

    # Guardar en directorio temporal
    directorio_temp = tempfile.gettempdir()
    ruta = os.path.join(directorio_temp, nombre_archivo)
    doc.save(ruta)
    return ruta


def _configurar_espaciado(parrafo, doble: bool = True, antes: int = 0, despues: int = 0):
    """Aplica interlineado doble y espaciado antes/después a un párrafo."""
    fmt = parrafo.paragraph_format
    if doble:
        fmt.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    fmt.space_before = Pt(antes)
    fmt.space_after = Pt(despues)
