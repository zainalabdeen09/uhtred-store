from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from datetime import datetime
import io, os
from pypdf import PdfReader, PdfWriter
import arabic_reshaper
from bidi.algorithm import get_display

INVOICE_DIR = os.path.join(os.path.dirname(__file__), "invoices")
TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "template_invoice.pdf")
FONT_DIR = "C:\\Windows\\Fonts"

pdfmetrics.registerFont(TTFont('Arial', os.path.join(FONT_DIR, 'arial.ttf')))
pdfmetrics.registerFont(TTFont('ArialBD', os.path.join(FONT_DIR, 'arialbd.ttf')))

def ar(text):
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

def shorten_printing(printing):
    if not printing or printing == "سادة بدون طباعة":
        return "سادة"
    if "جهتين" in printing:
        return "وجهين"
    if "جهة" in printing:
        return "وجه"
    return printing

def generate_invoice(order_num, items, total, name="", phone="", address=""):
    os.makedirs(INVOICE_DIR, exist_ok=True)

    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)

    first = items[0] if items else {}

    cx = 367
    c.setFont("ArialBD", 12)

    if not name:
        name = first.get('name', '')
    if not phone:
        phone = first.get('phone', '')
    if not address:
        address = first.get('address', '')

    c.drawCentredString(cx, 687, ar(name))
    c.drawCentredString(cx, 664, ar(datetime.now().strftime('%Y-%m-%d %H:%M')))
    c.drawCentredString(cx, 641, ar(phone))
    c.drawCentredString(cx, 617, ar(address))
    c.drawCentredString(cx, 594, ar(str(order_num)))

    c.setFont("ArialBD", 10)

    col_centers = {
        8: 71,
        7: 104,
        6: 168,
        5: 246,
        4: 348,
        3: 460,
        2: 512,
        1: 533,
    }

    row_ys = [494, 460, 426, 393, 359, 325, 292, 258, 224, 192]

    for i, item in enumerate(items):
        if i >= 10:
            break
        ry = row_ys[i]
        sz = item.get("size", "---")
        if sz == "لا اعرف" and item.get("custom_size"):
            sz += f" ({item.get('custom_size', '')})"

        c.drawCentredString(col_centers[8], ry, ar(item.get('color', '')))
        c.drawCentredString(col_centers[7], ry, ar(sz))
        c.drawCentredString(col_centers[6], ry, ar(shorten_printing(item.get('printing', ''))))
        c.drawCentredString(col_centers[5], ry, ar(f"{item.get('line_total', 0):,} د.ع"))
        c.drawCentredString(col_centers[4], ry, ar(item.get('fabric_name', '')))
        c.drawCentredString(col_centers[3], ry, ar(f"{item.get('price', 0):,} د.ع"))
        c.drawCentredString(col_centers[2], ry, ar(str(item.get('quantity', 1))))

    c.setFont("ArialBD", 12)
    c.drawCentredString(100, 158, ar(f"{total:,} د.ع"))

    c.save()
    packet.seek(0)

    overlay = PdfReader(packet)
    template = PdfReader(TEMPLATE_PATH)
    output = PdfWriter()

    page = template.pages[0]
    page.merge_page(overlay.pages[0], over=True)
    output.add_page(page)

    filename = os.path.join(INVOICE_DIR, f"invoice_{order_num}.pdf")
    with open(filename, "wb") as f:
        output.write(f)

    return filename
