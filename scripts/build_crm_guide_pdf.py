import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#718096"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 755, "Universal AI Loyalty Gateway (MCP) - Integration & Architecture Guide")
            self.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.setLineWidth(0.5)
            self.line(54, 748, 558, 748)
            
        # Footer
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, page_str)
        self.drawString(54, 36, "CONFIDENTIAL & PROPRIETARY — ADVANCED AGENTIC ARCHITECTURE")
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.5)
        self.line(54, 48, 558, 48)
        self.restoreState()

def build_pdf():
    pdf_path = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation\Universal_CRM_Integration_Guide.pdf"
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=colors.HexColor("#1A365D"),
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#4A5568"),
        spaceAfter=15
    )
    
    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#2B6CB0"),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'Heading2_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#2D3748"),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'Body_Custom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#2D3748"),
        spaceAfter=6
    )
    
    code_style = ParagraphStyle(
        'Code_Custom',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor("#1A202C")
    )
    
    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#2D3748")
    )
    
    table_hdr = ParagraphStyle(
        'TableHdr',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#FFFFFF")
    )

    story = []

    # Title & Metadata
    story.append(Paragraph("Universal AI Loyalty Gateway (MCP)", title_style))
    story.append(Paragraph("<b>CRM Integration, Switching & Custom MCP Tool Development Guide</b><br/>Production Specification • Version 2.0.0", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2B6CB0"), spaceAfter=12))

    # Section 1: Overview
    story.append(Paragraph("1. Architecture & Design Principles", h1_style))
    story.append(Paragraph(
        "The Universal AI Loyalty Gateway acts as an enterprise Model Context Protocol (MCP) abstraction layer between conversational AI agents (WhatsApp, n8n, Claude) and underlying CRM systems (Oasis App360, Salesforce, HubSpot, StoreHub). By decoupling tool definitions from API endpoints, <b>CRM migrations require zero changes to the AI agent prompts or n8n workflow nodes.</b>",
        body_style
    ))
    
    # Section 2: Implementing a New CRM
    story.append(Paragraph("2. How to Implement a New CRM (Zero Python Changes)", h1_style))
    story.append(Paragraph(
        "Connecting a new loyalty provider is 100% declarative via YAML profiles stored in <code>config/crm/</code>.",
        body_style
    ))
    story.append(Paragraph("<b>Step 1: Duplicate Template:</b> Copy <code>config/crm/template.yaml</code> to <code>config/crm/&lt;new_crm&gt;.yaml</code>.", body_style))
    story.append(Paragraph("<b>Step 2: Configure Authentication:</b> Specify authentication type ('bearer', 'header', 'query_param', or 'basic') and the environment variable key:", body_style))
    
    auth_code = """auth:<br/>
  type: "bearer"<br/>
  token_env: "SALESFORCE_API_KEY"<br/>
  header_name: "Authorization"<br/>
  token_prefix: "Bearer \""""
    
    t_auth = Table([[Paragraph(auth_code, code_style)]], colWidths=[500])
    t_auth.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F7FAFC")),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_auth)
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Step 3: Map the Standard 19 Endpoints:</b> Map endpoint paths and target response keys:", body_style))
    
    endp_code = """endpoints:<br/>
  search_user:<br/>
    path: "/customers/search"<br/>
    method: "GET"<br/>
    response_mapping:<br/>
      users: "data.records | customers"<br/>
  member_profile:<br/>
    path: "/customers/{user_id}/profile"<br/>
    method: "GET"<br/>
    response_mapping:<br/>
      fullname: "first_name + ' ' + last_name | name"<br/>
      point_balance: "loyalty.points | balance"<br/>
      balance: "wallet.stored_cash | balance\""""
      
    t_endp = Table([[Paragraph(endp_code, code_style)]], colWidths=[500])
    t_endp.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F7FAFC")),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_endp)
    story.append(Spacer(1, 8))

    # Section 3: Switching CRMs
    story.append(Paragraph("3. How to Switch CRMs (Single & Multi-Tenant)", h1_style))
    story.append(Paragraph("<b>A. Global Server Switch (.env):</b> Change <code>ACTIVE_CRM_PROFILE=salesforce</code> in your <code>.env</code> file and restart Uvicorn. The entire gateway immediately routes all queries to Salesforce.", body_style))
    story.append(Paragraph("<b>B. Per-Request Multi-Tenancy (Header-Driven):</b> Pass <code>X-Tenant-ID: salesforce</code> in HTTP requests to switch CRMs dynamically on a per-brand or per-request basis with zero server restarts.", body_style))

    # Section 4: Adding New MCP Tools
    story.append(Paragraph("4. How to Add New MCP Tools (Domain Decoupled)", h1_style))
    story.append(Paragraph("Every MCP capability lives in an isolated module inside <code>app/mcp/domains/</code>.", body_style))
    story.append(Paragraph("<b>Step 1: Create Domain Module (e.g. <code>app/mcp/domains/reservation.py</code>):</b>", body_style))
    
    tool_code = """SCHEMA = {<br/>
    "name": "book_table_reservation",<br/>
    "description": "Book a table reservation for a member at an outlet.",<br/>
    "inputSchema": { "type": "object", "properties": { "user_id": {"type": "string"}, "pax": {"type": "integer"} }, "required": ["user_id", "pax"] }<br/>
}<br/>
async def execute(user_id: str, pax: int, **kwargs):<br/>
    actual_uid = await resolve_user_id(user_id)<br/>
    driver = tenant_manager.get_driver()<br/>
    return await driver.call_and_map("create_reservation", json_body={"user_id": actual_uid, "pax": pax})"""
    
    t_tool = Table([[Paragraph(tool_code, code_style)]], colWidths=[500])
    t_tool.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F7FAFC")),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_tool)
    story.append(Spacer(1, 6))
    
    story.append(Paragraph("<b>Step 2: Register in <code>app/mcp/registry.py</code>:</b> Import your schema and function, then append them to <code>CONSOLIDATED_TOOL_SCHEMAS</code> and <code>CONSOLIDATED_EXECUTORS</code>.", body_style))
    story.append(Paragraph("<b>Step 3: Enable in AI Agent:</b> Mention the new tool name in the n8n agent system prompt. The agent will begin invoking it automatically.", body_style))

    # Section 5: Parser Table
    story.append(Paragraph("5. Universal Mapping Syntax Reference", h1_style))
    table_data = [
        [Paragraph("Feature", table_hdr), Paragraph("YAML Example", table_hdr), Paragraph("Description", table_hdr)],
        [Paragraph("Dot Notation", table_cell), Paragraph("<code>data.wallet.points</code>", code_style), Paragraph("Traverses nested JSON response dictionaries.", table_cell)],
        [Paragraph("Pipe Fallback", table_cell), Paragraph("<code>fullname | name | title</code>", code_style), Paragraph("Tries keys sequentially until a non-empty value is found.", table_cell)],
        [Paragraph("Concatenation", table_cell), Paragraph("<code>first_name + ' ' + last_name</code>", code_style), Paragraph("Combines multiple fields into a single string.", table_cell)],
        [Paragraph("Wildcard Array", table_cell), Paragraph("<code>records.*.voucher_code</code>", code_style), Paragraph("Extracts properties from all items inside a list.", table_cell)],
    ]
    t_syntax = Table(table_data, colWidths=[100, 150, 250])
    t_syntax.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2B6CB0")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor("#FFFFFF"), colors.HexColor("#F7FAFC")]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_syntax)

    doc.build(story, canvasmaker=NumberedCanvas)
    print("Generated PDF successfully:", pdf_path)

if __name__ == "__main__":
    build_pdf()
