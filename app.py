# app.py — servidor Flask principal para la app de conversión de marcadores a APA 7
import re
import os
import uuid
import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # Máx. 10 MB por archivo

# Almacén en memoria de trabajos de procesamiento
# { job_id: { status, total, done, progress[], results[], folder_name, filename, filepath } }
trabajos: dict[str, dict] = {}


# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    """Sirve la interfaz principal."""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload():
    """
    Recibe el archivo HTML de marcadores, lo parsea y devuelve la lista de carpetas.
    """
    archivo = request.files.get('file')
    if not archivo:
        return jsonify({'error': 'No se recibió ningún archivo'}), 400

    nombre = archivo.filename or ''
    if not nombre.lower().endswith('.html'):
        return jsonify({'error': 'El archivo debe ser .html'}), 400

    try:
        contenido = archivo.read().decode('utf-8', errors='replace')
    except Exception as e:
        return jsonify({'error': f'Error al leer el archivo: {str(e)}'}), 400

    from parser import parse_bookmarks
    carpetas = parse_bookmarks(contenido)

    if not carpetas:
        return jsonify({'error': 'No se encontraron carpetas con marcadores en el archivo'}), 400

    return jsonify({'folders': carpetas})


@app.route('/process', methods=['POST'])
def process():
    """
    Inicia el trabajo de scraping en un hilo separado.
    Devuelve un job_id para hacer polling del progreso.
    """
    datos = request.get_json()
    if not datos:
        return jsonify({'error': 'Datos inválidos'}), 400

    nombre_carpeta = datos.get('folder', 'referencias')
    urls = datos.get('urls', [])

    if not urls:
        return jsonify({'error': 'No hay URLs para procesar'}), 400

    job_id = str(uuid.uuid4())
    trabajos[job_id] = {
        'status': 'running',
        'total': len(urls),
        'done': 0,
        'progress': [],   # Lista de ítems mostrados en la UI
        'results': [],    # Metadata completa de cada URL (para generar APA)
        'folder_name': nombre_carpeta,
        'filename': None,
        'filepath': None,
        'references_count': 0,
        'error': None,
    }

    hilo = threading.Thread(
        target=_ejecutar_trabajo,
        args=(job_id, urls, nombre_carpeta),
        daemon=True,
    )
    hilo.start()

    return jsonify({'job_id': job_id})


@app.route('/poll/<job_id>')
def poll(job_id: str):
    """Devuelve el estado actual del trabajo de procesamiento."""
    trabajo = trabajos.get(job_id)
    if not trabajo:
        return jsonify({'error': 'Trabajo no encontrado'}), 404

    return jsonify({
        'status': trabajo['status'],
        'total': trabajo['total'],
        'done': trabajo['done'],
        'progress': trabajo['progress'],
        'references_count': trabajo.get('references_count', 0),
        'error': trabajo.get('error'),
    })


@app.route('/download/<job_id>')
def download(job_id: str):
    """Sirve el archivo .docx generado para descarga."""
    trabajo = trabajos.get(job_id)
    if not trabajo:
        return jsonify({'error': 'Trabajo no encontrado'}), 404
    if trabajo['status'] != 'done':
        return jsonify({'error': 'El trabajo aún no ha terminado'}), 400
    if not trabajo.get('filepath') or not os.path.exists(trabajo['filepath']):
        return jsonify({'error': 'Archivo no encontrado'}), 404

    return send_file(
        trabajo['filepath'],
        as_attachment=True,
        download_name=trabajo['filename'],
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    )


# ---------------------------------------------------------------------------
# Lógica de trabajo en segundo plano
# ---------------------------------------------------------------------------

def _sanitizar_nombre(nombre: str) -> str:
    """Convierte un nombre de carpeta en un nombre de archivo seguro."""
    nombre = re.sub(r'[^\w\s\-]', '', nombre, flags=re.UNICODE)
    nombre = re.sub(r'\s+', '_', nombre.strip())
    return nombre[:50] or 'referencias'


def _ejecutar_trabajo(job_id: str, urls: list[str], nombre_carpeta: str):
    """
    Función ejecutada en hilo separado.
    Raspa las URLs, formatea las citas APA y genera el .docx.
    """
    trabajo = trabajos[job_id]

    try:
        from scraper import scrape_urls
        from apa_formatter import formatear_apa, clave_orden
        from exporter import export_docx

        def _callback(url: str, metadata: dict, status: str):
            trabajo['done'] += 1
            trabajo['results'].append(metadata)
            trabajo['progress'].append({
                'url': url,
                'domain': metadata.get('domain', ''),
                'title': metadata.get('title', '') or '',
                'status': status,
            })

        scrape_urls(urls, _callback)

        # Formatear y ordenar referencias
        referencias = [formatear_apa(r) for r in trabajo['results']]
        referencias.sort(key=clave_orden)

        # Nombre del archivo de salida
        fecha_hoy = datetime.now().strftime('%Y%m%d')
        nombre_seguro = _sanitizar_nombre(nombre_carpeta)
        nombre_archivo = f"referencias_apa_{nombre_seguro}_{fecha_hoy}.docx"

        ruta = export_docx(referencias, nombre_archivo)

        trabajo['filename'] = nombre_archivo
        trabajo['filepath'] = ruta
        trabajo['references_count'] = len(referencias)
        trabajo['status'] = 'done'

    except Exception as e:
        trabajo['status'] = 'error'
        trabajo['error'] = str(e)


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    print('App corriendo en http://localhost:5001')
    app.run(host='0.0.0.0', port=5001, debug=False, threaded=True)
