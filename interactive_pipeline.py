#!/usr/bin/env python3
"""
Interactive PDF to Doodle Video Pipeline
User-friendly version with interactive prompts
"""

import os
import sys
import subprocess
import time


def print_header():
    print("\n" + "="*60)
    print("  PDF TO COLORFUL DOODLE VIDEO - Interactive Mode")
    print("="*60)


def get_pdf_path():
    """Interactively get PDF path from user"""
    
    print("\nStep 1: Select PDF File")
    print("-" * 60)
    
    while True:
        print("\nOptions:")
        print("  1. Enter PDF file path")
        print("  2. Use demo document (demo_document.pdf)")
        print("  3. Create demo PDFs first")
        print("  4. Exit")
        
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == '1':
            pdf_path = input("\nEnter PDF file path: ").strip()
            
            # Remove quotes if user copied path with quotes
            pdf_path = pdf_path.strip('"').strip("'")
            
            if os.path.exists(pdf_path):
                print(f"✓ Found: {pdf_path}")
                return pdf_path
            else:
                print(f"✗ File not found: {pdf_path}")
                print("Please enter a valid file path.")
                continue
        
        elif choice == '2':
            pdf_path = "demo_document.pdf"
            if os.path.exists(pdf_path):
                print(f"✓ Using: {pdf_path}")
                return pdf_path
            else:
                print(f"✗ demo_document.pdf not found")
                print("Run option 3 to create demo PDFs first.")
                continue
        
        elif choice == '3':
            print("\nCreating demo PDFs...")
            try:
                subprocess.run(['python', 'a.py'], check=True)
                print("\n✓ Demo PDFs created!")
                continue
            except subprocess.CalledProcessError:
                print("✗ Failed to create demo PDFs")
                print("Make sure a.py exists in the current directory")
                continue
            except FileNotFoundError:
                print("✗ a.py not found")
                continue
        
        elif choice == '4':
            print("\nExiting...")
            sys.exit(0)
        
        else:
            print("Invalid choice. Please enter 1-4.")


def run_pipeline(pdf_path):
    """Run the complete pipeline"""
    
    print("\n" + "="*60)
    print("STARTING VIDEO GENERATION PIPELINE")
    print("="*60)
    
    # Step 1: Generate script
    print("\n[1/4] Extracting key words and generating script...")
    try:
        result = subprocess.run(
            ['python', 'simple_word_animator.py', pdf_path],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Extract script filename from output
        output_lines = result.stdout.split('\n')
        script_path = None
        for line in output_lines:
            if 'word_script_' in line and '.json' in line:
                # Extract filename
                parts = line.split()
                for part in parts:
                    if 'word_script_' in part and '.json' in part:
                        script_path = part.strip()
                        break
        
        if not script_path:
            # Try to find the most recent word_script file
            import glob
            scripts = glob.glob('word_script_*.json')
            if scripts:
                script_path = max(scripts, key=os.path.getmtime)
        
        if not script_path or not os.path.exists(script_path):
            print("✗ Failed to generate script")
            return None
        
        print(f"✓ Script generated: {script_path}")
        
    except subprocess.CalledProcessError as e:
        print(f"✗ Script generation failed")
        print(e.stderr)
        return None
    
    # Step 2: Generate audio
    print("\n[2/4] Generating audio narration...")
    try:
        subprocess.run(
            ['python', 'narrator.py', script_path],
            check=True
        )
        print("✓ Audio generated")
    except subprocess.CalledProcessError:
        print("✗ Audio generation failed")
        return None
    
    # Step 3: Generate visuals
    print("\n[3/4] Generating colorful doodle animation...")
    print("(This may take 1-2 minutes...)")
    try:
        subprocess.run(
            ['python', 'word_visual_generator.py', script_path],
            check=True
        )
        print("✓ Visuals generated")
    except subprocess.CalledProcessError:
        print("✗ Visual generation failed")
        return None
    
    # Step 4: Assemble final video
    print("\n[4/4] Assembling final video...")
    try:
        subprocess.run(
            ['python', 'video_assembler.py', script_path],
            check=True
        )
        print("✓ Final video assembled")
    except subprocess.CalledProcessError:
        print("✗ Video assembly failed")
        return None
    
    return 'final_video.mp4'


def main():
    print_header()
    
    # Get PDF path interactively
    pdf_path = get_pdf_path()
    
    # Confirm before starting
    print("\n" + "-"*60)
    print(f"PDF: {pdf_path}")
    print("\nThis will generate:")
    print("  • Script with key words")
    print("  • Audio narration")
    print("  • Colorful doodle animation")
    print("  • Final 60-second video")
    print("-"*60)
    
    confirm = input("\nProceed? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("\nCancelled.")
        return
    
    # Run the pipeline
    start_time = time.time()
    
    final_video = run_pipeline(pdf_path)
    
    elapsed_time = time.time() - start_time
    
    # Show results
    print("\n" + "="*60)
    if final_video and os.path.exists(final_video):
        print("✓ SUCCESS - VIDEO GENERATION COMPLETE")
        print("="*60)
        print(f"\nFinal video: {final_video}")
        print(f"Time taken: {elapsed_time:.1f} seconds")
        print(f"\nYou can now:")
        print(f"  • Play the video: vlc {final_video}")
        print(f"  • Upload to YouTube Shorts")
        print(f"  • Share on social media")
    else:
        print("✗ FAILED - VIDEO GENERATION INCOMPLETE")
        print("="*60)
        print("\nCheck the error messages above for details.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)