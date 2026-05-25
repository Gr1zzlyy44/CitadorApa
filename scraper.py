# scraper.py — extracción de metadata de páginas web para citas APA
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
}

MESES_ES = {
    1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
    5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
    9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre',
}


def obtener_dominio(url: str) -> str:
    """Extrae el dominio limpio sin www."""
    try:
        netloc = urlparse(url).netloc
        return re.sub(r'^www\.', '', netloc)
    except Exception:
        return url


def nombre_legible_dominio(dominio: str) -> str:
    """Convierte 'minsal.cl' → 'Minsal'."""
    partes = dominio.split('.')
    if len(partes) >= 2:
        return partes[-2].capitalize()
    return dominio.capitalize()


def parsear_fecha(fecha_str: str) -> tuple | None:
    """
    Intenta parsear una cadena de fecha en varios formatos.
    Devuelve (año, mes, día) o None si no se puede parsear.
    Mes y día pueden ser None si no están disponibles.
    """
    if not fecha_str:
        return None

    fecha_str = fecha_str.strip()

    # Formatos ISO y comunes
    formatos = [
        '%Y-%m-%dT%H:%M:%S%z',
        '%Y-%m-%dT%H:%M:%SZ',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%d',
        '%d/%m/%Y',
        '%m/%d/%Y',
        '%B %d, %Y',
        '%d de %B de %Y',
    ]
    for fmt in formatos:
        try:
            dt = datetime.strptime(fecha_str[:25], fmt)
            return (dt.year, dt.month, dt.day)
        except Exception:
            continue

    # Fallback: solo el año
    match = re.search(r'\b(20\d{2}|19\d{2})\b', fecha_str)
    if match:
        return (int(match.group(1)), None, None)

    return None


def _extraer_con_bs4(html: str, url_final: str) -> dict:
    """Extrae metadata usando BeautifulSoup."""
    soup = BeautifulSoup(html, 'html.parser')
    dominio = obtener_dominio(url_final)
    datos: dict = {
        'url': url_final,
        'domain': dominio,
        'title': None,
        'author': None,
        'date': None,
        'site_name': None,
    }

    # --- Título ---
    for selector in [
        ('meta', {'property': 'og:title'}),
        ('meta', {'name': 'twitter:title'}),
    ]:
        tag = soup.find(*selector)
        if tag and tag.get('content', '').strip():
            datos['title'] = tag['content'].strip()
            break
    if not datos['title']:
        title_tag = soup.find('title')
        if title_tag:
            datos['title'] = title_tag.get_text(strip=True)
    if not datos['title']:
        h1 = soup.find('h1')
        if h1:
            datos['title'] = h1.get_text(strip=True)

    # --- Autor ---
    meta_autores = [
        ('meta', {'name': 'author'}),
        ('meta', {'property': 'article:author'}),
        ('meta', {'name': 'twitter:creator'}),
        ('meta', {'property': 'og:article:author'}),
        ('meta', {'name': 'DC.creator'}),
    ]
    for selector in meta_autores:
        tag = soup.find(*selector)
        if tag and tag.get('content', '').strip():
            datos['author'] = tag['content'].strip()
            break

    # Fallback: buscar byline en clases comunes
    if not datos['author']:
        patrones_byline = re.compile(r'byline|author|post-author|article-author|entry-author', re.I)
        for el in soup.find_all(class_=patrones_byline):
            texto = el.get_text(strip=True)
            # Filtrar textos genéricos o demasiado largos
            if texto and 3 < len(texto) < 100 and not re.match(r'^\d', texto):
                # Limpiar prefijos comunes como "Por:", "By:"
                texto = re.sub(r'^(por|by)[:\s]+', '', texto, flags=re.I).strip()
                if texto:
                    datos['author'] = texto
                    break

    # --- Fecha de publicación ---
    meta_fechas = [
        ('meta', {'property': 'article:published_time'}),
        ('meta', {'property': 'og:published_time'}),
        ('meta', {'itemprop': 'datePublished'}),
        ('meta', {'name': 'date'}),
        ('meta', {'name': 'DC.date'}),
        ('meta', {'name': 'publishedTime'}),
    ]
    for selector in meta_fechas:
        tag = soup.find(*selector)
        if tag and tag.get('content', '').strip():
            datos['date'] = parsear_fecha(tag['content'])
            if datos['date']:
                break

    # Fallback: tag <time>
    if not datos['date']:
        time_tag = soup.find('time')
        if time_tag:
            dt_attr = time_tag.get('datetime', '') or time_tag.get_text(strip=True)
            datos['date'] = parsear_fecha(dt_attr)

    # --- Nombre del sitio ---
    og_site = soup.find('meta', property='og:site_name')
    if og_site and og_site.get('content', '').strip():
        datos['site_name'] = og_site['content'].strip()
    else:
        datos['site_name'] = nombre_legible_dominio(dominio)

    return datos


def scrape_url(url: str) -> dict:
    """
    Raspa una URL y devuelve su metadata.
    Siempre devuelve un dict aunque falle, con 'accessible': False.
    """
    dominio = obtener_dominio(url)
    metadata = {
        'url': url,
        'domain': dominio,
        'title': None,
        'author': None,
        'date': None,
        'site_name': nombre_legible_dominio(dominio),
        'accessible': True,
        'error': None,
    }

    try:
        resp = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
        resp.raise_for_status()
        url_final = resp.url
        metadata['url'] = url_final
        metadata['domain'] = obtener_dominio(url_final)

        datos = _extraer_con_bs4(resp.text, url_final)
        metadata.update(datos)

        # Intentar enriquecer con trafilatura si faltan campos clave
        if not metadata['author'] or not metadata['date']:
            try:
                import trafilatura
                meta_extra = trafilatura.extract_metadata(resp.text)
                if meta_extra:
                    if not metadata['author'] and meta_extra.author:
                        metadata['author'] = meta_extra.author
                    if not metadata['date'] and meta_extra.date:
                        metadata['date'] = parsear_fecha(meta_extra.date)
                    if not metadata['title'] and meta_extra.title:
                        metadata['title'] = meta_extra.title
            except Exception:
                pass  # trafilatura es opcional

    except requests.exceptions.SSLError:
        # Reintento sin verificación SSL para sitios con certificados defectuosos
        try:
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            resp = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True, verify=False)
            resp.raise_for_status()
            datos = _extraer_con_bs4(resp.text, resp.url)
            metadata.update(datos)
        except Exception as e:
            metadata['accessible'] = False
            metadata['error'] = f'SSL error: {str(e)}'
    except Exception as e:
        metadata['accessible'] = False
        metadata['error'] = str(e)

    return metadata


def scrape_urls(urls: list[str], callback) -> None:
    """
    Raspa múltiples URLs en paralelo (máx. 5 hilos).
    Llama a callback(url, metadata, status) por cada URL procesada.
    """
    with ThreadPoolExecutor(max_workers=5) as executor:
        futuros = {executor.submit(scrape_url, url): url for url in urls}

        for futuro in as_completed(futuros):
            url = futuros[futuro]
            try:
                meta = futuro.result()
            except Exception as e:
                dominio = obtener_dominio(url)
                meta = {
                    'url': url,
                    'domain': dominio,
                    'title': None,
                    'author': None,
                    'date': None,
                    'site_name': nombre_legible_dominio(dominio),
                    'accessible': False,
                    'error': str(e),
                }

            if not meta['accessible']:
                status = 'error'
            elif meta['title'] and (meta['author'] or meta['date']):
                status = 'ok'
            else:
                status = 'partial'

            callback(url, meta, status)
