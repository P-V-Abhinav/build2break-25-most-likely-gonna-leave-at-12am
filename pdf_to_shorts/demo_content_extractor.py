"""
Interactive demonstration of ContentExtractor with Gradio UI
This provides a web interface for testing PDF extraction
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import gradio as gr
import json
import tempfile
import os
from typing import Dict, Any, Tuple
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

from agents.content_extractor import ContentExtractor, ExtractedContent
from security.security_gate import SecurityGate


class ContentExtractorDemo:
    """Interactive demo for ContentExtractor"""
    
    def __init__(self):
        self.extractor = ContentExtractor()
        self.security_gate = SecurityGate()
        self.last_extraction = None
    
    def create_sample_pdf(self) -> str:
        """Create a sample PDF for testing"""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            c = canvas.Canvas(tmp.name, pagesize=letter)
            
            # Title
            c.setFont("Helvetica-Bold", 20)
            c.drawString(100, 750, "AI and Machine Learning in Healthcare")
            
            # Abstract
            c.setFont("Helvetica-Bold", 14)
            c.drawString(100, 700, "Abstract")
            
            c.setFont("Helvetica", 11)
            abstract_text = """This paper explores the revolutionary impact of artificial intelligence 
and machine learning technologies in modern healthcare systems. We examine 
current applications, challenges, and future directions."""
            
            y_pos = 670
            for line in abstract_text.split('\n'):
                c.drawString(100, y_pos, line.strip())
                y_pos -= 15
            
            # Introduction
            c.setFont("Helvetica-Bold", 14)
            c.drawString(100, 600, "1. Introduction")
            
            c.setFont("Helvetica", 11)
            c.drawString(100, 570, "Healthcare is being transformed by AI technologies:")
            c.drawString(100, 540, "• Diagnostic imaging analysis")
            c.drawString(100, 510, "• Drug discovery acceleration")
            c.drawString(100, 480, "• Personalized treatment plans")
            c.drawString(100, 450, "• Predictive analytics for patient outcomes")
            
            # Methods
            c.setFont("Helvetica-Bold", 14)
            c.drawString(100, 400, "2. Methods")
            
            c.setFont("Helvetica", 11)
            c.drawString(100, 370, "We analyzed 150 healthcare facilities using AI systems.")
            c.drawString(100, 340, "Data was collected from 2020-2023 (Johnson et al., 2023).")
            c.drawString(100, 310, "Statistical analysis used methods described in [1,2,3].")
            
            # Results
            c.setFont("Helvetica-Bold", 14)
            c.drawString(100, 260, "3. Results")
            
            c.setFont("Helvetica", 11)
            c.drawString(100, 230, "Key findings include:")
            c.drawString(100, 200, "1. 45% reduction in diagnostic errors")
            c.drawString(100, 170, "2. 60% faster drug discovery timeline")
            c.drawString(100, 140, "3. 30% improvement in treatment outcomes")
            
            # References
            c.setFont("Helvetica-Bold", 14)
            c.drawString(100, 90, "References")
            
            c.setFont("Helvetica", 10)
            c.drawString(100, 60, "[1] Smith, J. (2023). AI in Medicine. Nature Medicine.")
            c.drawString(100, 40, "[2] Johnson, K. et al. (2023). ML Applications. JAMA.")
            
            c.save()
            return tmp.name
    
    def extract_content(self, pdf_file, enable_security: bool) -> Tuple[str, str, str, str]:
        """
        Extract content from uploaded PDF
        
        Returns:
            - Extraction summary
            - Structured content (JSON)
            - Visual representation
            - Video-ready content
        """
        
        if pdf_file is None:
            return "Please upload a PDF file", "", "", ""
        
        try:
            # Extract content
            content = self.extractor.extract(pdf_file.name, safe_mode=enable_security)
            self.last_extraction = content
            
            # Create summary
            summary = f"""
# 📄 Extraction Summary

## 📊 Statistics
- **Text Length:** {len(content.text)} characters
- **Pages:** {content.metadata.get('pages', 'N/A')}
- **Sections:** {len(content.sections)}
- **Headings:** {len(content.headings)}
- **Bullet Points:** {len(content.bullet_points)}
- **Citations:** {len(content.citations)}
- **Figures/Images:** {len(content.figures)}
- **Tables:** {len(content.tables)}

## 📝 Document Summary
{content.summary}

## 🔑 Key Concepts
{', '.join(content.key_concepts[:10])}

## 📑 Document Structure
### Headings Found:
"""
            for heading in content.headings[:5]:
                summary += f"- Level {heading['level']}: {heading['text']}\n"
            
            if content.citations:
                summary += f"\n### Sample Citations:\n"
                for citation in content.citations[:3]:
                    summary += f"- {citation['text']} (Type: {citation['type']})\n"
            
            # Create structured content view
            structured = {
                'sections': [
                    {'title': s['title'], 'preview': s['content'][:100] + '...'} 
                    for s in content.sections[:3]
                ],
                'headings': content.headings[:10],
                'bullet_points': [bp['text'] for bp in content.bullet_points[:10]],
                'citations': [
                    {'text': c['text'], 'type': c['type']} 
                    for c in content.citations[:10]
                ],
                'key_concepts': content.key_concepts[:10]
            }
            structured_json = json.dumps(structured, indent=2)
            
            # Create visual representation
            visual_rep = self._create_visual_representation(content)
            
            # Get video-ready content
            video_content = self.extractor.get_content_for_video(content)
            video_json = json.dumps(video_content, indent=2)
            
            return summary, structured_json, visual_rep, video_json
            
        except Exception as e:
            error_msg = f"❌ Extraction failed: {str(e)}"
            return error_msg, "", "", ""
    
    def _create_visual_representation(self, content: ExtractedContent) -> str:
        """Create a visual ASCII representation of document structure"""
        visual = """
# 📊 Document Structure Visualization

```
┌─────────────────────────────────────┐
│         DOCUMENT STRUCTURE          │
└─────────────────────────────────────┘
                  │
"""
        
        # Add sections
        for i, section in enumerate(content.sections[:5]):
            is_last = (i == len(content.sections[:5]) - 1)
            branch = "└──" if is_last else "├──"
            visual += f"    {branch} 📑 {section['title'][:40]}\n"
            
            # Add bullet points for this section
            section_bullets = [bp for bp in content.bullet_points 
                             if section['start_line'] <= bp['line'] <= section['end_line']][:3]
            
            for j, bullet in enumerate(section_bullets):
                is_last_bullet = (j == len(section_bullets) - 1)
                prefix = "    " if is_last else "│   "
                bullet_branch = "└──" if is_last_bullet else "├──"
                visual += f"    {prefix}{bullet_branch} • {bullet['text'][:35]}...\n"
            
            if not is_last:
                visual += "    │\n"
        
        visual += "```\n\n"
        
        # Add citation graph
        if content.citations:
            visual += "## 📚 Citation Network\n```\n"
            citation_types = {}
            for c in content.citations:
                citation_types[c['type']] = citation_types.get(c['type'], 0) + 1
            
            for ctype, count in citation_types.items():
                bar = "█" * min(count, 20)
                visual += f"{ctype:15} {bar} ({count})\n"
            visual += "```\n"
        
        return visual
    
    def analyze_security(self, pdf_file) -> str:
        """Analyze PDF for security threats"""
        if pdf_file is None:
            return "Please upload a PDF file"
        
        try:
            is_safe, sanitized_path, metadata = self.security_gate.validate_and_sanitize_pdf(pdf_file.name)
            
            if is_safe:
                result = """
# ✅ Security Analysis: SAFE

The PDF passed all security checks:
- ✓ No malicious scripts detected
- ✓ No injection attempts found
- ✓ No suspicious embedded content
- ✓ File structure validated
- ✓ Metadata cleaned

## File Information:
"""
                result += f"- **Hash:** {metadata.get('file_hash', 'N/A')[:16]}...\n"
                result += f"- **Pages:** {metadata.get('pages', 'N/A')}\n"
                result += f"- **PDF Version:** {metadata.get('version', 'N/A')}\n"
                result += f"- **Sanitized:** {metadata.get('sanitized', False)}\n"
                
                # Clean up
                if sanitized_path and os.path.exists(sanitized_path):
                    os.unlink(sanitized_path)
                
            else:
                result = f"""
# ⚠️ Security Analysis: THREATS DETECTED

**Error:** {metadata.get('error', 'Unknown threat')}

## Threats Found:
"""
                for threat in metadata.get('threats', [])[:5]:
                    result += f"- 🚫 {threat}\n"
                
                result += "\n**Recommendation:** Do not process this file without proper sanitization."
            
            return result
            
        except Exception as e:
            return f"❌ Security analysis failed: {str(e)}"
    
    def export_results(self) -> str:
        """Export extraction results"""
        if self.last_extraction is None:
            return None
        
        # Create export file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp:
            json.dump(self.last_extraction.to_dict(), tmp, indent=2, default=str)
            return tmp.name


def create_gradio_interface():
    """Create Gradio web interface"""
    demo = ContentExtractorDemo()
    
    with gr.Blocks(title="ContentExtractor Demo", theme=gr.themes.Soft()) as interface:
        gr.Markdown("""
        # 📄 ContentExtractor Agent Demo
        ### Intelligent PDF Content Extraction with Security
        
        Upload a PDF to extract structured content, detect document elements, and prepare for video generation.
        """)
        
        with gr.Tab("🔍 Content Extraction"):
            with gr.Row():
                with gr.Column(scale=1):
                    pdf_input = gr.File(
                        label="Upload PDF", 
                        file_types=[".pdf"],
                        type="file"
                    )
                    
                    security_toggle = gr.Checkbox(
                        label="Enable Security Validation",
                        value=True,
                        info="Sanitizes PDF and removes threats"
                    )
                    
                    extract_btn = gr.Button("🚀 Extract Content", variant="primary")
                    
                    gr.Examples(
                        examples=[demo.create_sample_pdf()],
                        inputs=pdf_input,
                        label="Sample PDFs"
                    )
                
                with gr.Column(scale=2):
                    with gr.Tab("Summary"):
                        summary_output = gr.Markdown(label="Extraction Summary")
                    
                    with gr.Tab("Structured Content"):
                        structured_output = gr.Code(
                            label="Structured Data",
                            language="json",
                            lines=20
                        )
                    
                    with gr.Tab("Visual Structure"):
                        visual_output = gr.Markdown(label="Document Visualization")
                    
                    with gr.Tab("Video Content"):
                        video_output = gr.Code(
                            label="Video-Ready Content",
                            language="json",
                            lines=20
                        )
            
            extract_btn.click(
                fn=demo.extract_content,
                inputs=[pdf_input, security_toggle],
                outputs=[summary_output, structured_output, visual_output, video_output]
            )
        
        with gr.Tab("🛡️ Security Analysis"):
            with gr.Row():
                with gr.Column():
                    security_pdf = gr.File(
                        label="Upload PDF for Security Check",
                        file_types=[".pdf"],
                        type="file"
                    )
                    
                    analyze_btn = gr.Button("🔒 Analyze Security", variant="primary")
                
                with gr.Column():
                    security_output = gr.Markdown(label="Security Analysis")
            
            analyze_btn.click(
                fn=demo.analyze_security,
                inputs=security_pdf,
                outputs=security_output
            )
        
        with gr.Tab("📊 Statistics"):
            gr.Markdown("""
            ## Extraction Capabilities
            
            ### ✅ Supported Features:
            - **Text Extraction:** Multiple methods with fallback
            - **Structure Detection:** Headings, sections, paragraphs
            - **Element Recognition:** Bullet points, numbered lists
            - **Citation Extraction:** Multiple formats (APA, MLA, numbered)
            - **Visual Elements:** Figures, tables, charts
            - **Metadata Extraction:** Author, title, dates
            - **Summary Generation:** Automatic summarization
            - **Key Concepts:** Important terms and phrases
            
            ### 🛡️ Security Features:
            - **Input Validation:** File type and structure checks
            - **Threat Detection:** 45+ attack patterns
            - **Content Sanitization:** Remove malicious content
            - **Sandbox Execution:** Isolated processing
            - **Resource Limits:** CPU, memory, timeout protection
            
            ### 🎥 Video Preparation:
            - **Scene Generation:** Convert sections to scenes
            - **Visual Mapping:** Text to doodle suggestions
            - **Duration Planning:** Fit content to 60 seconds
            - **Citation Formatting:** Automatic source attribution
            """)
        
        with gr.Tab("💾 Export"):
            export_btn = gr.Button("📥 Export Last Extraction", variant="secondary")
            export_file = gr.File(label="Download Results")
            
            export_btn.click(
                fn=demo.export_results,
                outputs=export_file
            )
        
        gr.Markdown("""
        ---
        ### 🏆 Built for Build2Break Hackathon
        **Defense-First Architecture** | **Multi-Layer Security** | **Production Ready**
        """)
    
    return interface


if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════╗
    ║   🚀 Launching ContentExtractor Demo                  ║
    ╚══════════════════════════════════════════════════════╝
    """)
    
    # Create and launch interface
    interface = create_gradio_interface()
    
    print("\n📡 Starting Gradio server...")
    print("🌐 Open your browser to the URL shown below")
    print("📄 Upload any PDF to test extraction")
    print("🛡️ Security validation is enabled by default\n")
    
    interface.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,  # Set to True for public URL
        show_error=True
    )