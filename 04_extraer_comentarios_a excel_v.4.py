import fitz
import os
import shutil
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.utils import range_boundaries, get_column_letter
from openpyxl.cell.cell import MergedCell

# ---------------------------
# Extraer anotaciones (sin cambios)
# ---------------------------
def extraer_anotaciones(pdf_path):
    doc = fitz.open(pdf_path)
    vistos = set()
    salida = []

    for page_num, page in enumerate(doc, start=1):
        for annot in page.annots() or []:
            info = annot.info or {}
            content = (info.get("content") or "").strip()

            if not content:
                continue

            # Normalizar saltos
            content = content.replace("\r\n", "\n").replace("\r", "\n")

            # Evitar repetidos exactos
            if content in vistos:
                continue
            vistos.add(content)

            # Formato requerido
            linea = f"pagina {page_num} - {content}"

            salida.append(linea)
    print(salida)
    return salida

# ---------------------------
# Función auxiliar: capturar merges dentro de un bloque (relativos)
# ---------------------------
def obtener_merges_en_rango(ws, fila_ini, fila_fin):
    merges = []
    for merged_range in list(ws.merged_cells.ranges):
        min_col, min_row, max_col, max_row = range_boundaries(str(merged_range))
        # si cualquier parte de la merged está dentro del bloque, la consideramos
        if not (max_row < fila_ini or min_row > fila_fin):
            # guardamos offsets relativos al inicio del bloque
            merges.append((min_col, min_row - fila_ini, max_col, max_row - fila_ini))
    return merges

# ---------------------------
# Función principal: insertar filas (ctrl+"+") y pegar bloque
# ---------------------------
def genera_excel_comentarios_dessau(lista, excel_plantilla_path):
    # Para evitar bloqueo por OneDrive, trabajar sobre una copia temporal
    temp_copy = os.path.join(os.environ.get("TEMP", "."), "plantilla_temp.xlsx")
    shutil.copy(excel_plantilla_path, temp_copy)

    wb = load_workbook(temp_copy)
    ws = wb.active

    # Parámetros del bloque plantilla (ajusta si necesitas otro rango)
    fila_plantilla_ini = 9
    fila_plantilla_fin = 11
    bloque_altura = fila_plantilla_fin - fila_plantilla_ini + 1  # 3 filas

    # 1) Capturar datos de la plantilla (valores + estilos mínimos)
    max_col = ws.max_column
    plantilla_data = []
    for r in range(fila_plantilla_ini, fila_plantilla_fin + 1):
        fila = []
        for c in range(1, max_col + 1):
            cell = ws.cell(row=r, column=c)
            fila.append({
                "value": cell.value,
                "font": cell.font,
                "fill": cell.fill,
                "border": cell.border,
                "alignment": cell.alignment,
                "number_format": cell.number_format,
                "protection": cell.protection
            })
        plantilla_data.append(fila)

    # 2) Capturar merges relativos dentro del bloque
    merges_relativos = obtener_merges_en_rango(ws, fila_plantilla_ini, fila_plantilla_fin)

    # 3) Preparar archivo de salida con timestamp (en la misma carpeta que la plantilla)
    carpeta_salida = os.path.dirname(excel_plantilla_path)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    nombre_nuevo_excel = f"HCblank_{timestamp}.xlsx"
    excel_salida_path = os.path.join(carpeta_salida, nombre_nuevo_excel)

    # IMPORTANTE: Al insertar filas repetidamente, las posiciones siguientes se desplazan automáticamente.
    # Iteramos en orden ascendente para que cada insert sea correcto:
    for idx, comentario in enumerate(lista):
        # fila donde queremos insertar el nuevo bloque (igual que seleccionar fila_plantilla_ini y Ctrl+"+")
        fila_insercion = fila_plantilla_ini + idx * bloque_altura

        # Insertar filas en blanco (esto desplaza todo hacia abajo)
        ws.insert_rows(fila_insercion, amount=bloque_altura)

        # Pegar los datos de la plantilla en las filas nuevas
        for offset, row_data in enumerate(plantilla_data):
            destino_row = fila_insercion + offset
            for col_idx, celinfo in enumerate(row_data, start=1):
                dest_cell = ws.cell(row=destino_row, column=col_idx)
                dest_cell.value = celinfo["value"]

                # Copiar estilos (font, fill, border, alignment, number_format)
                # Nota: asignar objetos de estilo directamente comparte la referencia (aceptable para muchos casos)
                from copy import copy
                # Copiar los estilos creando nuevas instancias
                dest_cell.font = copy(celinfo["font"])
                dest_cell.fill = copy(celinfo["fill"])
                dest_cell.border = copy(celinfo["border"])
                dest_cell.alignment = copy(celinfo["alignment"])
                dest_cell.number_format = celinfo["number_format"]  # este sí es hashable
                dest_cell.protection = copy(celinfo["protection"])

        # Recrear merges en la nueva posición (usar offsets relativos)
        for (min_col, rel_min_row, max_col, rel_max_row) in merges_relativos:
            new_min_row = fila_insercion + rel_min_row
            new_max_row = fila_insercion + rel_max_row
            start_col_letter = get_column_letter(min_col)
            end_col_letter = get_column_letter(max_col)
            new_range = f"{start_col_letter}{new_min_row}:{end_col_letter}{new_max_row}"
            # Antes de mergear, asegurarnos de que no existan merges idénticas (evita excepciones)
            if new_range not in [str(m) for m in ws.merged_cells.ranges]:
                ws.merge_cells(new_range)

        # Finalmente, insertar el comentario en la columna E (5) en la primera fila del bloque
        ws.cell(row=fila_insercion, column=5, value=comentario)

    # Guardar el archivo final en la carpeta original
    wb.save(excel_salida_path)
    print(f"✔ Excel generado: {excel_salida_path}")

    # Eliminar copia temporal
    try:
        os.remove(temp_copy)
    except Exception:
        pass

    return excel_salida_path

# ---------------------------
# MAIN (ejecución)
# ---------------------------
if __name__ == "__main__":
    base_path = r"D:\OneDrive - Investigación y Control de Calidad, S.A\Alupar-TSA-ACI\005. Pendiente\TSA-LI1B-SESR00-0701"
    pdf_file = "TSA-LI1B-SESR00-0701-0A.pdf"
    pdf_path = os.path.join(base_path, pdf_file)

    excel_base = r"D:\OneDrive - Investigación y Control de Calidad, S.A\Alupar-TSA-ACI"
    excel_path = os.path.join(excel_base, "HCblank.xlsx")

    lista_comentarios = extraer_anotaciones(pdf_path)

    genera_excel_comentarios_dessau(lista_comentarios, excel_path)
