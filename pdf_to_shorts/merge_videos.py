#!/usr/bin/env python3
"""Script to merge scene MP4 files into final video"""

import os
import sys
from pathlib import Path

# Add the src directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from video_assembler import VideoAssembler

def main():
    """Merge scene videos from output_visuals folder"""
    
    # Paths
    visuals_dir = "output_visuals"
    final_output = "final_merged_video.mp4"
    
    print("🎬 PDF to Doodle Shorts - Video Merger")
    print("=" * 50)
    
    # Check if visuals directory exists
    if not os.path.exists(visuals_dir):
        print(f"❌ Visuals directory not found: {visuals_dir}")
        print("💡 Make sure you have run the main script first to generate scene videos")
        return
    
    # Check for scene videos
    scene_files = [f for f in os.listdir(visuals_dir) if f.startswith('scene_') and f.endswith('.mp4')]
    
    if not scene_files:
        print(f"❌ No scene MP4 files found in {visuals_dir}")
        print("💡 Available files:")
        for f in os.listdir(visuals_dir):
            print(f"   - {f}")
        return
    
    print(f"📁 Found {len(scene_files)} scene videos:")
    for scene in sorted(scene_files):
        print(f"   - {scene}")
    
    # Create VideoAssembler and merge videos
    assembler = VideoAssembler()
    
    print(f"\n🔧 Merging videos...")
    merged_path = assembler.merge_scene_videos(visuals_dir, final_output)
    
    if merged_path and os.path.exists(merged_path):
        print(f"\n✅ SUCCESS! Final video created: {final_output}")
        
        # Get file size
        size_mb = os.path.getsize(final_output) / (1024 * 1024)
        print(f"📊 File size: {size_mb:.1f} MB")
        
        # Check if we have audio files to add
        audio_dir = "audio_output"
        if os.path.exists(audio_dir):
            audio_files = [f for f in os.listdir(audio_dir) if f.endswith('.wav') or f.endswith('.mp3')]
            if audio_files:
                print(f"\n🔊 Found audio files in {audio_dir}:")
                for audio in audio_files:
                    print(f"   - {audio}")
                print("💡 To add audio, run the main script with audio processing")
    else:
        print(f"\n❌ Failed to merge videos")
        print("💡 Make sure ffmpeg is installed: brew install ffmpeg")

if __name__ == "__main__":
    main()
