import sys
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def generate_pdf():
    import os
    pdf_filename = os.path.join(r"c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation", "Implementation Plan - Universal AI Loyalty Gateway (MCP).pdf")
    
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#64748b'),
        spaceAfter=10
    )

    h1_style = ParagraphStyle(
        'Heading1_Custom',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=colors.HexColor('#0f172a'),
        spaceBefore=10,
        spaceAfter=5
    )

    body_style = ParagraphStyle(
        'Body_Custom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#334155')
    )

    mono_style = ParagraphStyle(
        'Mono_Custom',
        parent=styles['Normal'],
        fontName='Courier-Bold',
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#0f172a')
    )

    mono_blue = ParagraphStyle(
        'Mono_Blue',
        parent=styles['Normal'],
        fontName='Courier-Bold',
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#0284c7')
    )

    story = []

    # Title & Header
    story.append(Paragraph("Universal Loyalty MCP Server — Implementation Plan", title_style))
    story.append(Paragraph("Model Context Protocol Gateway & 16 Production Tools (Oasis App360)", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e2e8f0'), spaceAfter=8))

    # 1. Executive Summary
    story.append(Paragraph("1. Executive Summary & Product Vision", h1_style))
    summary_text = (
        "<b>Universal Loyalty MCP Server</b> exposes standardized Model Context Protocol (MCP) tools "
        "for Oasis App360 CRM directly to AI agents (Claude Desktop, Cursor, OpenAI Agents, custom concierges). "
        "It provides 16 production loyalty tools (11 Read, 5 Secure Mutations) while physically isolating "
        "28 destructive administrative and POS back-office operations behind a security firewall."
    )
    story.append(Paragraph(summary_text, body_style))
    story.append(Spacer(1, 6))

    # 2. System Architecture
    story.append(Paragraph("2. System Architecture & Multi-Tier Topology", h1_style))
    arch_text = (
        "The architecture follows a pluggable model where the core MCP Engine interacts directly with Oasis CRM, "
        "while client-facing channels (WhatsApp Cloud API, Telegram Bot, WebChat) connect as pluggable sidecars. "
        "Security is enforced via session tokens and a 15-minute inactivity soft-lock."
    )
    story.append(Paragraph(arch_text, body_style))
    story.append(Spacer(1, 6))

    # 3. Used APIs & MCP Tools List (Section 3 right below Architecture)
    story.append(Paragraph("3. Used APIs & MCP Tools List (Whitelisted Customer Suite)", h1_style))
    story.append(Paragraph(
        "Summary list of customer-facing MCP tools mapped to whitelisted Oasis CRM endpoints:",
        body_style
    ))
    story.append(Spacer(1, 4))

    mcp_tools = [
        ("1", "browse_campaigns", "GET /client/campaign/search · GET /client/campaign/details/{id}", "Discovery"),
        ("2", "view_promotions", "GET /client/post/promo · GET /client/post/banner · GET /post/category/promo", "Discovery"),
        ("3", "get_tier_rules", "GET /client/tiers · GET /client/member/types", "Discovery"),
        ("4", "lookup_outlets", "GET /client/outlet", "Discovery"),
        ("5", "browse_faq_and_info", "GET /client/post/info · GET /client/post/category/info", "Discovery"),
        ("6", "register_member", "POST /client/register · POST /client/send/tac · POST /client/verify/tac", "Identity"),
        ("7", "get_member_card", "GET /client/details/user/{id} · GET /client/user/card/{id}", "Identity"),
        ("8", "update_member_profile", "POST /client/profile/update", "Identity"),
        ("9", "check_points_balance", "GET /client/details/user/{id}", "Points"),
        ("10", "get_point_history", "GET /client/user/point/{id}", "Points"),
        ("11", "get_transaction_history", "GET /client/user/transaction/{id}", "Ledger"),
        ("12", "list_available_vouchers", "GET /client/user/reward/{id} · GET /member/rewards/voucher", "Rewards"),
        ("13", "claim_reward_voucher", "POST /client/campaign/claim", "Rewards"),
        ("14", "get_voucher_barcode", "In-App Optical Barcode Token (Valid 15 mins)", "Counter Scan"),
        ("15", "get_stamp_card_progress", "GET /client/member/rewards/stamp", "Rewards"),
        ("16", "request_wallet_topup", "POST /client/topup", "Wallet")
    ]

    table_data = [
        [
            Paragraph("<b>#</b>", mono_style),
            Paragraph("<b>MCP Tool Name</b>", mono_style),
            Paragraph("<b>Underlying Oasis CRM API</b>", mono_style),
            Paragraph("<b>Category</b>", mono_style)
        ]
    ]

    for item in mcp_tools:
        table_data.append([
            Paragraph(item[0], mono_style),
            Paragraph(item[1], mono_blue),
            Paragraph(item[2], mono_style),
            Paragraph(item[3], body_style)
        ])

    mcp_table = Table(table_data, colWidths=[20, 140, 300, 80])
    mcp_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
    ]))
    story.append(mcp_table)
    story.append(Spacer(1, 8))

    # 4. Excluded CRM APIs List (Section 4)
    story.append(Paragraph("4. Excluded CRM APIs List (28 Endpoints — Security Firewall)", h1_style))
    story.append(Paragraph(
        "Endpoints physically excluded from customer AI chat to prevent unauthorized mutations and financial fraud:",
        body_style
    ))
    story.append(Spacer(1, 4))

    excluded_summary = [
        [
            Paragraph("<b>Group</b>", mono_style),
            Paragraph("<b>Excluded CRM Endpoints</b>", mono_style)
        ],
        [
            Paragraph("<b>Counter POS Hardware (3)</b>", body_style),
            Paragraph("<code>POST /client/spend</code>, <code>POST /client/void</code>, <code>POST /client/voucher/redeem</code>", mono_style)
        ],
        [
            Paragraph("<b>Administrative Mutations (6)</b>", body_style),
            Paragraph("<code>DELETE /client/delete/user/{id}</code>, <code>POST /client/user/adjust/tier/{id}</code>, <code>POST /client/user/add/card/{id}</code>, <code>POST /client/staff/login</code>, <code>GET /client/details/staff/{id}</code>, <code>POST /client/member/voucher/create</code>", mono_style)
        ],
        [
            Paragraph("<b>Bulk Marketing Blasts (3)</b>", body_style),
            Paragraph("<code>POST /client/message/sms</code>, <code>POST /client/message/email</code>, <code>POST /client/message/notification</code>", mono_style)
        ],
        [
            Paragraph("<b>Legacy, Internal CMS & Dropdowns (16)</b>", body_style),
            Paragraph("<code>POST /client/user/login</code>, <code>GET /client/transaction/view</code>, <code>GET /client/member</code>, <code>GET /client/member/voucher/view</code>, <code>GET /client/user/info/{id}</code>, <code>GET /client/form/details/{id}</code>, <code>GET /client/post/details/{id}</code>, <code>GET /client/post/category/info</code>, <code>GET /client/campaign/gift</code>, <code>GET /client/stamp/redeem</code>, <code>GET /client/search/user</code>, <code>GET /client/country</code>, <code>GET /client/state</code>, <code>GET /client/location</code>", mono_style)
        ]
    ]

    ex_table = Table(excluded_summary, colWidths=[150, 390])
    ex_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f8fafc')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
    ]))
    story.append(ex_table)
    story.append(Spacer(1, 8))

    # 5. 4-Phase Roadmap (Section 5)
    story.append(PageBreak())
    story.append(Paragraph("5. Implementation Roadmap (Core Engine & Extended Ecosystem)", h1_style))
    roadmap_data = [
        [
            Paragraph("<b>Phase</b>", mono_style),
            Paragraph("<b>Scope & Key MCP Engineering Tasks</b>", mono_style),
            Paragraph("<b>Status</b>", mono_style)
        ],
        [
            Paragraph("<b>Phase 1</b>", mono_style),
            Paragraph("<b>Read-Only MCP Tools Engine:</b> 11 whitelisted read tools (discovery, points, member profile, vouchers, transactions), response payload trimming (&lt;500ms latency), and live Oasis CRM integration.", body_style),
            Paragraph("<font color='#2563eb'><b>Scheduled</b></font>", body_style)
        ],
        [
            Paragraph("<b>Phase 2</b>", mono_style),
            Paragraph("<b>Secure Mutation MCP Tools:</b> 5 transactional tools (member registration, profile update, point claim, topup, 15-minute optical barcode generation) with 4-digit PIN security enforcement.", body_style),
            Paragraph("<font color='#2563eb'><b>Scheduled</b></font>", body_style)
        ],
        [
            Paragraph("<b>Phase 3</b>", mono_style),
            Paragraph("<b>MCP Protocol Compliance & Transports:</b> Dual transport engine (Server-Sent Events SSE & stdio), automated Anthropic/OpenAI tools/list schema generation, and per-caller API key rate limiting.", body_style),
            Paragraph("<font color='#d97706'><b>Scheduled</b></font>", body_style)
        ],
        [
            Paragraph("<b>Phase 4</b>", mono_style),
            Paragraph("<b>MCP Client Integration & Sandboxing:</b> Multi-client verification (Claude Desktop, Cursor IDE, OpenAI Agents SDK), latency optimization (&lt;300ms p95), and production Docker gateway deployment.", body_style),
            Paragraph("<font color='#2563eb'><b>Scheduled</b></font>", body_style)
        ],
        [
            Paragraph("<b>Phase 5</b>", mono_style),
            Paragraph("<b>Omni-Channel Client Adapters (Add-on):</b> Pluggable frontends for WhatsApp Cloud API (Meta interactive messages) and Telegram Concierge (in-app PIN pad MiniApp).", body_style),
            Paragraph("<font color='#6366f1'><b>Extension</b></font>", body_style)
        ],
        [
            Paragraph("<b>Phase 6</b>", mono_style),
            Paragraph("<b>Advanced AI Capabilities (Add-on):</b> Receipt photo Vision OCR tool (multimodal invoice extraction to points) and 30-day proactive points expiry retention worker.", body_style),
            Paragraph("<font color='#8b5cf6'><b>Extension</b></font>", body_style)
        ]
    ]

    road_table = Table(roadmap_data, colWidths=[60, 410, 70])
    road_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
    ]))
    story.append(road_table)

    # Build Document
    doc.build(story)
    print(f"Successfully generated PDF: {pdf_filename}")

if __name__ == '__main__':
    generate_pdf()
