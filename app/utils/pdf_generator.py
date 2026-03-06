"""
Geração de PDFs com ReportLab:
- Canhoto de entrada (2 vias: loja + cliente)
- Certificado de garantia
"""
from datetime import datetime, timezone
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY


def _base_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle('TitleBig',    fontName='Helvetica-Bold', fontSize=14, alignment=TA_CENTER))
    styles.add(ParagraphStyle('SubTitle',    fontName='Helvetica-Bold', fontSize=11, alignment=TA_CENTER))
    styles.add(ParagraphStyle('BodySmall',   fontName='Helvetica',       fontSize=8,  spaceAfter=2))
    styles.add(ParagraphStyle('BodyCenter',  fontName='Helvetica',       fontSize=9,  alignment=TA_CENTER))
    styles.add(ParagraphStyle('Bold9',       fontName='Helvetica-Bold',  fontSize=9))
    styles.add(ParagraphStyle('Legal',       fontName='Helvetica',       fontSize=7,  leading=9, alignment=TA_JUSTIFY))
    styles.add(ParagraphStyle('OsNumber',    fontName='Helvetica-Bold',  fontSize=18, alignment=TA_CENTER, textColor=colors.HexColor('#1a73e8')))
    return styles


def _field(label: str, value: str, styles) -> Table:
    """Renderiza um campo label: valor em tabela simples."""
    data = [[Paragraph(f'<b>{label}:</b>', styles['BodySmall']),
             Paragraph(str(value or '—'), styles['BodySmall'])]]
    t = Table(data, colWidths=[3.5*cm, None])
    t.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP')]))
    return t


def _stub_content(os, store_info: dict, copy_label: str, styles) -> list:
    """Gera o conteúdo de uma via do canhoto."""
    elements = []

    # Cabeçalho
    elements.append(Paragraph(store_info['name'], styles['TitleBig']))
    elements.append(Paragraph(f"{store_info['address']} | {store_info['phone']} | CNPJ: {store_info['cnpj']}", styles['BodyCenter']))
    elements.append(Spacer(1, 3*mm))
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#1a73e8')))
    elements.append(Spacer(1, 2*mm))

    # Título + número da OS
    elements.append(Paragraph(f'ORDEM DE SERVIÇO — {copy_label}', styles['SubTitle']))
    elements.append(Paragraph(os.os_number, styles['OsNumber']))
    elements.append(Paragraph(f'Data de entrada: {os.created_at.strftime("%d/%m/%Y %H:%M")}', styles['BodyCenter']))
    elements.append(Spacer(1, 3*mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    elements.append(Spacer(1, 2*mm))

    # Dados do cliente
    elements.append(Paragraph('DADOS DO CLIENTE', styles['Bold9']))
    elements.append(Spacer(1, 1*mm))
    client_data = [
        ['Nome:', os.client_name or '—',         'Telefone:', os.client_phone or '—'],
        ['CPF:',  os.client_cpf or '—',          'E-mail:',   os.client_email or '—'],
    ]
    ct = Table(client_data, colWidths=[2.5*cm, 6.5*cm, 2.5*cm, 6.5*cm])
    ct.setStyle(TableStyle([
        ('FONTNAME',  (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE',  (0,0), (-1,-1), 8),
        ('FONTNAME',  (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (2,0), (2,-1), 'Helvetica-Bold'),
        ('VALIGN',    (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    elements.append(ct)
    elements.append(Spacer(1, 3*mm))

    # Dados do aparelho
    elements.append(Paragraph('DADOS DO APARELHO', styles['Bold9']))
    elements.append(Spacer(1, 1*mm))
    device_data = [
        ['Marca/Modelo:', f"{os.device_brand or ''} {os.device_model}".strip(),
         'Cor:', os.device_color or '—'],
        ['IMEI:', os.device_imei or '—',
         'Senha:', os.device_password or '(não informada)'],
    ]
    dt = Table(device_data, colWidths=[2.8*cm, 6.2*cm, 1.8*cm, 7.2*cm])
    dt.setStyle(TableStyle([
        ('FONTNAME',  (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE',  (0,0), (-1,-1), 8),
        ('FONTNAME',  (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (2,0), (2,-1), 'Helvetica-Bold'),
        ('VALIGN',    (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    elements.append(dt)
    elements.append(Spacer(1, 3*mm))

    # Descrição do problema
    elements.append(Paragraph('DESCRIÇÃO DO PROBLEMA', styles['Bold9']))
    elements.append(Spacer(1, 1*mm))
    elements.append(Paragraph(os.issue_description or '—', styles['BodySmall']))
    elements.append(Spacer(1, 3*mm))

    # Orçamento (se preenchido)
    if os.budget:
        elements.append(Paragraph(f'Orçamento estimado: <b>R$ {os.budget:.2f}</b>', styles['BodySmall']))
        elements.append(Spacer(1, 2*mm))

    # Termo de segurança
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    elements.append(Spacer(1, 2*mm))
    elements.append(Paragraph('TERMO DE RESPONSABILIDADE', styles['Bold9']))
    elements.append(Spacer(1, 1*mm))
    termo = (
        "O cliente declara que o equipamento descrito acima foi entregue voluntariamente para avaliação e/ou reparo. "
        f"{store_info['name']} não se responsabiliza por dados pessoais, fotos, vídeos ou arquivos armazenados no dispositivo. "
        "Recomenda-se a realização de backup antes da entrega. "
        "Equipamentos não retirados no prazo de 90 (noventa) dias após o aviso de conclusão ou orçamento não aprovado "
        "poderão ser descartados conforme legislação vigente. "
        "O orçamento apresentado é uma estimativa e pode sofrer alterações mediante justificativa técnica. "
        "O prazo de garantia é de acordo com o serviço executado, conforme indicado na nota de saída."
    )
    elements.append(Paragraph(termo, styles['Legal']))
    elements.append(Spacer(1, 8*mm))

    # Área de assinatura
    sig_data = [
        ['_'*35, '', '_'*35],
        [Paragraph('Assinatura do Cliente', styles['BodyCenter']),
         '',
         Paragraph(f'Responsável — {store_info["name"]}', styles['BodyCenter'])],
    ]
    st = Table(sig_data, colWidths=[8*cm, 2*cm, 8*cm])
    st.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER')]))
    elements.append(st)

    return elements


def generate_receipt_pdf(os, store_info: dict) -> BytesIO:
    """
    Gera PDF com 2 vias do canhoto (loja + cliente) na mesma página A4.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.5*cm, rightMargin=1.5*cm,
        topMargin=1*cm, bottomMargin=1*cm,
    )
    styles = _base_styles()
    elements = []

    # Via da loja
    elements += _stub_content(os, store_info, 'VIA DA LOJA', styles)
    elements.append(Spacer(1, 5*mm))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.black, dash=(4, 4)))
    elements.append(Paragraph('✂  RECORTE AQUI', styles['BodyCenter']))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.black, dash=(4, 4)))
    elements.append(Spacer(1, 3*mm))

    # Via do cliente
    elements += _stub_content(os, store_info, 'VIA DO CLIENTE', styles)

    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_warranty_pdf(os, store_info: dict) -> BytesIO:
    """
    Gera o certificado de garantia com dados do reparo.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=1.5*cm, bottomMargin=1.5*cm,
    )
    styles = _base_styles()
    elements = []

    # Cabeçalho
    elements.append(Paragraph(store_info['name'], styles['TitleBig']))
    elements.append(Paragraph(
        f"{store_info['address']} | {store_info['phone']} | CNPJ: {store_info['cnpj']}",
        styles['BodyCenter']
    ))
    elements.append(Spacer(1, 3*mm))
    elements.append(HRFlowable(width="100%", thickness=3, color=colors.HexColor('#1a73e8')))
    elements.append(Spacer(1, 4*mm))
    elements.append(Paragraph('CERTIFICADO DE GARANTIA', styles['TitleBig']))
    elements.append(Spacer(1, 2*mm))

    # Box com OS e data
    box_data = [[
        Paragraph(f'OS: <b>{os.os_number}</b>', styles['Bold9']),
        Paragraph(f'Data de saída: <b>{datetime.now(timezone.utc).strftime("%d/%m/%Y")}</b>', styles['Bold9']),
        Paragraph(f'Garantia: <b>{os.warranty_days} dias</b>', styles['Bold9']),
    ]]
    box = Table(box_data, colWidths=[6*cm, 6*cm, 6*cm])
    box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0f4ff')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#1a73e8')),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(box)
    elements.append(Spacer(1, 5*mm))

    # Dados do cliente
    elements.append(Paragraph('DADOS DO CLIENTE', styles['Bold9']))
    elements.append(Spacer(1, 2*mm))
    rows = [
        ['Nome', os.client_name or '—', 'Telefone', os.client_phone or '—'],
        ['CPF',  os.client_cpf or '—',  'E-mail',   os.client_email or '—'],
    ]
    ct = Table(rows, colWidths=[2.5*cm, 7*cm, 2.5*cm, 6*cm])
    ct.setStyle(TableStyle([
        ('FONTNAME',  (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (2,0), (2,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (1,0), (1,-1), 'Helvetica'),
        ('FONTNAME',  (3,0), (3,-1), 'Helvetica'),
        ('FONTSIZE',  (0,0), (-1,-1), 9),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LINEBELOW', (0,-1), (-1,-1), 0.5, colors.grey),
    ]))
    elements.append(ct)
    elements.append(Spacer(1, 5*mm))

    # Dados do aparelho
    elements.append(Paragraph('APARELHO', styles['Bold9']))
    elements.append(Spacer(1, 2*mm))
    dev_rows = [
        ['Marca/Modelo', f"{os.device_brand or ''} {os.device_model}".strip(),
         'Cor', os.device_color or '—'],
        ['IMEI', os.device_imei or '—', '', ''],
    ]
    dt = Table(dev_rows, colWidths=[2.8*cm, 6.7*cm, 2*cm, 6.5*cm])
    dt.setStyle(TableStyle([
        ('FONTNAME',  (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',  (2,0), (2,-1), 'Helvetica-Bold'),
        ('FONTSIZE',  (0,0), (-1,-1), 9),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    elements.append(dt)
    elements.append(Spacer(1, 5*mm))

    # Serviços realizados
    elements.append(Paragraph('SERVIÇOS REALIZADOS', styles['Bold9']))
    elements.append(Spacer(1, 2*mm))
    elements.append(Paragraph(os.technician_notes or os.issue_description or '—', styles['BodySmall']))
    elements.append(Spacer(1, 3*mm))

    # Valor final
    if os.final_price:
        elements.append(Paragraph(f'Valor total cobrado: <b>R$ {os.final_price:.2f}</b>', styles['Bold9']))
        elements.append(Spacer(1, 5*mm))

    # Termos da garantia
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    elements.append(Spacer(1, 3*mm))
    elements.append(Paragraph('TERMOS DE GARANTIA', styles['Bold9']))
    elements.append(Spacer(1, 2*mm))

    warranty_text = (
        f"Este certificado garante o serviço executado pelo prazo de <b>{os.warranty_days} dias</b> "
        "a partir da data de entrega descrita acima, contra defeitos de mão de obra e/ou peças fornecidas. "
        "A garantia NÃO cobre: danos causados por mau uso, quedas, umidade/líquidos após a entrega, "
        "tentativa de reparo por terceiros, vírus ou danos de software não relacionados ao serviço prestado. "
        "Para acionar a garantia, apresente este documento junto com documento de identidade. "
        f"Dúvidas: {store_info['phone']}."
    )
    elements.append(Paragraph(warranty_text, styles['Legal']))
    elements.append(Spacer(1, 10*mm))

    # Assinaturas
    sig_data = [
        ['_'*35, '', '_'*35],
        [Paragraph('Assinatura do Cliente', styles['BodyCenter']),
         '',
         Paragraph(f'Técnico Responsável — {store_info["name"]}', styles['BodyCenter'])],
    ]
    st = Table(sig_data, colWidths=[8*cm, 2*cm, 8*cm])
    st.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER')]))
    elements.append(st)

    doc.build(elements)
    buffer.seek(0)
    return buffer
