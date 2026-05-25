# apa_formatter.py — lógica de formato APA 7ma edición
import re

MESES_ES = {
    1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
    5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
    9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre',
}

# Palabras que sugieren que el autor es una organización, no una persona
_ORG_KEYWORDS = re.compile(
    r'\b(ministerio|universidad|instituto|organización|organization|organisation|'
    r'department|departamento|agencia|agency|gobierno|government|fundación|foundation|'
    r'asociación|association|centro|center|comité|committee|consejo|council|'
    r'oficina|office|corporación|corporation|empresa|company|grupo|group|'
    r'programa|program|servicio|service|dirección|direction|secretaría|secretariat|'
    r'oms|who|onu|un |iae|fao|ilo|oit|bnp|bbc|cnn|nhs|cdc|nih)\b',
    re.IGNORECASE
)


def _es_organizacion(nombre: str) -> bool:
    """Heurística para detectar si el autor es una organización."""
    if not nombre:
        return False
    palabras = nombre.split()
    # Más de 4 palabras → probablemente organización
    if len(palabras) > 4:
        return True
    # Contiene palabras clave de organizaciones
    if _ORG_KEYWORDS.search(nombre):
        return True
    # Una sola palabra → puede ser acrónimo/organización
    if len(palabras) == 1:
        return True
    return False


def formatear_autor_apa(autor: str) -> str:
    """
    Convierte nombre de autor al formato APA:
    'Carlos Pérez' → 'Pérez, C.'
    'Juan Carlos Pérez González' → 'Pérez González, J. C.'
    Si ya tiene coma, se asume formato APA previo.
    Organizaciones se retornan sin cambios.
    """
    if not autor:
        return None

    autor = autor.strip()

    # Ya está en formato APA (Apellido, N.) o tiene coma
    if ',' in autor:
        return autor

    # Organización → sin cambios
    if _es_organizacion(autor):
        return autor

    palabras = [p for p in autor.split() if p]
    if len(palabras) == 1:
        return palabras[0]

    if len(palabras) == 2:
        # "Carlos Pérez" → "Pérez, C."
        return f"{palabras[1]}, {palabras[0][0].upper()}."

    if len(palabras) == 3:
        # "Juan Carlos Pérez" → "Pérez, J. C."
        iniciales = ' '.join(f"{p[0].upper()}." for p in palabras[:-1])
        return f"{palabras[-1]}, {iniciales}"

    # 4+ palabras: dos apellidos + nombre(s)
    # Heurística: últimas dos palabras = apellidos, resto = nombres
    apellidos = ' '.join(palabras[-2:])
    iniciales = ' '.join(f"{p[0].upper()}." for p in palabras[:-2])
    return f"{apellidos}, {iniciales}"


def formatear_fecha_apa(fecha_tupla: tuple | None) -> str:
    """
    Convierte (año, mes, día) al formato de fecha APA en español.
    Si falta la fecha → 's.f.'
    """
    if not fecha_tupla:
        return 's.f.'

    anio, mes, dia = fecha_tupla

    if mes and dia:
        return f"{anio}, {dia} de {MESES_ES[mes]}"
    elif mes:
        return f"{anio}, {MESES_ES[mes]}"
    elif anio:
        return str(anio)
    return 's.f.'


def formatear_apa(metadata: dict) -> str:
    """
    Genera la cita APA 7 completa a partir de la metadata extraída.

    Formato:
    Autor, N. (Año, DD de Mes). Título del artículo. Nombre del Sitio. URL

    Reglas de fallback:
    - Sin autor → usar nombre del sitio como autor corporativo
    - Sin fecha → 's.f.'
    - Sin título → URL en su lugar
    - URL inaccesible → agregar nota al final
    """
    url = metadata.get('url', '')
    titulo = (metadata.get('title') or '').strip()
    autor_raw = (metadata.get('author') or '').strip()
    fecha = metadata.get('date')
    nombre_sitio = (metadata.get('site_name') or '').strip()
    accesible = metadata.get('accessible', True)

    # Autor
    if autor_raw:
        autor_apa = formatear_autor_apa(autor_raw)
    else:
        # Autor corporativo: usar nombre del sitio
        autor_apa = nombre_sitio or 'Autor desconocido'

    # Fecha
    fecha_apa = formatear_fecha_apa(fecha)

    # Título (si falta, usar la URL)
    titulo_apa = titulo if titulo else url

    # Nombre del sitio
    sitio_apa = nombre_sitio if nombre_sitio else 'Sitio web'

    # Construir cita (evitar doble punto cuando el autor ya termina en ".")
    sep_autor = " " if autor_apa.endswith('.') else ". "
    cita = f"{autor_apa}{sep_autor}({fecha_apa}). {titulo_apa}. {sitio_apa}. {url}"

    if not accesible:
        cita += " (URL no accesible al momento de la cita)"

    return cita


def clave_orden(cita: str) -> str:
    """Clave para ordenar alfabéticamente ignorando acentos y mayúsculas."""
    import unicodedata
    cita_norm = unicodedata.normalize('NFD', cita.lower())
    return ''.join(c for c in cita_norm if unicodedata.category(c) != 'Mn')
