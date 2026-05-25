# parser.py — parseo del archivo HTML de marcadores exportado por Chrome, Firefox y Edge
from bs4 import BeautifulSoup


def parse_bookmarks(content: str) -> list[dict]:
    """
    Parsea el formato Netscape Bookmark File (HTML) usado por todos los navegadores.
    Devuelve una lista de carpetas, cada una con su nombre, cantidad de URLs y lista de URLs.
    """
    soup = BeautifulSoup(content, 'html.parser')
    carpetas: dict[str, list[str]] = {}

    # Recorremos todos los H3 — cada uno es el nombre de una carpeta
    for h3 in soup.find_all('h3'):
        nombre = h3.get_text(strip=True)
        if not nombre:
            continue

        # html.parser pone el <DL> dentro del <DT> sin cierre explícito, así que
        # el <DL> queda como hermano del <H3> dentro del mismo <DT>.
        # Buscamos primero como hermano directo del H3; si no, como hermano del DT padre.
        dl = h3.find_next_sibling('dl')
        if dl is None:
            dt_padre = h3.parent
            if dt_padre and dt_padre.name == 'dt':
                dl = dt_padre.find_next_sibling('dl')

        if not dl:
            continue

        # Recolectamos todos los enlaces <a> dentro del DL
        urls = []
        for a_tag in dl.find_all('a'):
            href = a_tag.get('href', '').strip()
            if href.startswith('http'):
                urls.append(href)

        # Eliminamos duplicados preservando orden
        urls = list(dict.fromkeys(urls))

        if urls:
            # Si ya existe la carpeta (anidamiento), la fusionamos
            if nombre in carpetas:
                carpetas[nombre].extend(u for u in urls if u not in carpetas[nombre])
            else:
                carpetas[nombre] = urls

    # Convertimos a lista ordenada alfabéticamente
    resultado = [
        {'name': nombre, 'count': len(urls), 'urls': urls}
        for nombre, urls in carpetas.items()
    ]
    return sorted(resultado, key=lambda x: x['name'].lower())
