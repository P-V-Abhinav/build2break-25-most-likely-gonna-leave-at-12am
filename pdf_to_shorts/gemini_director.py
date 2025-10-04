"""
AI Director - Gemini-powered visual generation
Production-ready, no fallbacks
"""

import json
import requests
import os
from pathlib import Path


class GeminiDirector:
    """Gemini API integration for SVG generation"""
    
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent"
    
    def generate_svg_animation(self, narration_text, duration, scene_number):
        """Generate complete SVG animation code via Gemini"""
        
        prompt = f"""You are a professional whiteboard animation artist. Generate complete SVG code for this narration:

NARRATION: "{narration_text}"
DURATION: {duration} seconds
CANVAS: 1080x1920 pixels (vertical format)

Generate SVG code with:
- ViewBox="0 0 1080 1920"
- White background
- Black stroke animations using stroke-dasharray technique
- Simple, clean line art doodle style
- SMIL animations that complete in {duration} seconds
- Visual metaphor for the concept (not literal text)

Requirements:
- Start with <svg width="1080" height="1920" xmlns="http://www.w3.org/2000/svg">
- End with </svg>
- Use <animate> tags for smooth drawing effect
- All paths should have stroke-dasharray animation from invisible to visible

Output ONLY the SVG code, nothing else."""

        headers = {
            'x-goog-api-key': self.api_key,
            'Content-Type': 'application/json'
        }
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.9,
                "maxOutputTokens": 2048
            }
        }
        
        response = requests.post(self.base_url, headers=headers, json=payload, timeout=30)
        
        if response.status_code != 200:
            raise Exception(f"Gemini API error: {response.status_code} - {response.text}")
        
        result = response.json()
        svg_text = result['candidates'][0]['content']['parts'][0]['text']
        
        # Extract SVG
        start_idx = svg_text.find('<svg')
        end_idx = svg_text.rfind('</svg>') + 6
        
        if start_idx == -1 or end_idx == 5:
            raise Exception("No valid SVG in Gemini response")
        
        return svg_text[start_idx:end_idx]


def generate_all_svgs(script_json_path, api_key, output_dir="gemini_svgs"):
    """Generate SVG for all scenes"""
    
    print("\nGemini Director: Generating SVG Animations")
    print("="*60)
    
    with open(script_json_path, 'r') as f:
        script_data = json.load(f)
    
    Path(output_dir).mkdir(exist_ok=True)
    
    director = GeminiDirector(api_key)
    
    visual_track = script_data.get('visual_track', [])
    narrations = script_data.get('audio_track', {}).get('narration', [])
    
    svg_files = []
    
    for i, (visual, narration) in enumerate(zip(visual_track, narrations), 1):
        duration = visual.get('duration', 8)
        
        print(f"\n  Scene {i}/{len(visual_track)}")
        print(f"  Narration: {narration[:70]}...")
        
        svg_code = director.generate_svg_animation(narration, duration, i)
        
        # Save SVG
        svg_path = os.path.join(output_dir, f"scene_{i:02d}.svg")
        with open(svg_path, 'w') as f:
            f.write(svg_code)
        
        # Save as viewable HTML
        html_path = os.path.join(output_dir, f"scene_{i:02d}.html")
        with open(html_path, 'w') as f:
            f.write(f"""<!DOCTYPE html>
<html><head><style>body{{margin:0;background:#fff;}}</style></head>
<body>{svg_code}</body></html>""")
        
        svg_files.append(svg_path)
        print(f"  Generated: {svg_path}")
    
    print(f"\n  Complete: {len(svg_files)} SVG animations created")
    return output_dir


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python gemini_director.py <script.json> <gemini_api_key>")
        sys.exit(1)
    
    generate_all_svgs(sys.argv[1], sys.argv[2])