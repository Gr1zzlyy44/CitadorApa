# Marcadores → Referencias APA 7

Convierte carpetas de marcadores del navegador en citas APA 7ma edición y las exporta a un archivo Word (.docx).

---

## Requisitos

- Python 3.11 o superior
- pip

---

## Instalación

```bash
cd bookmark_apa
pip install -r requirements.txt
```

> **Nota:** `newspaper3k` puede requerir dependencias del sistema (`libxml2`, `libxslt`).  
> Si la instalación falla, puedes eliminarlo de `requirements.txt` — el scraper funciona sin él.

---

## Uso

```bash
python app.py
```

Abre tu navegador en **http://localhost:5001**

---

## Cómo exportar marcadores

### Chrome / Edge (Chromium)

1. Abre el administrador de marcadores: `Ctrl+Shift+O`
2. Haz clic en el menú ⋮ (tres puntos) en la esquina superior derecha
3. Selecciona **"Exportar marcadores"**
4. Guarda el archivo `.html` donde prefieras

### Firefox

1. Haz clic en el ícono de marcadores (☆) o pulsa `Ctrl+Shift+B`
2. En la barra de menú: **Marcadores → Administrar marcadores**
3. En la ventana que abre: **Importar y respaldar → Exportar marcadores en HTML...**
4. Guarda el archivo `.html`

### Edge (versión antigua / Legacy)

1. `Alt+F` → **Favoritos** → **Importar favoritos**
2. En la pantalla de importación, busca la opción de **Exportar a archivo**
3. Guarda como `.html`

---

## Formato de salida APA 7

```
Apellido, N. (Año, DD de Mes). Título del artículo. Nombre del Sitio. https://url

Ministerio de Salud. (2023, 14 de marzo). Normas técnicas. Minsal. https://...

Organización Mundial de la Salud. (s.f.). Sobre la OMS. OMS. https://...
```

**Reglas de fallback:**
- Sin autor → se usa el nombre del sitio como autor corporativo
- Sin fecha → `s.f.`
- Sin título → se usa la URL
- URL inaccesible → se incluye con nota `(URL no accesible al momento de la cita)`

---

## Estructura del proyecto

```
bookmark_apa/
├── app.py             ← servidor Flask (puerto 5001)
├── parser.py          ← parseo del HTML de marcadores
├── scraper.py         ← extracción de metadata con requests + BeautifulSoup
├── apa_formatter.py   ← lógica de formato APA 7
├── exporter.py        ← generación del .docx con python-docx
├── templates/
│   └── index.html     ← interfaz completa (frontend embebido)
└── requirements.txt
```

---

## Notas técnicas

- El scraping se realiza con 5 hilos en paralelo (`ThreadPoolExecutor`)
- Timeout por URL: 10 segundos
- El progreso se actualiza en tiempo real mediante polling cada 2 segundos
- El archivo generado se guarda temporalmente y se sirve para descarga automática
