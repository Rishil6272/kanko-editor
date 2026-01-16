# app.py
from fastapi import FastAPI
from pydantic import BaseModel
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import red
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from fastapi.responses import FileResponse
from io import BytesIO
import os

app = FastAPI(title="PDF Invitation Generator")

# Paths
BASE_DIR = os.path.dirname(__file__)
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATE_FILE = os.path.join(TEMPLATE_DIR, "template.pdf")
FONT_FILE = os.path.join(STATIC_DIR, "NotoSansGujarati-VariableFont_wdth,wght.ttf")  # you can replace with English font like Arial-Bold if needed

# Register font
pdfmetrics.registerFont(TTFont("CustomFont", FONT_FILE))

# Input model
class PDFData(BaseModel):
    name: str

@app.post("/generate_pdf")
def generate_pdf(data: PDFData):
    FIELD_NAME = "text_1xdsg"  # name of the PDF form field
    FIELD_VALUE = data.name
    FONT_SIZE = 20

    # Load PDF
    reader = PdfReader(TEMPLATE_FILE)
    writer = PdfWriter()
    
    # Find the field rectangle
    page_index = None
    field_rect = None

    for i, page in enumerate(reader.pages):
        annots = page.get("/Annots")
        if not annots:
            continue

        for annot in annots:
        # Dereference the annotation object
            obj = annot.get_object()

        # Dereference parent if exists
            parent = obj.get("/Parent")
            if parent:
                parent = parent.get_object()

        # Get the field name safely
            field_name = obj.get("/T")
            if not field_name and parent:
                field_name = parent.get("/T")

            if field_name == FIELD_NAME:
                field_rect = obj.get("/Rect")
                page_index = i
                break

        if field_rect:
            break

    if field_rect is None:
        raise Exception("❌ Field not found in template PDF")


    
    # Overlay PDF with text
    packet = BytesIO()
    can = canvas.Canvas(packet, pagesize=letter)

    x1, y1, x2, y2 = field_rect
    text_width = pdfmetrics.stringWidth(FIELD_VALUE, "CustomFont", FONT_SIZE)
    x = x1 + ((x2 - x1 - text_width) / 2) + 1  # small right shift for perfect centering
    y = y1 + (y2 - y1) / 2 - (FONT_SIZE / 3)

    can.setFont("CustomFont", FONT_SIZE)
    can.setFillColor(red)
    can.drawString(x, y, FIELD_VALUE)
    can.save()
    packet.seek(0)
    
    overlay = PdfReader(packet)

    # Merge overlay on the correct page
    for i, page in enumerate(reader.pages):
        if i == page_index:
            page.merge_page(overlay.pages[0])
        writer.add_page(page)
    
    # Output PDF
    output_file = os.path.join(BASE_DIR, f"{FIELD_VALUE}.pdf")
    with open(output_file, "wb") as f:
        writer.write(f)
    
    return FileResponse(output_file, filename=f"{FIELD_VALUE}.pdf")
