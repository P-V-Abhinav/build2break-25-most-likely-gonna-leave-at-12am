"""
Interactive demonstration of ScriptWriter with Gradio UI
Provides web interface for script generation and style comparison
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import gradio as gr
import json
from typing import Dict, List, Any, Tuple
import pandas as pd

from agents.script_writer import (
    ScriptWriter,
    VideoScript,
    ScriptStyle,
    create_script_from_text
)
from agents.content_extractor import ContentExtractor


class ScriptWriterDemo:
    """Interactive demo for ScriptWriter"""
    
    def __init__(self):
        self.writer = ScriptWriter()
        self.extractor = ContentExtractor()
        self.current_scripts = {}
        self.current_content = None
    
    def process_pdf(self, pdf_file) -> Tuple[str, str]:
        """Process PDF and extract content"""
        if pdf_file is None:
            return "Please upload a PDF file", "{}"
        
        try:
            # Extract content
            content = self.extractor.extract(pdf_file.name, safe_mode=True)
            
            # Convert to dict for ScriptWriter
            content_dict = content.to_dict()
            
            # Add video-ready content
            video_content = self.extractor.get_content_for_video(content)
            content_dict.update(video_content)
            
            self.current_content = content_dict
            
            # Create summary
            summary = f"""
# 📄 Content Extracted Successfully!

## Document Info
- **Title:** {content.metadata.get('Title', 'Untitled')}
- **Pages:** {content.metadata.get('pages', 'N/A')}
- **Text Length:** {len(content.text)} characters

## Key Elements Found
- **Headings:** {len(content.headings)}
- **Sections:** {len(content.sections)}
- **Bullet Points:** {len(content.bullet_points)}
- **Citations:** {len(content.citations)}
- **Key Concepts:** {', '.join(content.key_concepts[:5])}

## Summary
{content.summary}

## Ready for Script Generation!
Select a style below and click "Generate Script" to create your video script.
"""
            
            # Return summary and content preview
            content_preview = {
                'headings': [h['text'] for h in content.headings[:5]],
                'key_points': video_content.get('main_points', [])[:5],
                'visual_cues': video_content.get('visual_cues', [])[:3]
            }
            
            return summary, json.dumps(content_preview, indent=2)
            
        except Exception as e:
            return f"❌ Error processing PDF: {str(e)}", "{}"
    
    def generate_script_from_content(
        self,
        style: str,
        custom_opening: str,
        custom_closing: str,
        target_duration: int
    ) -> Tuple[str, str, str, str]:
        """Generate script from extracted content"""
        
        if self.current_content is None:
            return "Please extract content from a PDF first", "", "", ""
        
        try:
            # Map style string to enum
            style_enum = ScriptStyle[style.upper()]
            
            # Update target duration
            self.writer.target_duration = target_duration
            
            # Generate script
            script = self.writer.generate_script(
                self.current_content,
                style_enum
            )
            
            # Apply custom opening/closing if provided
            if custom_opening:
                script.opening_hook = custom_opening
            if custom_closing:
                script.closing_message = custom_closing
            
            # Store for later use
            self.current_scripts[style] = script
            
            # Create overview
            overview = self._create_script_overview(script)
            
            # Create scene breakdown
            scene_breakdown = self._create_scene_breakdown(script)
            
            # Create timeline visualization
            timeline = self._create_timeline_visualization(script)
            
            # Export data
            export_data = json.dumps(script.to_dict(), indent=2)
            
            return overview, scene_breakdown, timeline, export_data
            
        except Exception as e:
            error_msg = f"❌ Script generation failed: {str(e)}"
            return error_msg, "", "", ""
    
    def generate_from_text(
        self,
        input_text: str,
        style: str,
        target_duration: int
    ) -> Tuple[str, str, str, str]:
        """Generate script directly from text input"""
        
        if not input_text:
            return "Please enter some text", "", "", ""
        
        try:
            # Create content dict from text
            content = {
                'text': input_text,
                'summary': input_text[:200],
                'headings': [{'text': 'Main Topic', 'level': 1}],
                'bullet_points': [],
                'key_concepts': input_text.split()[:10],
                'citations': [],
                'metadata': {'Title': 'Text Input'}
            }
            
            # Map style
            style_enum = ScriptStyle[style.upper()]
            
            # Generate script
            self.writer.target_duration = target_duration
            script = create_script_from_text(input_text, style_enum)
            
            # Create outputs
            overview = self._create_script_overview(script)
            scene_breakdown = self._create_scene_breakdown(script)
            timeline = self._create_timeline_visualization(script)
            export_data = json.dumps(script.to_dict(), indent=2)
            
            return overview, scene_breakdown, timeline, export_data
            
        except Exception as e:
            error_msg = f"❌ Error: {str(e)}"
            return error_msg, "", "", ""
    
    def compare_styles(self) -> str:
        """Generate and compare multiple styles"""
        
        if self.current_content is None:
            return "Please extract content from a PDF first"
        
        try:
            # Generate scripts in multiple styles
            styles = [
                ScriptStyle.EDUCATIONAL,
                ScriptStyle.CONVERSATIONAL,
                ScriptStyle.ENERGETIC,
                ScriptStyle.DRAMATIC
            ]
            
            scripts = self.writer.generate_multiple_styles(
                self.current_content,
                styles
            )
            
            # Create comparison table
            comparison = "# 📊 Style Comparison\n\n"
            comparison += "| Style | Opening | Word Count | Readability | Visual Complexity | Sample Scene |\n"
            comparison += "|-------|---------|------------|-------------|-------------------|---------------|\n"
            
            for style_name, script in scripts.items():
                word_count = script.metadata['word_count']
                readability = script.metadata['readability_score']
                complexity = script.metadata['visual_complexity']
                sample = script.scenes[0].narration if script.scenes else "N/A"
                sample = sample[:30] + "..." if len(sample) > 30 else sample
                
                comparison += f"| {style_name} | {script.opening_hook[:20]}... | {word_count} | {readability:.1f} | {complexity:.1f} | {sample} |\n"
            
            # Add style recommendations
            comparison += "\n## 📝 Style Recommendations\n\n"
            comparison += "- **Educational**: Best for instructional content\n"
            comparison += "- **Conversational**: Great for casual, friendly tone\n"
            comparison += "- **Energetic**: Perfect for exciting, fast-paced content\n"
            comparison += "- **Dramatic**: Ideal for impactful, serious topics\n"
            
            return comparison
            
        except Exception as e:
            return f"❌ Comparison failed: {str(e)}"
    
    def _create_script_overview(self, script: VideoScript) -> str:
        """Create script overview"""
        overview = f"""
# 🎬 Script Overview

## 📋 Basic Info
- **Title:** {script.title}
- **Style:** {script.style.value}
- **Duration:** {script.total_duration:.1f} seconds
- **Scenes:** {len(script.scenes)}
- **Word Count:** {script.metadata.get('word_count', 'N/A')}

## 📊 Quality Metrics
- **Readability Score:** {script.metadata.get('readability_score', 0):.1f}/100
- **Visual Complexity:** {script.metadata.get('visual_complexity', 0):.1f}/100

## 🎭 Opening & Closing
**Opening Hook:** {script.opening_hook}

**Closing Message:** {script.closing_message}

## 📚 Citations
{chr(10).join(script.citations) if script.citations else 'No citations'}
"""
        return overview
    
    def _create_scene_breakdown(self, script: VideoScript) -> str:
        """Create detailed scene breakdown"""
        breakdown = "# 🎬 Scene-by-Scene Breakdown\n\n"
        
        for scene in script.scenes:
            breakdown += f"""
## Scene {scene.scene_number} ({scene.duration:.1f}s)

**Narration:** {scene.narration}

**Visual:** {scene.visual_description}

**Doodle Steps:**
"""
            for i, instruction in enumerate(scene.doodle_instructions, 1):
                breakdown += f"{i}. {instruction}\n"
            
            breakdown += f"\n**Transition:** {scene.transition}\n"
            
            if scene.emphasis_words:
                breakdown += f"**Emphasis:** {', '.join(scene.emphasis_words)}\n"
            
            breakdown += "\n---\n"
        
        return breakdown
    
    def _create_timeline_visualization(self, script: VideoScript) -> str:
        """Create ASCII timeline visualization"""
        timeline = "# ⏱️ Timeline Visualization\n\n```\n"
        timeline += "0s                                                    60s\n"
        timeline += "|-----------------------------------------------------||\n"
        
        # Opening
        timeline += "OPEN "
        
        # Scenes
        for scene in script.scenes:
            scene_width = int((scene.duration / 60) * 50)
            timeline += "█" * scene_width
        
        # Closing
        timeline += " END\n\n"
        
        # Scene markers
        current_time = 0
        timeline += "Scenes:\n"
        for scene in script.scenes:
            timeline += f"  {current_time:.0f}s - Scene {scene.scene_number}: {scene.narration[:30]}...\n"
            current_time += scene.duration
        
        timeline += "```\n"
        
        return timeline
    
    def export_for_visuals_maker(self) -> str:
        """Export script data for VisualsMaker agent"""
        if not self.current_scripts:
            return None
        
        # Get first available script
        script = list(self.current_scripts.values())[0]
        
        # Export in production format
        production_data = self.writer.export_for_production(script)
        
        # Save to file
        export_path = "script_for_visuals.json"
        with open(export_path, 'w') as f:
            json.dump(production_data, f, indent=2)
        
        return export_path


def create_gradio_interface():
    """Create Gradio web interface"""
    demo = ScriptWriterDemo()
    
    with gr.Blocks(title="ScriptWriter Demo", theme=gr.themes.Soft()) as interface:
        gr.Markdown("""
        # ✏️ ScriptWriter Agent Demo
        ### Transform PDF content into engaging 60-second video scripts
        
        Choose your workflow: Extract from PDF or input text directly
        """)
        
        with gr.Tab("📄 PDF to Script"):
            with gr.Row():
                with gr.Column(scale=1):
                    pdf_input = gr.File(
                        label="Upload PDF",
                        file_types=[".pdf"],
                        type="file"
                    )
                    
                    extract_btn = gr.Button("📥 Extract Content", variant="primary")
                    
                    gr.Markdown("### Script Generation Settings")
                    
                    style_dropdown = gr.Dropdown(
                        choices=[s.value for s in ScriptStyle],
                        value=ScriptStyle.EDUCATIONAL.value,
                        label="Script Style"
                    )
                    
                    duration_slider = gr.Slider(
                        minimum=30,
                        maximum=90,
                        value=60,
                        step=5,
                        label="Target Duration (seconds)"
                    )
                    
                    custom_opening = gr.Textbox(
                        label="Custom Opening (optional)",
                        placeholder="Leave blank for auto-generated"
                    )
                    
                    custom_closing = gr.Textbox(
                        label="Custom Closing (optional)",
                        placeholder="Leave blank for auto-generated"
                    )
                    
                    generate_btn = gr.Button("🎬 Generate Script", variant="primary")
                
                with gr.Column(scale=2):
                    extraction_summary = gr.Markdown(label="Extraction Summary")
                    content_preview = gr.Code(label="Content Preview", language="json", lines=10)
            
            with gr.Row():
                with gr.Column():
                    with gr.Tab("Overview"):
                        script_overview = gr.Markdown(label="Script Overview")
                    
                    with gr.Tab("Scene Breakdown"):
                        scene_breakdown = gr.Markdown(label="Scene Details")
                    
                    with gr.Tab("Timeline"):
                        timeline_viz = gr.Markdown(label="Timeline Visualization")
                    
                    with gr.Tab("Export Data"):
                        export_data = gr.Code(label="Export JSON", language="json", lines=20)
            
            extract_btn.click(
                fn=demo.process_pdf,
                inputs=pdf_input,
                outputs=[extraction_summary, content_preview]
            )
            
            generate_btn.click(
                fn=demo.generate_script_from_content,
                inputs=[style_dropdown, custom_opening, custom_closing, duration_slider],
                outputs=[script_overview, scene_breakdown, timeline_viz, export_data]
            )
        
        with gr.Tab("✍️ Text to Script"):
            with gr.Row():
                with gr.Column():
                    text_input = gr.Textbox(
                        label="Enter Text",
                        placeholder="Paste or type your content here...",
                        lines=10
                    )
                    
                    text_style = gr.Dropdown(
                        choices=[s.value for s in ScriptStyle],
                        value=ScriptStyle.CONVERSATIONAL.value,
                        label="Script Style"
                    )
                    
                    text_duration = gr.Slider(
                        minimum=30,
                        maximum=90,
                        value=60,
                        step=5,
                        label="Target Duration (seconds)"
                    )
                    
                    text_generate_btn = gr.Button("🎬 Generate Script", variant="primary")
                
                with gr.Column():
                    text_overview = gr.Markdown(label="Script Overview")
                    text_scenes = gr.Markdown(label="Scene Breakdown")
            
            with gr.Row():
                text_timeline = gr.Markdown(label="Timeline")
                text_export = gr.Code(label="Export JSON", language="json", lines=15)
            
            text_generate_btn.click(
                fn=demo.generate_from_text,
                inputs=[text_input, text_style, text_duration],
                outputs=[text_overview, text_scenes, text_timeline, text_export]
            )
        
        with gr.Tab("🎨 Style Comparison"):
            compare_btn = gr.Button("🔄 Generate & Compare All Styles", variant="primary")
            comparison_output = gr.Markdown(label="Style Comparison")
            
            compare_btn.click(
                fn=demo.compare_styles,
                outputs=comparison_output
            )
        
        with gr.Tab("📊 Script Analytics"):
            gr.Markdown("""
            ## Script Generation Capabilities
            
            ### 🎭 Available Styles
            
            | Style | Best For | Characteristics |
            |-------|----------|-----------------|
            | **Educational** | Teaching, tutorials | Clear, structured, informative |
            | **Storytelling** | Narratives, case studies | Engaging, character-driven |
            | **Conversational** | Explainers, reviews | Casual, friendly, relatable |
            | **Dramatic** | Impact pieces, documentaries | Serious, emotional, powerful |
            | **Humorous** | Entertainment, light topics | Funny, playful, engaging |
            | **Minimalist** | Data, facts, reports | Concise, direct, efficient |
            | **Energetic** | Promotions, announcements | Exciting, fast-paced, dynamic |
            
            ### 🎯 Visual Metaphor Mappings
            
            The system automatically maps concepts to visual doodles:
            
            - **Growth** → Arrow up, plant growing, expanding circle
            - **Decline** → Arrow down, falling leaves, shrinking
            - **Innovation** → Light bulb, rocket, gears
            - **Problem** → Tangled lines, maze, question marks
            - **Solution** → Key unlocking, puzzle complete
            - **Process** → Flow chart, conveyor belt, steps
            - **Success** → Trophy, star, mountain peak
            
            ### ⚡ Performance Metrics
            
            - **Script Generation:** < 2 seconds
            - **Style Variations:** 7 unique styles
            - **Scene Optimization:** Automatic pacing
            - **Word Count Control:** ±10% accuracy
            - **Readability Scoring:** Flesch-Kincaid
            """)
        
        with gr.Tab("💾 Export"):
            export_btn = gr.Button("📤 Export for VisualsMaker", variant="secondary")
            export_file = gr.File(label="Download Production Data")
            
            export_btn.click(
                fn=demo.export_for_visuals_maker,
                outputs=export_file
            )
        
        gr.Markdown("""
        ---
        ### 🏆 ScriptWriter Features
        - **Multi-style generation** with 7 unique narrative styles
        - **Smart pacing** to fit exactly 60 seconds
        - **Visual mapping** from concepts to doodles
        - **Security validation** against prompt injection
        - **Production-ready export** for next pipeline stages
        
        Built for the Build2Break Hackathon 🚀
        """)
    
    return interface


if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════╗
    ║   🚀 Launching ScriptWriter Demo                      ║
    ╚══════════════════════════════════════════════════════╝
    """)
    
    # Create and launch interface
    interface = create_gradio_interface()
    
    print("\n📡 Starting Gradio server...")
    print("🌐 Open your browser to the URL shown below")
    print("✏️ Generate scripts from PDFs or text")
    print("🎨 Compare multiple styles side-by-side\n")
    
    interface.launch(
        server_name="0.0.0.0",
        server_port=7861,  # Different port from ContentExtractor demo
        share=False,  # Set to True for public URL
        show_error=True
    )