import fitz  # PyMuPDF
import os
import re
import unicodedata

# ----------------- CONFIGURACIÓN (ajusta aquí) -----------------
PDF_PATH_0 = r"C:\Users\bfmalpartidac\OneDrive - Investigación y Control de Calidad, S.A\Incosa\01. HUBs\4. Pendientes\+D2\HBPO\HUB-HBPO-ME-CA-OIP-12011"
PDF_NAME = "HUB-HBPO-ME-CA-OIP-12011_0B_Memoria de Cálculo Cargas en Pórticos 220 kV.pdf"
PDF_PATH = os.path.join(PDF_PATH_0, PDF_NAME)
OUTPUT_FOLDER = os.path.join(PDF_PATH_0, "comentarios")

DPI = 100  # resolución de renderizado (px por pulgada)
# márgenes en PIXELES (serán convertidos a puntos PDF según el DPI)
MARGIN_LEFT_PX = 500
MARGIN_RIGHT_PX = 500
MARGIN_TOP_PX = 200
MARGIN_BOTTOM_PX = 200

# Filtro de comentarios (todo en lower() si case_insensitive=True)
SUBJECT_FILTER = "Llamada"
#SUBJECT_FILTER = ""
MATCH_MODE = "contains"  # opciones: "contains", "exact", "regex"
CASE_INSENSITIVE = True

# Formato de salida
OUTPUT_EXT = ".png"
# ---------------------------------------------------------------

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def slugify(text: str) -> str:
    """Genera un nombre de archivo seguro a partir de text."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    text = re.sub(r"[-\s]+", "-", text)
    return text[:80]  # limitar longitud

def matches_filter(annot_info: dict) -> bool:
    """Decide si la anotación coincide con el filtro SUBJECT_FILTER."""
    parts = []
    for k in ("subject", "title", "content"):
        v = annot_info.get(k)
        if v:
            parts.append(str(v))
    text = " ".join(parts)
    if CASE_INSENSITIVE:
        text_cmp = text.lower()
        pattern = SUBJECT_FILTER.lower()
    else:
        text_cmp = text
        pattern = SUBJECT_FILTER

    if MATCH_MODE == "contains":
        return pattern in text_cmp
    elif MATCH_MODE == "exact":
        # comparar palabra completa: separamos por espacios/puntuación
        words = re.findall(r"\w+", text_cmp)
        return pattern in words
    elif MATCH_MODE == "regex":
        flags = re.IGNORECASE if CASE_INSENSITIVE else 0
        try:
            return re.search(SUBJECT_FILTER, text_cmp, flags) is not None
        except re.error:
            # patrón inválido -> no match
            return False
    else:
        # modo desconocido -> no filtrar (o cambiar a True para exportar todo)
        return False

def px_to_points(px: float, dpi: float) -> float:
    """Convierte píxeles a puntos PDF (1 pulgada = 72 puntos)."""
    return px * 72.0 / dpi


doc = fitz.open(PDF_PATH)

# ---- PRIMER PASO: contar anotaciones que cumplen el filtro ----
total_matches = 0
for page_index in range(len(doc)):
    page = doc[page_index]
    annot = page.first_annot
    while annot:
        try:
            annot_info = annot.info or {}
        except Exception:
            annot_info = {}
        if matches_filter(annot_info):
            total_matches += 1
        annot = annot.next


export_count = 0
seq = total_matches              # <-- CONTADOR GLOBAL DE ORDEN
page_count = len(doc)

for page_index in range(page_count):
    page = doc[page_index]
    annot = page.first_annot
    while annot:
        try:
            annot_info = annot.info or {}
        except Exception:
            annot_info = {}

        if matches_filter(annot_info):
            # información para nombre de archivo
            subject = annot_info.get("subject") or ""
            content = annot_info.get("content") or ""
            title = annot_info.get("title") or ""
            unique_raw = f"p{page_index+1}_{subject or title or content or 'comentario'}"
            unique_id = slugify(unique_raw) or f"p{page_index+1}_annot"

            # rectángulo original en puntos PDF
            rect = annot.rect

            # convertir márgenes a puntos PDF (coherente con el DPI de renderizado)
            l_pts = px_to_points(MARGIN_LEFT_PX, DPI)
            r_pts = px_to_points(MARGIN_RIGHT_PX, DPI)
            t_pts = px_to_points(MARGIN_TOP_PX, DPI)
            b_pts = px_to_points(MARGIN_BOTTOM_PX, DPI)

            # ampliar rect con márgenes (y limitar al rect de la página)
            expanded = fitz.Rect(
                rect.x0 - l_pts,
                rect.y0 - t_pts,
                rect.x1 + r_pts,
                rect.y1 + b_pts,
            )
            # Asegurar que el clip esté dentro de la página
            expanded = expanded & page.rect

            # Renderizar y guardar
            try:
                pix = page.get_pixmap(clip=expanded, dpi=DPI)
                output_file = os.path.join(OUTPUT_FOLDER,
                                            f"{seq:03d}_{unique_id}{OUTPUT_EXT}"
                                            )

                # evitar sobreescribir si ya existe (opcional)
                counter = 1
                base, ext = os.path.splitext(output_file)
                while os.path.exists(output_file):
                    output_file = f"{base}_{counter}{ext}"
                    counter += 1

                pix.save(output_file)
                export_count += 1
                seq -= 1
                print(f"[OK] Página {page_index+1}: exportado -> {output_file}")
            except Exception as e:
                print(f"[ERROR] al renderizar anotación en página {page_index+1}: {e}")

        # siguiente anotación
        annot = annot.next

doc.close()
print(f"Exportados: {export_count} anotaciones que coinciden con '{SUBJECT_FILTER}' (modo={MATCH_MODE}).")
