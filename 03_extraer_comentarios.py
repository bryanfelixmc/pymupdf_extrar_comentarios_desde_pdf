import fitz  # PyMuPDF
import os
def extraer_anotaciones(pdf_path, txt_salida):
    doc = fitz.open(pdf_path)
    vistos = set()  # Para evitar repetidos
    #correlativo = 1
    salida = []

    for page_num, page in enumerate(doc, start=1):
        page_textos = []
        for annot in page.annots() or []:
            info = annot.info or {}
            content = (info.get("content") or "").strip()

            if not content:
                continue

            # Normalizar saltos de línea
            content = content.replace("\r\n", "\n").replace("\r", "\n")

            # Evitar repetidos exactos
            if content in vistos:
                continue
            vistos.add(content)

            # Armar línea con correlativo
            #linea = f"{correlativo:03d} .- {content}"
            linea="- "+content
            page_textos.append(linea)
            #correlativo += 1

        if page_textos:
            salida.append(f"Página {page_num}:")
            salida.extend(page_textos)

    # Guardar en archivo
    with open(txt_salida, "w", encoding="utf-8") as f:
        f.write("\n".join(salida))

    print(f"Archivo generado: {txt_salida}")


# === USO ===
# Reemplaza 'entrada.pdf' por el nombre de tu archivo PDF
# y 'salida.txt' por el archivo de salida deseado.
if __name__ == "__main__":
    # Ruta base
    base_path = r"C:\Users\bfmalpartidac\OneDrive - Investigación y Control de Calidad, S.A\Incosa\01. HUBs\4. Pendientes\+D2\MRCN\HUB-MRCN-ME-DW-OIP-61001"

    # Archivos
    pdf_file = "HUB-MRCN-ME-DW-OIP-61001_0B_Plano de Diagrama de cargas en porticos 220 kV.pdf"
    txt_file = "salida.txt"

    # Unir con os.path.join
    pdf_path = os.path.join(base_path, pdf_file)
    txt_salida = os.path.join(base_path, txt_file)

    extraer_anotaciones(pdf_path, txt_salida)
