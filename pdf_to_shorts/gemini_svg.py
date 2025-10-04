"""
Gemini SVG Generator - Uses Gemini API to generate SVG animations
"""

import json
import requests
import os
import subprocess
from pathlib import Path


GEMINI_API_KEY = "AIzaSyClE_ltlDzUL2CoJxVyZw2y6pohmGQsGko"  # Replace with your actual key


def generate_svg_with_gemini(narration, duration, scene_num):
    """Generate SVG animation code using Gemini API"""
    
    prompt = f"""Generate SVG animation code for a whiteboard doodle.

Narration: "{narration}"
Duration: {duration} seconds

Create complete SVG code with:
- Dimensions: width="1080" height="1920"
- White background
- Black stroke animations
- Use stroke-dasharray for drawing effect
- SMIL <animate> tags
- Total animation duration: {duration}s
- Simple visual metaphor for the concept

Output ONLY the SVG code, starting with <svg and ending with </svg>."""
    
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent"
    
    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json"
    }
    
    data = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }
    
    response = requests.post(url, headers=headers, json=data, timeout=30)
    
    if response.status_code != 200:
        raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
    
    result = response.json()
    svg_text = result['candidates'][0]['content']['parts'][0]['text']
    
    # Extract SVG code
    start = svg_text.find('<svg')
    end = svg_text.rfind('</svg>') + 6
    
    if start == -1 or end == 5:
        raise Exception("No valid SVG in response")
    
    return svg_text[start:end]


def process_script_to_svgs(script_json_path, output_dir="gemini_svgs"):
    """Generate SVG for all scenes in script"""
    
    print("\n🧠 Gemini SVG Generator")
    print("="*60)
    
    with open(script_json_path, 'r') as f:
        script_data = json.load(f)
    
    Path(output_dir).mkdir(exist_ok=True)
    
    visual_track = script_data.get('visual_track', [])
    narrations = script_data.get('audio_track', {}).get('narration', [])
    
    print(f"\nGenerating {len(visual_track)} SVG animations...")
    
    for i, (visual_scene, narration) in enumerate(zip(visual_track, narrations), 1):
        duration = visual_scene.get('duration', 8)
        
        print(f"\n  Scene {i}: Calling Gemini API...")
        
        svg_code = generate_svg_with_gemini(narration, duration, i)
        
        # Save SVG
        svg_path = os.path.join(output_dir, f"scene_{i:02d}.svg")
        with open(svg_path, 'w') as f:
            f.write(svg_code)
        
        print(f"    ✅ Saved: {svg_path}")
    
    print(f"\n✅ All SVGs generated in: {output_dir}/")
    return output_dir


def convert_svgs_to_videos(svg_dir, output_dir="svg_videos", fps=30):
    """Convert SVG files to MP4 videos"""
    
    print("\n🎬 Converting SVGs to Videos")
    print("="*60)
    
    Path(output_dir).mkdir(exist_ok=True)
    
    svg_files = sorted([f for f in os.listdir(svg_dir) if f.endswith('.svg')])
    
    for svg_file in svg_files:
        svg_path = os.path.join(svg_dir, svg_file)
        png_path = svg_path.replace('.svg', '.png')
        video_path = os.path.join(output_dir, svg_file.replace('.svg', '.mp4'))
        
        print(f"\n  {svg_file}:")
        
        # SVG -> PNG (high quality)
        cmd = ['inkscape', svg_path, '--export-type=png',
               f'--export-filename={png_path}', 
               '--export-width=1080', '--export-height=1920']
        subprocess.run(cmd, capture_output=True, check=True)
        print(f"    Rendered to PNG")
        
        # PNG -> Video with animation
        cmd = ['ffmpeg', '-loop', '1', '-i', png_path,
               '-vf', f'scale=1080:1920,zoompan=z=\'min(zoom+0.0015,1.2)\':d={8*fps}:s=1080x1920:fps={fps}',
               '-t', '8', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-y', video_path]
        subprocess.run(cmd, capture_output=True, check=True)
        print(f"    Created video: {video_path}")
        
        os.unlink(png_path)
    
    # Combine all videos
    concat_file = os.path.join(output_dir, 'concat_list.txt')
    with open(concat_file, 'w') as f:
        for svg_file in svg_files:
            video_file = os.path.join(output_dir, svg_file.replace('.svg', '.mp4'))
            f.write(f"file '{os.path.abspath(video_file)}'\n")
    
    final_path = os.path.join(output_dir, "final_gemini_video.mp4")
    cmd = ['ffmpeg', '-f', 'concat', '-safe', '0', '-i', concat_file,
           '-c', 'copy', '-y', final_path]
    subprocess.run(cmd, capture_output=True, check=True)
    
    os.unlink(concat_file)
    
    print(f"\n✅ Final video: {final_path}")
    return final_path


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python gemini_svg.py <script.json>")
        sys.exit(1)
    
    # Generate SVGs
    svg_dir = process_script_to_svgs(sys.argv[1])
    
    # Convert to videos
    convert_svgs_to_videos(svg_dir)