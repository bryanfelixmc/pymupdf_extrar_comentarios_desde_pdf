import fitz  # PyMuPDF

# Ruta al PDF de entrada (ajusta según tu archivo)
pdf_path = r"C:\Users\bfmalpartidac\Documents\python\pymupdf_extrar_comentarios_desde_pdf\HUB-HBPO-CE-DW-OIP-11011_0B_PL Explanaciones.pdf"

# Abrir el documento
doc = fitz.open(pdf_path)

print("=== Listado de anotaciones encontradas ===\n")

for page_num in range(len(doc)):
    page = doc[page_num]
    annot = page.first_annot

    while annot:
        print(f"Página {page_num+1}")
        print("  Tipo:", annot.type)   # (código, nombre)
        print("  Info:", annot.info)   # diccionario con propiedades
        print("-" * 60)

        annot = annot.next

doc.close()
