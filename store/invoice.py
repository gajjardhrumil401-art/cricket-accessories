"""Pure-Python A4 PDF Tax Invoice generator for PitchCraft orders."""

from decimal import Decimal


def _pdf_escape(text):
    clean = str(text).encode('latin-1', 'replace').decode('latin-1')
    return clean.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def build_order_invoice_pdf(order):
    """Generate a crisp A4 PDF Tax Invoice for a given Order instance."""
    commands = []

    def text(x, y, s, size=10, bold=False, color=(0.06, 0.09, 0.16)):
        font = '/F2' if bold else '/F1'
        r, g, b = color
        commands.append(f'{r:.3f} {g:.3f} {b:.3f} rg')
        commands.append(f'BT {font} {size} Tf {x} {y} Td ({_pdf_escape(s)}) Tj ET')

    def line(x1, y1, x2, y2, width=0.8, color=(0.82, 0.85, 0.89)):
        r, g, b = color
        commands.append(f'{width} w {r:.3f} {g:.3f} {b:.3f} RG {x1} {y1} m {x2} {y2} l S')

    def rect(x, y, w, h, color=(0.09, 0.64, 0.29)):
        r, g, b = color
        commands.append(f'{r:.3f} {g:.3f} {b:.3f} rg {x} {y} {w} {h} re f')

    # Header banner
    rect(0, 760, 595, 82, color=(0.04, 0.08, 0.13))
    text(44, 804, 'PITCHCRAFT CRICKET GEAR', size=18, bold=True, color=(1, 1, 1))
    text(44, 784, 'Willow, Leather & Precision | support@pitchcraft.in', size=9, color=(0.75, 0.82, 0.89))
    text(430, 802, 'TAX INVOICE', size=15, bold=True, color=(0.29, 0.87, 0.50))
    text(430, 784, f'Invoice #PC-{order.id:05d}', size=10, color=(0.9, 0.94, 0.98))

    # Order & Shipping Details
    text(44, 725, 'BILL TO / SHIP TO', size=9, bold=True, color=(0.39, 0.45, 0.55))
    text(44, 708, order.full_name, size=11, bold=True)
    text(44, 692, order.address[:65], size=9.5)
    text(44, 678, f'{order.city}, {order.postal_code}', size=9.5)
    text(44, 664, f'Email: {order.email} | Phone: {order.phone}', size=9.5)

    text(365, 725, 'ORDER SUMMARY', size=9, bold=True, color=(0.39, 0.45, 0.55))
    text(365, 708, f'Order ID: #{order.id}', size=10, bold=True)
    text(365, 692, f'Date: {order.created.strftime("%d %b %Y, %I:%M %p")}', size=9.5)
    text(365, 678, f'Status: {order.get_status_display()}', size=9.5)
    payment_method = order.payment.get_payment_method_display() if hasattr(order, 'payment') else 'N/A'
    text(365, 664, f'Payment: {payment_method}', size=9.5)

    line(44, 644, 551, 644, width=1.0)

    # Table Header
    rect(44, 616, 507, 22, color=(0.94, 0.96, 0.98))
    text(52, 623, 'ITEM', size=9, bold=True, color=(0.25, 0.32, 0.42))
    text(275, 623, 'SIZE', size=9, bold=True, color=(0.25, 0.32, 0.42))
    text(345, 623, 'QTY', size=9, bold=True, color=(0.25, 0.32, 0.42))
    text(405, 623, 'UNIT (INR)', size=9, bold=True, color=(0.25, 0.32, 0.42))
    text(485, 623, 'TOTAL (INR)', size=9, bold=True, color=(0.25, 0.32, 0.42))

    y = 594
    computed_subtotal = Decimal('0.00')
    for item in order.items.select_related('product').all():
        line_total = item.price * item.quantity
        computed_subtotal += line_total
        text(52, y, item.product.name[:34], size=9.5)
        text(275, y, item.selected_size or '-', size=9.5)
        text(350, y, str(item.quantity), size=9.5)
        text(405, y, f'{item.price:.2f}', size=9.5)
        text(485, y, f'{line_total:.2f}', size=9.5, bold=True)
        line(44, y - 8, 551, y - 8, width=0.5, color=(0.90, 0.92, 0.95))
        y -= 24
        if y < 180:
            break

    # Totals block
    subtotal = order.subtotal_amount if order.subtotal_amount else computed_subtotal
    discount = order.discount_amount or Decimal('0.00')
    shipping = order.shipping_amount or Decimal('0.00')
    tax = order.tax_amount or Decimal('0.00')

    y_tot = y - 14
    text(355, y_tot, 'Subtotal:', size=9.5, color=(0.35, 0.42, 0.52))
    text(475, y_tot, f'INR {subtotal:.2f}', size=9.5)
    y_tot -= 18

    if discount > 0:
        label = f'Discount ({order.promo_code}):' if order.promo_code else 'Discount:'
        text(355, y_tot, label, size=9.5, color=(0.09, 0.64, 0.29))
        text(475, y_tot, f'-INR {discount:.2f}', size=9.5, color=(0.09, 0.64, 0.29))
        y_tot -= 18

    text(355, y_tot, 'Shipping:', size=9.5, color=(0.35, 0.42, 0.52))
    text(475, y_tot, 'FREE' if shipping == 0 else f'INR {shipping:.2f}', size=9.5)
    y_tot -= 18

    text(355, y_tot, 'GST (12%):', size=9.5, color=(0.35, 0.42, 0.52))
    text(475, y_tot, f'INR {tax:.2f}', size=9.5)
    y_tot -= 12

    line(355, y_tot, 551, y_tot, width=1.0, color=(0.09, 0.64, 0.29))
    y_tot -= 18
    text(355, y_tot, 'GRAND TOTAL:', size=11, bold=True)
    text(475, y_tot, f'INR {order.total_amount:.2f}', size=11, bold=True, color=(0.09, 0.64, 0.29))

    # Footer
    line(44, 72, 551, 72, width=0.6)
    text(44, 54, 'Thank you for shopping with PitchCraft Cricket Gear! 30-day return policy applies.', size=8.5, color=(0.45, 0.52, 0.60))
    text(44, 40, 'This is a computer-generated GST invoice and does not require a physical signature.', size=8, color=(0.55, 0.60, 0.68))

    stream_bytes = ('\n'.join(commands)).encode('latin-1', 'replace')

    objects = [
        b'1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n',
        b'2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n',
        b'3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n',
        b'4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n',
        b'5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n',
        f'6 0 obj << /Length {len(stream_bytes)} >>\nstream\n'.encode('ascii') + stream_bytes + b'\nendstream\nendobj\n',
    ]

    pdf = bytearray(b'%PDF-1.4\n')
    offsets = []
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f'xref\n0 {len(objects) + 1}\n'.encode('ascii'))
    pdf.extend(b'0000000000 65535 f \n')
    for off in offsets:
        pdf.extend(f'{off:010d} 00000 n \n'.encode('ascii'))
    pdf.extend(f'trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n'.encode('ascii'))
    return bytes(pdf)
