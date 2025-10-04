#!/usr/bin/env python3
"""Main entry point - AI Director"""

import os
import sys
import time
import json
import argparse

# Direct imports - all files in same directory
from src.content_extractor import ContentExtractor
from src.script_writer import ScriptWriter, ScriptStyle
import structlog

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


class AIDirectorSystem:
    """AI Director - Makes intelligent creative decisions"""
    
    def __init__(self):
        print("""
        ╔══════════════════════════════════════════════════════╗
        ║   🎬 AI VIDEO DIRECTOR v1.0                          ║
        ║       Build2Break Hackathon - Problem Statement 3    ║
        ╚══════════════════════════════════════════════════════╝
        """)
        
        logger.info("Initializing AI Director...")
        
        self.content_extractor = ContentExtractor()
        self.script_writer = ScriptWriter()
        
        logger.info("AI Director ready")
    
    def direct_video(self, pdf_path, output_path=None):
        """Direct a complete video from PDF - AI makes creative decisions"""
        
        print(f"\n📄 Analyzing: {pdf_path}")
        print("-" * 60)
        
        if not os.path.exists(pdf_path):
            print(f"❌ Error: File not found: {pdf_path}")
            return {'success': False, 'error': 'File not found'}
        
        start_time = time.time()
        
        try:
            # STAGE 1: Intelligent Analysis
            print("\n🧠 Stage 1: Deep Content Analysis")
            extract_start = time.time()
            content = self.content_extractor.extract(pdf_path, safe_mode=False)
            
            # AI Director: Detect document persona
            persona = self.content_extractor.detect_document_persona(content)
            print(f"  📊 Document Type: {persona.upper()}")
            
            extract_time = time.time() - extract_start
            print(f"  ✅ Analysis complete ({extract_time:.2f}s)")
            print(f"     • Text: {len(content.text)} characters")
            print(f"     • Sections: {len(content.sections)}")
            print(f"     • Key concepts: {len(content.key_concepts)}")
            
            if len(content.text) < 10:
                print(f"❌ Insufficient content")
                return {'success': False, 'error': 'No text extracted'}
            
            # STAGE 2: Creative Direction
            print("\n🎨 Stage 2: Directing Creative Style")
            
            # AI Director: Choose style based on persona
            style_map = {
                'academic': ScriptStyle.EDUCATIONAL,
                'marketing': ScriptStyle.ENERGETIC,
                'technical': ScriptStyle.CONVERSATIONAL,
                'narrative': ScriptStyle.STORYTELLING
            }
            
            style = style_map.get(persona, ScriptStyle.EDUCATIONAL)
            print(f"  🎭 Selected Style: {style.value}")
            
            # Prepare content
            video_content = self.content_extractor.get_content_for_video(content)
            full_content = content.to_dict()
            full_content.update(video_content)
            full_content['document_persona'] = persona
            
            # Generate script
            script_start = time.time()
            script = self.script_writer.generate_script(full_content, style)
            script_time = time.time() - script_start
            
            print(f"  ✅ Script created ({script_time:.2f}s)")
            print(f"     • Duration: {script.total_duration:.1f}s")
            print(f"     • Scenes: {len(script.scenes)}")
            print(f"     • Readability: {script.metadata['readability_score']:.1f}/100")
            
            # STAGE 3: Export Production Files
            print("\n💾 Stage 3: Exporting Production Files")
            if not output_path:
                output_path = f"directed_script_{int(time.time())}.json"
            
            production_data = self.script_writer.export_for_production(script)
            production_data['ai_director'] = {
                'document_persona': persona,
                'chosen_style': style.value,
                'analysis_metadata': {
                    'sections': len(content.sections),
                    'concepts': content.key_concepts[:10],
                    'citations': len(content.citations)
                }
            }
            
            with open(output_path, 'w') as f:
                json.dump(production_data, f, indent=2)
            
            print(f"  ✅ Script saved: {output_path}")
            
            # Summary
            total_time = time.time() - start_time
            print("\n" + "="*60)
            print("🎬 AI DIRECTOR COMPLETE")
            print("="*60)
            print(f"✅ Status: SUCCESS")
            print(f"⏱️  Total time: {total_time:.2f}s")
            print(f"📁 Output: {output_path}")
            print(f"🎭 Style: {style.value} (auto-selected)")
            print(f"📊 Quality: {script.metadata['readability_score']:.1f}/100")
            
            print("\n🎥 Next Steps:")
            print(f"   python visuals_maker.py {output_path} --fps 15")
            print(f"   python src/video_assembler.py {output_path}")
            
            return {
                'success': True,
                'output': output_path,
                'persona': persona,
                'style': style.value,
                'duration': script.total_duration
            }
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            logger.error(f"Director failed: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}


def main():
    parser = argparse.ArgumentParser(
        description="AI Video Director - Intelligent PDF to Video System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py demo_document.pdf
  python main.py research_paper.pdf
  python main.py marketing_deck.pdf
        """
    )
    
    parser.add_argument('pdf_file', help='PDF file to process')
    parser.add_argument('--output', type=str, help='Output JSON path')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.pdf_file):
        print(f"\n❌ Error: PDF not found: {args.pdf_file}")
        print("\n💡 First create test PDFs: python setup/test_generate.py")
        sys.exit(1)
    
    director = AIDirectorSystem()
    result = director.direct_video(args.pdf_file, args.output)
    
    sys.exit(0 if result.get('success') else 1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)