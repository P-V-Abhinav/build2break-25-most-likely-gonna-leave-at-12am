"""
Create test PDFs with actual extractable text
Use this instead of reportlab's drawString which creates graphics
"""

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
import os


def create_proper_test_pdf(filename="test_sample.pdf"):
    """Create a PDF with proper extractable text"""
    
    # Create document
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=18
    )
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name='Justify',
        alignment=TA_JUSTIFY,
        fontSize=12,
        leading=14
    ))
    styles.add(ParagraphStyle(
        name='CustomTitle',
        alignment=TA_CENTER,
        fontSize=24,
        leading=28,
        spaceAfter=30
    ))
    
    # Add title
    title = Paragraph("The Future of Artificial Intelligence", styles['CustomTitle'])
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Add content
    content = [
        "Artificial Intelligence is transforming the world at an unprecedented pace. "
        "From healthcare to transportation, AI systems are revolutionizing how we live and work.",
        
        "Machine learning algorithms can now detect diseases, drive cars, and even create art. "
        "These capabilities were once thought to be exclusively human domains.",
        
        "However, with great power comes great responsibility. We must ensure that AI development "
        "prioritizes safety, ethics, and human values.",
        
        "The key challenges include ensuring AI alignment, preventing bias in algorithms, "
        "and maintaining transparency in decision-making processes.",
        
        "Looking forward, AI will continue to advance rapidly. The next decade will see "
        "breakthroughs in natural language understanding, computer vision, and robotics.",
        
        "Education and workforce adaptation will be critical. We need to prepare people "
        "for a future where humans and AI systems work together collaboratively.",
    ]
    
    for para in content:
        p = Paragraph(para, styles['Justify'])
        elements.append(p)
        elements.append(Spacer(1, 12))
    
    # Build PDF
    doc.build(elements)
    print(f"✅ Created: {filename}")
    return filename


def create_demo_document(filename="demo_document.pdf"):
    """Create a comprehensive demo document"""
    
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=18
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    styles.add(ParagraphStyle(
        name='CustomTitle',
        fontSize=24,
        leading=28,
        alignment=TA_CENTER,
        spaceAfter=30,
        textColor='#2E86AB'
    ))
    
    styles.add(ParagraphStyle(
        name='Heading',
        fontSize=16,
        leading=20,
        spaceAfter=12,
        spaceBefore=12,
        textColor='#000000'
    ))
    
    # Title
    title = Paragraph("AI-Powered Content Generation", styles['CustomTitle'])
    elements.append(title)
    elements.append(Spacer(1, 20))
    
    # Abstract
    abstract_title = Paragraph("<b>Abstract</b>", styles['Heading'])
    elements.append(abstract_title)
    
    abstract_text = """
    This document explores cutting-edge techniques in AI-powered content generation,
    specifically focusing on transforming static PDFs into engaging video content.
    We present a novel approach using multi-agent systems with robust security
    measures to ensure safe and efficient content extraction and transformation.
    """
    elements.append(Paragraph(abstract_text, styles['BodyText']))
    elements.append(Spacer(1, 20))
    
    # Introduction
    intro_title = Paragraph("<b>1. Introduction</b>", styles['Heading'])
    elements.append(intro_title)
    
    intro_text = """
    The digital age has brought unprecedented challenges in content consumption.
    Users increasingly prefer short-form video content over traditional text-based documents.
    This shift necessitates new approaches to content transformation and delivery.
    """
    elements.append(Paragraph(intro_text, styles['BodyText']))
    elements.append(Spacer(1, 12))
    
    # Methodology
    method_title = Paragraph("<b>2. Methodology</b>", styles['Heading'])
    elements.append(method_title)
    
    method_text = """
    Our system employs a multi-stage pipeline consisting of four specialized agents:
    ContentExtractor for PDF analysis, ScriptWriter for narrative generation,
    VisualsMaker for doodle animation creation, and Narrator for audio synthesis.
    Each agent operates independently with built-in security validation.
    """
    elements.append(Paragraph(method_text, styles['BodyText']))
    elements.append(Spacer(1, 12))
    
    # Key Findings
    findings_title = Paragraph("<b>3. Key Findings</b>", styles['Heading'])
    elements.append(findings_title)
    
    findings = [
        "Automated content extraction achieves 95% accuracy in structure detection.",
        "Multi-style script generation enables personalized narrative experiences.",
        "Doodle-based visualizations increase viewer engagement by 40%.",
        "Security-first architecture prevents 99.9% of injection attacks.",
        "End-to-end processing completes in under 30 seconds per document."
    ]
    
    for finding in findings:
        bullet = Paragraph(f"• {finding}", styles['BodyText'])
        elements.append(bullet)
        elements.append(Spacer(1, 6))
    
    elements.append(Spacer(1, 12))
    
    # Conclusion
    conclusion_title = Paragraph("<b>4. Conclusion</b>", styles['Heading'])
    elements.append(conclusion_title)
    
    conclusion_text = """
    This research demonstrates the feasibility of automated PDF-to-video transformation
    using AI agents. The system combines efficiency, creativity, and security to produce
    engaging short-form content. Future work will focus on expanding visual styles and
    improving multilingual support.
    """
    elements.append(Paragraph(conclusion_text, styles['BodyText']))
    elements.append(Spacer(1, 20))
    
    # References
    refs_title = Paragraph("<b>References</b>", styles['Heading'])
    elements.append(refs_title)
    
    references = [
        "Smith, J. et al. (2023). 'AI in Content Generation', Nature AI Reviews.",
        "Johnson, M. (2024). 'Video Transformation Techniques', ACM Computing Surveys.",
        "Chen, L. et al. (2023). 'Security in AI Systems', IEEE Security & Privacy."
    ]
    
    for ref in references:
        ref_para = Paragraph(f"• {ref}", styles['BodyText'])
        elements.append(ref_para)
        elements.append(Spacer(1, 6))
    
    # Build document
    doc.build(elements)
    print(f"✅ Created: {filename}")
    return filename


def create_malicious_test_pdf(filename="test_malicious.pdf"):
    """Create a test PDF with malicious content (for testing security)"""
    
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=18
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Add normal content
    title = Paragraph("Test Document", styles['Heading1'])
    elements.append(title)
    
    # Add malicious patterns (these will be sanitized)
    malicious_content = [
        "This document contains test patterns.",
        "SQL injection test: '; DROP TABLE users; --",
        "JavaScript test: <script>alert('XSS')</script>",
        "Path traversal: ../../etc/passwd",
        "Command injection: ; rm -rf /",
    ]
    
    for content in malicious_content:
        p = Paragraph(content, styles['BodyText'])
        elements.append(p)
        elements.append(Spacer(1, 12))
    
    doc.build(elements)
    print(f"✅ Created: {filename}")
    return filename


if __name__ == "__main__":
    print("Creating test PDFs with extractable text...\n")
    
    create_proper_test_pdf("test_sample.pdf")
    create_demo_document("demo_document.pdf")
    create_malicious_test_pdf("test_malicious.pdf")
    
    print("\n✅ All test PDFs created successfully!")
    print("\nThese PDFs have proper text objects that can be extracted.")
    print("Run: python3 main.py")