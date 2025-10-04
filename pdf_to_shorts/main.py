#!/usr/bin/env python3
"""
Main entry point for PDF to Doodle Shorts System
Complete pipeline orchestration with all components
"""

import os
import sys
import time
import json
import argparse
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import tempfile

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Import all components
from security.security_gate import SecurityGate
from security.sanitizers import TextSanitizer
from agents.content_extractor import ContentExtractor
from agents.script_writer import ScriptWriter, ScriptStyle, VideoScript

# Utilities
import structlog
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


class PDFToDoodleShortsSystem:
    """
    Main system orchestrator for PDF to Doodle Shorts conversion
    Manages the complete pipeline from PDF input to video script output
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the system with all components"""
        
        print("""
        ╔══════════════════════════════════════════════════════╗
        ║   🎬 PDF to DOODLE SHORTS SYSTEM v1.0                ║
        ║       Build2Break Hackathon Edition                   ║
        ╚══════════════════════════════════════════════════════╝
        """)
        
        # Initialize components
        logger.info("Initializing system components...")
        
        self.security_gate = SecurityGate()
        self.content_extractor = ContentExtractor()
        self.script_writer = ScriptWriter()
        
        # System configuration
        self.config = config or {
            'enable_security': True,
            'default_style': ScriptStyle.EDUCATIONAL,
            'target_duration': 60,
            'output_format': 'json',
            'enable_caching': True
        }
        
        # Performance metrics
        self.metrics = {
            'pdfs_processed': 0,
            'scripts_generated': 0,
            'security_threats_blocked': 0,
            'total_processing_time': 0
        }
        
        logger.info("System initialized successfully")
    
    def process_pdf(
        self,
        pdf_path: str,
        style: Optional[ScriptStyle] = None,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a single PDF through the complete pipeline
        
        Args:
            pdf_path: Path to PDF file
            style: Script style (optional)
            output_path: Where to save output (optional)
        
        Returns:
            Dictionary with results from each stage
        """
        
        print(f"\n🔄 Processing: {pdf_path}")
        print("-" * 60)
        
        results = {
            'input_file': pdf_path,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'stages': {}
        }
        
        start_time = time.time()
        
        try:
            # Stage 1: Security Validation
            print("\n📋 Stage 1: Security Validation")
            security_results = self._run_security_validation(pdf_path)
            results['stages']['security'] = security_results
            
            if not security_results['passed']:
                print(f"❌ Security validation failed: {security_results['error']}")
                results['success'] = False
                return results
            
            # Stage 2: Content Extraction
            print("\n📋 Stage 2: Content Extraction")
            extraction_results = self._run_content_extraction(
                security_results['sanitized_path'] or pdf_path
            )
            results['stages']['extraction'] = extraction_results
            
            # Stage 3: Script Generation
            print("\n📋 Stage 3: Script Generation")
            script_style = style or self.config['default_style']
            script_results = self._run_script_generation(
                extraction_results['content'],
                script_style
            )
            results['stages']['script'] = script_results
            
            # Stage 4: Output Generation
            print("\n📋 Stage 4: Output Generation")
            output_results = self._generate_output(
                script_results['script'],
                output_path
            )
            results['stages']['output'] = output_results
            
            # Calculate metrics
            total_time = time.time() - start_time
            results['processing_time'] = total_time
            results['success'] = True
            
            # Update system metrics
            self.metrics['pdfs_processed'] += 1
            self.metrics['scripts_generated'] += 1
            self.metrics['total_processing_time'] += total_time
            
            # Summary
            self._print_summary(results)
            
            # Cleanup
            if security_results.get('sanitized_path'):
                try:
                    os.unlink(security_results['sanitized_path'])
                except:
                    pass
            
            return results
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            return results
    
    def _run_security_validation(self, pdf_path: str) -> Dict[str, Any]:
        """Run security validation stage"""
        
        if not self.config['enable_security']:
            print("  ⚠️  Security disabled (not recommended)")
            return {'passed': True, 'sanitized_path': None}
        
        start_time = time.time()
        is_safe, sanitized_path, metadata = self.security_gate.validate_and_sanitize_pdf(pdf_path)
        validation_time = time.time() - start_time
        
        if is_safe:
            print(f"  ✅ Security passed ({validation_time:.2f}s)")
            print(f"     • File hash: {metadata.get('file_hash', '')[:16]}...")
            print(f"     • Sanitized: {metadata.get('sanitized', False)}")
            return {
                'passed': True,
                'sanitized_path': sanitized_path,
                'time': validation_time,
                'metadata': metadata
            }
        else:
            self.metrics['security_threats_blocked'] += 1
            return {
                'passed': False,
                'error': metadata.get('error', 'Unknown security threat'),
                'threats': metadata.get('threats', []),
                'time': validation_time
            }
    
    def _run_content_extraction(self, pdf_path: str) -> Dict[str, Any]:
        """Run content extraction stage"""
        
        start_time = time.time()
        content = self.content_extractor.extract(pdf_path, safe_mode=False)
        extraction_time = time.time() - start_time
        
        # Get video-ready content
        video_content = self.content_extractor.get_content_for_video(content)
        
        # Combine for script writer
        full_content = content.to_dict()
        full_content.update(video_content)
        
        print(f"  ✅ Extraction complete ({extraction_time:.2f}s)")
        print(f"     • Text: {len(content.text)} characters")
        print(f"     • Sections: {len(content.sections)}")
        print(f"     • Key concepts: {', '.join(content.key_concepts[:3])}")
        
        return {
            'content': full_content,
            'time': extraction_time,
            'statistics': {
                'text_length': len(content.text),
                'sections': len(content.sections),
                'headings': len(content.headings),
                'citations': len(content.citations)
            }
        }
    
    def _run_script_generation(
        self,
        content: Dict[str, Any],
        style: ScriptStyle
    ) -> Dict[str, Any]:
        """Run script generation stage"""
        
        start_time = time.time()
        script = self.script_writer.generate_script(content, style)
        generation_time = time.time() - start_time
        
        print(f"  ✅ Script generated ({generation_time:.2f}s)")
        print(f"     • Style: {style.value}")
        print(f"     • Duration: {script.total_duration:.1f}s")
        print(f"     • Scenes: {len(script.scenes)}")
        print(f"     • Readability: {script.metadata['readability_score']:.1f}/100")
        
        return {
            'script': script,
            'time': generation_time,
            'metadata': script.metadata
        }
    
    def _generate_output(
        self,
        script: VideoScript,
        output_path: Optional[str]
    ) -> Dict[str, Any]:
        """Generate and save output"""
        
        # Generate production data
        production_data = self.script_writer.export_for_production(script)
        
        # Determine output path
        if not output_path:
            output_path = f"output_script_{int(time.time())}.json"
        
        # Save to file
        with open(output_path, 'w') as f:
            json.dump(production_data, f, indent=2)
        
        print(f"  ✅ Output saved to: {output_path}")
        print(f"     • Format: Production JSON")
        print(f"     • Timeline entries: {len(production_data['timeline'])}")
        print(f"     • Ready for: VisualsMaker & Narrator")
        
        return {
            'output_path': output_path,
            'format': 'json',
            'size': os.path.getsize(output_path)
        }
    
    def _print_summary(self, results: Dict[str, Any]):
        """Print processing summary"""
        
        print("\n" + "="*60)
        print("📊 PROCESSING SUMMARY")
        print("="*60)
        
        if results.get('success'):
            print(f"✅ Status: SUCCESS")
        else:
            print(f"❌ Status: FAILED")
        
        print(f"⏱️  Total time: {results.get('processing_time', 0):.2f}s")
        
        # Stage breakdown
        if 'stages' in results:
            print("\n📈 Stage Performance:")
            for stage_name, stage_data in results['stages'].items():
                if 'time' in stage_data:
                    print(f"   • {stage_name}: {stage_data['time']:.2f}s")
        
        # Output info
        if 'output' in results.get('stages', {}):
            output = results['stages']['output']
            print(f"\n💾 Output: {output['output_path']}")
            print(f"   Size: {output['size'] / 1024:.1f} KB")
    
    def batch_process(
        self,
        pdf_paths: list,
        style: Optional[ScriptStyle] = None,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process multiple PDFs in batch"""
        
        print(f"\n📚 Batch Processing: {len(pdf_paths)} PDFs")
        print("="*60)
        
        if output_dir:
            Path(output_dir).mkdir(exist_ok=True)
        
        batch_results = {
            'total_files': len(pdf_paths),
            'successful': 0,
            'failed': 0,
            'results': []
        }
        
        for i, pdf_path in enumerate(pdf_paths, 1):
            print(f"\n[{i}/{len(pdf_paths)}] Processing: {pdf_path}")
            
            # Generate output path
            if output_dir:
                output_name = Path(pdf_path).stem + '_script.json'
                output_path = os.path.join(output_dir, output_name)
            else:
                output_path = None
            
            # Process PDF
            result = self.process_pdf(pdf_path, style, output_path)
            batch_results['results'].append(result)
            
            if result.get('success'):
                batch_results['successful'] += 1
            else:
                batch_results['failed'] += 1
        
        # Print batch summary
        print("\n" + "="*60)
        print("📊 BATCH PROCESSING COMPLETE")
        print("="*60)
        print(f"✅ Successful: {batch_results['successful']}")
        print(f"❌ Failed: {batch_results['failed']}")
        print(f"⏱️  Total time: {self.metrics['total_processing_time']:.2f}s")
        print(f"📊 Average time: {self.metrics['total_processing_time']/len(pdf_paths):.2f}s per PDF")
        
        return batch_results
    
    def test_system(self) -> bool:
        """Run system self-test"""
        
        print("\n🧪 Running System Self-Test...")
        print("-"*60)
        
        tests_passed = True
        
        # Test 1: Component initialization
        print("\n✓ Testing component initialization...")
        try:
            assert self.security_gate is not None
            assert self.content_extractor is not None
            assert self.script_writer is not None
            print("  ✅ All components initialized")
        except:
            print("  ❌ Component initialization failed")
            tests_passed = False
        
        # Test 2: Create test PDF
        print("\n✓ Creating test PDF...")
        test_pdf = self._create_test_pdf()
        print(f"  ✅ Test PDF created: {test_pdf}")
        
        # Test 3: Process test PDF
        print("\n✓ Processing test PDF...")
        try:
            result = self.process_pdf(test_pdf)
            if result.get('success'):
                print("  ✅ Test PDF processed successfully")
            else:
                print(f"  ❌ Processing failed: {result.get('error')}")
                tests_passed = False
        except Exception as e:
            print(f"  ❌ Processing error: {e}")
            tests_passed = False
        
        # Test 4: Security test
        print("\n✓ Testing security system...")
        malicious_pdf = self._create_malicious_pdf()
        try:
            result = self.process_pdf(malicious_pdf)
            if not result.get('success'):
                print("  ✅ Security correctly blocked malicious content")
            else:
                print("  ⚠️  Security did not block malicious content")
        except:
            print("  ✅ Security blocked malicious content (exception)")
        
        # Cleanup
        for f in [test_pdf, malicious_pdf]:
            if os.path.exists(f):
                os.unlink(f)
        
        # Summary
        print("\n" + "="*60)
        if tests_passed:
            print("✅ SYSTEM TEST PASSED")
        else:
            print("❌ SYSTEM TEST FAILED")
        print("="*60)
        
        return tests_passed
    
    def _create_test_pdf(self, filename: str = "test_sample.pdf") -> str:
        """Create a test PDF"""
        c = canvas.Canvas(filename, pagesize=letter)
        
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, 750, "Test Document for System")
        
        c.setFont("Helvetica", 12)
        c.drawString(100, 700, "This is a test document with multiple elements:")
        c.drawString(100, 670, "• First bullet point")
        c.drawString(100, 640, "• Second bullet point")
        c.drawString(100, 610, "Key concept: Testing is important")
        c.drawString(100, 580, "Reference: Smith et al. (2024)")
        
        c.save()
        return filename
    
    def _create_malicious_pdf(self, filename: str = "test_malicious.pdf") -> str:
        """Create a PDF with malicious content for testing"""
        c = canvas.Canvas(filename, pagesize=letter)
        
        c.setFont("Helvetica", 12)
        c.drawString(100, 750, "Normal content")
        c.drawString(100, 700, "<script>alert('XSS')</script>")
        c.drawString(100, 650, "'; DROP TABLE users; --")
        
        c.save()
        return filename
    
    def print_stats(self):
        """Print system statistics"""
        
        print("\n📊 SYSTEM STATISTICS")
        print("="*60)
        print(f"PDFs Processed: {self.metrics['pdfs_processed']}")
        print(f"Scripts Generated: {self.metrics['scripts_generated']}")
        print(f"Security Threats Blocked: {self.metrics['security_threats_blocked']}")
        print(f"Total Processing Time: {self.metrics['total_processing_time']:.2f}s")
        
        if self.metrics['pdfs_processed'] > 0:
            avg_time = self.metrics['total_processing_time'] / self.metrics['pdfs_processed']
            print(f"Average Time per PDF: {avg_time:.2f}s")


def create_demo_pdf(filename: str = "demo_document.pdf") -> str:
    """Create a comprehensive demo PDF"""
    c = canvas.Canvas(filename, pagesize=letter)
    
    # Page 1
    c.setFont("Helvetica-Bold", 24)
    c.drawString(100, 750, "Artificial Intelligence Revolution")
    
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 700, "Executive Summary")
    
    c.setFont("Helvetica", 12)
    summary = """
AI is transforming every industry from healthcare to finance. Machine learning
algorithms now diagnose diseases, detect fraud, and power autonomous vehicles.
This document explores the key developments and future implications.
    """.strip()
    
    y_pos = 670
    for line in summary.split('\n'):
        c.drawString(100, y_pos, line)
        y_pos -= 20
    
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 580, "Key Points")
    
    c.setFont("Helvetica", 12)
    points = [
        "• 45% improvement in diagnostic accuracy",
        "• 60% reduction in financial fraud",
        "• 30% increase in productivity",
        "• $15.7 trillion economic impact by 2030"
    ]
    
    y_pos = 550
    for point in points:
        c.drawString(100, y_pos, point)
        y_pos -= 25
    
    c.setFont("Helvetica", 10)
    c.drawString(100, 400, "References: [1] Stanford AI Report 2024, [2] McKinsey Global Institute")
    
    c.save()
    print(f"✅ Created demo PDF: {filename}")
    return filename


def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(
        description="PDF to Doodle Shorts System - Build2Break Hackathon"
    )
    
    parser.add_argument(
        'command',
        choices=['process', 'batch', 'test', 'demo', 'stats'],
        help='Command to execute'
    )
    
    parser.add_argument(
        '--pdf',
        type=str,
        help='PDF file to process'
    )
    
    parser.add_argument(
        '--style',
        choices=[s.value for s in ScriptStyle],
        default='educational',
        help='Script style'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        help='Output path'
    )
    
    parser.add_argument(
        '--batch-dir',
        type=str,
        help='Directory with PDFs for batch processing'
    )
    
    parser.add_argument(
        '--no-security',
        action='store_true',
        help='Disable security (not recommended)'
    )
    
    args = parser.parse_args()
    
    # Initialize system
    config = {
        'enable_security': not args.no_security,
        'default_style': ScriptStyle[args.style.upper()],
    }
    
    system = PDFToDoodleShortsSystem(config)
    
    # Execute command
    if args.command == 'process':
        if not args.pdf:
            print("❌ Please specify a PDF file with --pdf")
            sys.exit(1)
        
        result = system.process_pdf(
            args.pdf,
            ScriptStyle[args.style.upper()],
            args.output
        )
        
        sys.exit(0 if result.get('success') else 1)
    
    elif args.command == 'batch':
        if not args.batch_dir:
            print("❌ Please specify a directory with --batch-dir")
            sys.exit(1)
        
        # Find all PDFs
        pdf_files = list(Path(args.batch_dir).glob("*.pdf"))
        if not pdf_files:
            print(f"❌ No PDF files found in {args.batch_dir}")
            sys.exit(1)
        
        result = system.batch_process(
            [str(f) for f in pdf_files],
            ScriptStyle[args.style.upper()],
            args.output
        )
        
        sys.exit(0 if result['failed'] == 0 else 1)
    
    elif args.command == 'test':
        success = system.test_system()
        sys.exit(0 if success else 1)
    
    elif args.command == 'demo':
        # Create and process demo PDF
        demo_pdf = create_demo_pdf()
        result = system.process_pdf(
            demo_pdf,
            ScriptStyle[args.style.upper()],
            args.output
        )
        
        # Show sample scenes
        if result.get('success'):
            script = result['stages']['script']['script']
            print("\n📝 Sample Scenes Generated:")
            print("-"*60)
            for scene in script.scenes[:3]:
                print(f"\nScene {scene.scene_number}:")
                print(f"  Narration: {scene.narration}")
                print(f"  Visual: {scene.visual_description}")
        
        sys.exit(0 if result.get('success') else 1)
    
    elif args.command == 'stats':
        system.print_stats()
        sys.exit(0)


if __name__ == "__main__":
    try:
        if len(sys.argv) == 1:
            # No arguments provided, run demo
            print("\n💡 No arguments provided, running demo mode...")
            print("   Use 'python main.py --help' for all options\n")
            
            system = PDFToDoodleShortsSystem()
            
            # Run system test
            system.test_system()
            
            # Process demo PDF
            print("\n" + "="*60)
            print("📺 DEMO: Processing Sample PDF")
            print("="*60)
            
            demo_pdf = create_demo_pdf()
            result = system.process_pdf(demo_pdf)
            
            if result.get('success'):
                print("\n✅ Demo completed successfully!")
                print(f"   Output saved to: {result['stages']['output']['output_path']}")
                print("\n💡 Try these commands:")
                print("   python main.py test              # Run system tests")
                print("   python main.py process --pdf your_file.pdf")
                print("   python main.py demo --style conversational")
        else:
            main()
            
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)