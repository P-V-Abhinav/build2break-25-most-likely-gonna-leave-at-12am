"""
VideoAssembler Agent - Step 7 (Final Step)
Combines doodle visuals and audio narration into final 60-second video
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any
import structlog

from pydub import AudioSegment
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

logger = structlog.get_logger(__name__)


class VideoAssembler:
    """Assembles final video from visuals and audio"""
    
    def __init__(self, fps=30, resolution=(1080, 1920)):
        self.fps = fps
        self.width, self.height = resolution
        
        logger.info("VideoAssembler initialized", fps=fps, resolution=resolution)
    
    def assemble(self, script_json_path, visuals_dir=None, audio_path=None, output_path="final_video.mp4"):
        """Assemble complete video from all components"""
        
        print("\n🎬 VideoAssembler: Creating Final Video")
        print("="*60)
        
        # Load script
        with open(script_json_path, 'r') as f:
            script_data = json.load(f)
        
        # Find visual files
        if not visuals_dir:
            visuals_dir = "output_visuals"
        
        if not audio_path:
            audio_path = "output_audio/final_narration.wav"
        
        print(f"\n📂 Inputs:")
        print(f"   Script: {script_json_path}")
        print(f"   Visuals: {visuals_dir}")
        print(f"   Audio: {audio_path}")
        
        # Check if we have the final video from word_visual_generator
        final_video_path = os.path.join(visuals_dir, "final_gemini_video.mp4")
        
        if os.path.exists(final_video_path):
            print(f"\n✅ Found final video: {final_video_path}")
            video_path = final_video_path
        elif not os.path.exists(visuals_dir) or not os.path.isdir(visuals_dir):
            print(f"\n⚠️  No visuals found, generating simple slides...")
            video_path = self._generate_simple_video(script_data, "temp_video.mp4")
        else:
            # Try to find scene videos (alternative format)
            scene_videos = sorted([
                os.path.join(visuals_dir, f)
                for f in os.listdir(visuals_dir)
                if f.startswith('scene_') and f.endswith('.mp4')
            ])
            
            if scene_videos:
                print(f"\n✅ Found {len(scene_videos)} scene videos")
                if os.path.exists(final_video_path):
                    video_path = final_video_path
                else:
                    video_path = self._generate_simple_video(script_data, "temp_video.mp4")
            else:
                print(f"\n⚠️  No scene videos found, generating simple slides...")
                video_path = self._generate_simple_video(script_data, "temp_video.mp4")
        
        # Combine video and audio
        audio_exists = os.path.exists(audio_path)
        
        if audio_exists:
            print(f"\n🔊 Adding audio track...")
            self._add_audio_to_video(video_path, audio_path, output_path)
        else:
            print(f"\n⚠️  No audio found, copying video without audio...")
            import shutil
            shutil.copy(video_path, output_path)
        
        # Add metadata
        self._add_metadata(output_path, script_data)
        
        # Get final stats
        stats = self._get_video_stats(output_path)
        
        print("\n" + "="*60)
        print("✅ VIDEO ASSEMBLY COMPLETE")
        print("="*60)
        print(f"Output: {output_path}")
        print(f"Duration: {stats['duration']:.1f}s")
        print(f"Resolution: {stats['width']}x{stats['height']}")
        print(f"Size: {stats['size_mb']:.1f} MB")
        print(f"Format: {stats['codec']}")
        
        return {
            'output_path': output_path,
            'duration': stats['duration'],
            'size_mb': stats['size_mb']
        }
    
    def _generate_simple_video(self, script_data, output_path):
        """Generate simple slide-based video from script"""
        
        print(f"\n🎞️  Generating simple video from script...")
        
        timeline = script_data.get('timeline', [])
        audio_track = script_data.get('audio_track', {})
        narrations = audio_track.get('narration', [])
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, self.fps, (self.width, self.height))
        
        scene_num = 0
        
        for entry in timeline:
            if entry['type'] == 'scene':
                scene_num += 1
                duration = entry['duration']
                num_frames = int(duration * self.fps)
                
                narration = narrations[scene_num - 1] if scene_num <= len(narrations) else "Scene"
                
                print(f"   Scene {scene_num}: {duration:.1f}s ({num_frames} frames)")
                
                # Create frames for this scene
                for frame_num in range(num_frames):
                    frame = self._create_simple_frame(
                        scene_num,
                        narration,
                        frame_num,
                        num_frames
                    )
                    out.write(frame)
        
        out.release()
        print(f"   ✅ Video generated: {output_path}")
        
        return output_path
    
    def _create_simple_frame(self, scene_num, text, frame_num, total_frames):
        """Create a simple text slide frame"""
        
        # Create white background
        img = np.ones((self.height, self.width, 3), dtype=np.uint8) * 255
        
        # Convert to PIL for text rendering
        pil_img = Image.fromarray(img)
        draw = ImageDraw.Draw(pil_img)
        
        # Try to load a font
        try:
            font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80)
            font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
        except:
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()
        
        # Scene number at top
        scene_text = f"Scene {scene_num}"
        bbox = draw.textbbox((0, 0), scene_text, font=font_large)
        text_width = bbox[2] - bbox[0]
        x = (self.width - text_width) // 2
        draw.text((x, 200), scene_text, fill=(0, 0, 0), font=font_large)
        
        # Narration text (word wrapped)
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = draw.textbbox((0, 0), test_line, font=font_small)
            if bbox[2] - bbox[0] < self.width - 100:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        # Draw text lines
        y = 400
        for line in lines[:10]:  # Max 10 lines
            bbox = draw.textbbox((0, 0), line, font=font_small)
            text_width = bbox[2] - bbox[0]
            x = (self.width - text_width) // 2
            draw.text((x, y), line, fill=(50, 50, 50), font=font_small)
            y += 60
        
        # Progress bar at bottom
        progress = frame_num / total_frames
        bar_width = int((self.width - 100) * progress)
        draw.rectangle(
            [50, self.height - 100, 50 + bar_width, self.height - 80],
            fill=(100, 100, 255)
        )
        
        # Convert back to OpenCV format
        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    def _add_audio_to_video(self, video_path, audio_path, output_path):
        """Combine video and audio using ffmpeg"""
        
        # Verify audio file exists
        if not os.path.exists(audio_path):
            print(f"   ⚠️  Audio file not found: {audio_path}")
            import shutil
            shutil.copy(video_path, output_path)
            return
        
        try:
            # Use ffmpeg to combine video and audio with explicit stream mapping
            cmd = [
                'ffmpeg',
                '-i', video_path,      # Input video
                '-i', audio_path,      # Input audio
                '-map', '0:v:0',       # Map video from first input
                '-map', '1:a:0',       # Map audio from second input
                '-c:v', 'copy',        # Copy video codec (faster, no re-encoding)
                '-c:a', 'aac',         # Encode audio as AAC
                '-b:a', '192k',        # Audio bitrate
                '-shortest',           # Match shortest duration
                '-y',                  # Overwrite output
                output_path
            ]
            
            print(f"   Running ffmpeg command...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"   ✅ Audio added successfully")
                
                # Verify audio is in output
                probe_cmd = ['ffprobe', '-v', 'error', '-show_entries', 
                           'stream=codec_type', '-of', 'csv=p=0', output_path]
                probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
                
                if 'audio' in probe_result.stdout:
                    print(f"   ✅ Audio stream verified in output")
                else:
                    print(f"   ⚠️  Warning: No audio stream detected in output")
            else:
                print(f"   ⚠️  ffmpeg error:")
                print(f"   {result.stderr[:500]}")
                # Try alternative method
                self._add_audio_alternative(video_path, audio_path, output_path)
                
        except FileNotFoundError:
            print(f"   ⚠️  ffmpeg not found, copying video without audio")
            import shutil
            shutil.copy(video_path, output_path)
        except Exception as e:
            print(f"   ⚠️  Error adding audio: {e}")
            import shutil
            shutil.copy(video_path, output_path)
    
    def _add_audio_alternative(self, video_path, audio_path, output_path):
        """Alternative audio merge method if first one fails"""
        print(f"   Trying alternative method...")
        
        try:
            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-i', audio_path,
                '-c:v', 'libx264',
                '-preset', 'fast',
                '-crf', '23',
                '-c:a', 'aac',
                '-b:a', '192k',
                '-shortest',
                '-y',
                output_path + '.temp.mp4'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 and os.path.exists(output_path + '.temp.mp4'):
                os.replace(output_path + '.temp.mp4', output_path)
                print(f"   ✅ Audio added with alternative method")
            else:
                print(f"   ⚠️  Alternative method also failed")
                import shutil
                shutil.copy(video_path, output_path)
        except Exception as e:
            print(f"   ⚠️  Alternative method error: {e}")
            import shutil
            shutil.copy(video_path, output_path)
    
    def _add_metadata(self, video_path, script_data):
        """Add metadata to video"""
        
        title = script_data.get('title', 'Doodle Short')
        
        try:
            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-metadata', f'title={title}',
                '-metadata', 'comment=Generated by PDF to Doodle Shorts',
                '-codec', 'copy',
                '-y',
                video_path + '.temp.mp4'
            ]
            
            subprocess.run(cmd, capture_output=True)
            
            if os.path.exists(video_path + '.temp.mp4'):
                os.replace(video_path + '.temp.mp4', video_path)
                
        except:
            pass  # Metadata is optional
    
    def _get_video_stats(self, video_path):
        """Get video statistics"""
        
        try:
            cap = cv2.VideoCapture(video_path)
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            duration = frame_count / fps if fps > 0 else 0
            
            cap.release()
            
            size_mb = os.path.getsize(video_path) / (1024 * 1024)
            
            return {
                'duration': duration,
                'fps': fps,
                'width': width,
                'height': height,
                'size_mb': size_mb,
                'codec': 'mp4'
            }
            
        except:
            return {
                'duration': 0,
                'fps': 30,
                'width': self.width,
                'height': self.height,
                'size_mb': 0,
                'codec': 'unknown'
            }


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="VideoAssembler - Create Final Video")
    parser.add_argument('script_json', help='Input script JSON')
    parser.add_argument('--visuals', default=None, help='Visuals directory')
    parser.add_argument('--audio', default=None, help='Audio file path')
    parser.add_argument('--output', default='final_video.mp4', help='Output video path')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.script_json):
        print(f"Error: Script file not found: {args.script_json}")
        sys.exit(1)
    
    assembler = VideoAssembler()
    result = assembler.assemble(
        args.script_json,
        args.visuals,
        args.audio,
        args.output
    )
    
    print(f"\n🎉 Success! Your video is ready: {result['output_path']}")
    print(f"\n💡 Next steps:")
    print(f"   - Upload to YouTube Shorts")
    print(f"   - Share on social media")


if __name__ == "__main__":
    main()