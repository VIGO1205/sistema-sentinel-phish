from io import BytesIO
from xml.sax.saxutils import escape
from .analytics import dashboard, filtered_data
from .models import now
from .learning import outcome_key, OUTCOME_LABELS
from .scenarios import exercise_template, SCENARIOS, DECISION_LABELS


MIME = {'pdf': 'application/pdf', 'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}


def safe_cell(value):
    value = str(value)
    return "'" + value if value.startswith(('=', '+', '-', '@', '\t', '\r')) else value


def comparisons(data):
    return [('Escenarios', data['scenario_stats']), ('Niveles', data['level_stats']), ('Variantes', data['variant_stats'])]


def comparison_text(row):
    return f"{row['label']}: {row['delivered']} entregas; {row['correct']} aciertos; {row['missed']} no identificados; {row['false_positives']} falsas alarmas; {row['pending']} pendientes."


def render_report(db, format, kind, actor, filters):
    data = dashboard(db, **filters)
    campaigns, results = filtered_data(db, **filters)
    title = 'Informe gerencial' if kind == 'executive' else 'Informe operacional'
    subtitle = f'Sentinel | Generado {now():%d/%m/%Y %H:%M} UTC | Responsable: {actor}'
    headers = ['Área', 'Entregas', 'Clics', 'Reportes', '% clics', '% reportes']
    rows = [[d['name'], d['delivered'], d['clicks'], d['reports'], d['click_rate'], d['report_rate']] for d in data['departments']]
    summary = f"{data['executed_campaigns']} campañas ejecutadas; {data['participants']} participantes; {data['click_rate']}% de clics; {data['report_rate']}% de reportes."
    summary += f" Evaluación: {data['correct']} aciertos; {data['missed']} phishing no identificados; {data['false_positives']} falsas alarmas; {data['submissions']} intentos de envío; {data['pending']} sin decisión. Las tasas de clic y reporte excluyen controles legítimos."
    summary += f" Acciones: {data['approvals']} aprobaciones; {data['acknowledgements']} confirmaciones; {data['declines']} rechazos."
    recommendations = 'Priorizar prácticas de reconocimiento de remitentes en las áreas con mayor tasa de clics. Reforzar el reporte por canales internos y comparar próximos periodos con la misma cohorte.'
    if not data['delivered']:
        recommendations = 'No hay entregas registradas para los filtros seleccionados. Ejecutar una campaña autorizada antes de interpretar tasas.'
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.figure import Figure
    fig = Figure(figsize=(7, 2.7), layout='constrained')
    ax = fig.subplots()
    ax.barh([d['name'] for d in data['departments']], [d['click_rate'] for d in data['departments']], color='#2b7668')
    ax.set_xlabel('Tasa de clics (%)')
    ax.set_xlim(0, 100)
    ax.spines[['top', 'right']].set_visible(False)
    chart = BytesIO()
    fig.savefig(chart, format='png', dpi=140)
    chart.seek(0)
    out = BytesIO()
    filter_text = ', '.join(f'{k}: {v}' for k, v in filters.items() if v) or 'Todos los datos'
    if format == 'pdf':
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        styles = getSampleStyleSheet()
        elements = [Paragraph(escape(title), styles['Title']), Paragraph(escape(subtitle), styles['Normal']), Spacer(1, 14), Paragraph(escape(filter_text), styles['Normal']), Spacer(1, 14), Paragraph(escape(summary), styles['Normal']), Spacer(1, 14)]
        table = Table([headers] + rows, repeatRows=1, colWidths=[145, 56, 45, 56, 56, 65])
        table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#173f37')), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('FONTSIZE', (0, 0), (-1, -1), 9), ('BOTTOMPADDING', (0, 0), (-1, -1), 10), ('TOPPADDING', (0, 0), (-1, -1), 10), ('LINEBELOW', (0, 0), (-1, -1), .3, colors.lightgrey)]))
        elements += [table, Spacer(1, 18), Image(chart, width=460, height=177), Spacer(1, 16), Paragraph('Recomendaciones', styles['Heading2']), Paragraph(recommendations, styles['Normal'])]
        for heading, groups in comparisons(data):
            elements.append(Paragraph('Resultados por ' + heading.lower(), styles['Heading2']))
            for row in groups:
                elements.append(Paragraph(escape(comparison_text(row)), styles['Normal']))
        if kind == 'operational':
            elements += [Paragraph('Campañas', styles['Heading2'])]
            for c in data['campaigns']:
                elements.append(Paragraph(escape(f"{c['name']} · {c['status']} · {c['delivered']} entregas · {c['clicks']} clics"), styles['Normal']))
            elements.append(Paragraph('Eventos por participante', styles['Heading2']))
            event_rows = [[Paragraph(escape(v), styles['Normal']) for v in ['Participante / resultado', 'Área / intento de envío', 'Clic UTC', 'Reporte UTC']]]
            for r in results:
                event_rows.append([Paragraph(escape(str(v)), styles['Normal']) for v in [r.participant.name + ' · ' + OUTCOME_LABELS[outcome_key(r)] + ' · ' + SCENARIOS[exercise_template(r).scenario]['label'] + ' / ' + exercise_template(r).variant_key.upper(), r.participant.department.name + ' · Envío: ' + str(r.submitted_at or 'Sin intento'), r.clicked_at or 'Sin clic', r.reported_at or 'Sin reporte']])
            event_table = Table(event_rows, repeatRows=1, colWidths=[145, 115, 82, 82])
            event_table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),8),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#edf3ef')),('LINEBELOW',(0,0),(-1,-1),.3,colors.lightgrey)]))
            elements.append(event_table)
        SimpleDocTemplate(out, pagesize=A4, leftMargin=36, rightMargin=36).build(elements)
    elif format == 'docx':
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        doc = Document()
        for style_name in ('Title', 'Heading 1', 'Heading 2'):
            doc.styles[style_name].font.color.rgb = RGBColor(0, 0, 0)
        doc.styles['Normal'].font.size = Pt(10)
        doc.add_heading(title, 0)
        doc.add_paragraph(subtitle)
        doc.add_paragraph(filter_text)
        doc.add_paragraph(summary)
        table = doc.add_table(rows=1, cols=6)
        table.style = 'Light Shading Accent 1'
        for cell, label in zip(table.rows[0].cells, headers):
            cell.text = label
        for row in rows:
            for cell, value in zip(table.add_row().cells, row):
                cell.text = str(value)
        doc.add_picture(chart, width=Inches(6))
        doc.add_heading('Recomendaciones', 1)
        doc.add_paragraph(recommendations)
        for heading, groups in comparisons(data):
            doc.add_heading('Resultados por ' + heading.lower(), 1)
            for row in groups:
                doc.add_paragraph(comparison_text(row))
        if kind == 'operational':
            doc.add_heading('Eventos por participante', 1)
            for r in results:
                doc.add_paragraph(f'{r.participant.name} | Enviado: {r.sent_at or "Pendiente"} | Clic: {r.clicked_at or "Sin clic"} | Reporte: {r.reported_at or "Sin reporte"} | Intento de envío: {r.submitted_at or "Sin intento"} | Escenario: {SCENARIOS[exercise_template(r).scenario]["label"]} | Variante: {exercise_template(r).variant_key.upper()} | Nivel: {exercise_template(r).difficulty} | Decisión: {DECISION_LABELS.get(r.decision, "Sin decisión")} | Resultado: {OUTCOME_LABELS[outcome_key(r)]}')
        doc.save(out)
    else:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.chart import BarChart, Reference
        wb = Workbook()
        sheet = wb.active
        sheet.title = 'Resumen'
        sheet.append([title])
        sheet.append([safe_cell(subtitle)])
        sheet.append([safe_cell(filter_text)])
        sheet.append([summary])
        sheet.append(headers)
        for row in rows:
            sheet.append([safe_cell(x) if isinstance(x, str) else x for x in row])
        for cell in sheet[5]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='173F37')
        for col in 'ABCDEF':
            sheet.column_dimensions[col].width = 24 if col == 'A' else 15
        sheet.freeze_panes = 'B6'
        sheet.auto_filter.ref = f'A5:F{5+len(rows)}'
        if rows:
            chart_x = BarChart()
            chart_x.title = 'Tasa de clics por área'
            chart_x.add_data(Reference(sheet, min_col=5, min_row=5, max_row=5+len(rows)), titles_from_data=True)
            chart_x.set_categories(Reference(sheet, min_col=1, min_row=6, max_row=5+len(rows)))
            sheet.add_chart(chart_x, f'A{9+len(rows)}')
        sheet2 = wb.create_sheet('Campañas')
        sheet2.append(['Campaña', 'Estado', 'Entregas', 'Clics', 'Reportes'])
        for c in data['campaigns']:
            sheet2.append([safe_cell(c['name']), c['status'], c['delivered'], c['clicks'], c['reports']])
        sheet2.column_dimensions['A'].width = 60
        for heading, groups in comparisons(data):
            group_sheet = wb.create_sheet(heading)
            group_sheet.append(['Nombre', 'Entregas', 'Phishing', 'Controles', 'Aciertos', 'No identificados', 'Falsas alarmas', 'Pendientes', 'Intentos de envío', 'Aprobaciones', 'Confirmaciones', 'Rechazos'])
            for row in groups:
                group_sheet.append([safe_cell(row['label']), *[row[key] for key in ('delivered', 'phishing_delivered', 'control_delivered', 'correct', 'missed', 'false_positives', 'pending', 'submissions', 'approvals', 'acknowledgements', 'declines')]])
            group_sheet.column_dimensions['A'].width = 60
            group_sheet.freeze_panes = 'B2'
        if kind == 'operational':
            sheet3 = wb.create_sheet('Resultados')
            sheet3.append(['Participante', 'Área', 'Enviado UTC', 'Clic UTC', 'Reporte UTC', 'Intento de envío UTC', 'Tipo de mensaje', 'Primera decisión', 'Escenario', 'Variante', 'Nivel', 'ID de plantilla', 'Aprobación UTC', 'Confirmación UTC', 'Rechazo UTC', 'Experiencia repetida', 'Resultado'])
            for r in results:
                t = exercise_template(r)
                sheet3.append([safe_cell(r.participant.name), safe_cell(r.participant.department.name), r.sent_at, r.clicked_at, r.reported_at, r.submitted_at, t.message_type, r.decision or '', SCENARIOS[t.scenario]['label'], t.variant_key, t.difficulty, t.id, r.approved_at, r.acknowledged_at, r.declined_at, r.repeated_experience, OUTCOME_LABELS[outcome_key(r)]])
            for col in 'ABCDEFGHIJKLMNOPQ':
                sheet3.column_dimensions[col].width = 28
        wb.save(out)
    return out.getvalue()
