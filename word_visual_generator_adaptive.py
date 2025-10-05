#!/usr/bin/env python3
"""
Enhanced Word Visual Generator V3 - With Adaptive Stroke Thickness
Fixes the excessive thickness issue with dynamic scaling based on content
"""

import os
import sys
import json
import subprocess
import random
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright

from handwritten_letter_generator import HandwrittenLetterGenerator


GEMINI_API_KEY = "AIzaSyClE_ltlDzUL2CoJxVyZw2y6pohmGQsGko"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"


class HandwrittenPathExtractor:
    """Generate handwritten letter paths algorithmically"""
    
    def __init__(self):
        self.generator = HandwrittenLetterGenerator(jitter=5)
        print(f"Handwritten letter generator initialized")
    
    def extract_word_paths(self, word, canvas_width=1080, canvas_height=1920):
        """Generate paths for entire word, properly centered and scaled to fit"""
        
        word_length = len(word)
        
        # Adaptive sizing based on word length
        if word_length <= 3:
            letter_scale = 280
            letter_spacing = int(letter_scale * 1.0)
        elif word_length <= 5:
            letter_scale = 220
            letter_spacing = int(letter_scale * 1.0)
        elif word_length <= 7:
            letter_scale = 180
            letter_spacing = int(letter_scale * 0.95)
        else:
            letter_scale = 150
            letter_spacing = int(letter_scale * 0.9)
        
        # Calculate total width needed
        total_width = letter_scale + (word_length - 1) * letter_spacing
        
        # If still too wide, scale down proportionally
        max_width = canvas_width - 100
        if total_width > max_width:
            scale_factor = max_width / total_width
            letter_scale = int(letter_scale * scale_factor)
            letter_spacing = int(letter_spacing * scale_factor)
            total_width = int(max_width)
        
        # Ensure minimum spacing to prevent overlap
        min_spacing = int(letter_scale * 0.7)
        if letter_spacing < min_spacing:
            letter_spacing = min_spacing
            total_width = letter_scale + (word_length - 1) * letter_spacing
            if total_width > max_width:
                scale_factor = max_width / total_width
                letter_scale = int(letter_scale * scale_factor)
                letter_spacing = int(letter_spacing * scale_factor)
                total_width = int(max_width)
        
        # Center horizontally
        start_x = (canvas_width - total_width) // 2
        
        # Center vertically with safety margins
        center_y = canvas_height // 2
        
        # Ensure letter doesn't go off top/bottom
        max_height = canvas_height - 200
        if letter_scale > max_height:
            letter_scale = max_height
        
        letter_paths = []
        
        for i, letter in enumerate(word):
            x = start_x + (i * letter_spacing) + letter_scale // 2
            path = self.generator.get_letter(letter, x, center_y, letter_scale)
            
            letter_paths.append({
                'letter': letter,
                'path': path,
                'scale': letter_scale  # Include scale for adaptive stroke sizing
            })
        
        print(f"    Word '{word}': {word_length} letters, scale={letter_scale}, spacing={letter_spacing}, total_width={total_width}px")
        
        return letter_paths


class AdaptiveWordAnimator:
    
    def __init__(self):
        self.width = 1080
        self.height = 1920
        self.path_extractor = HandwrittenPathExtractor()
    
    def calculate_optimal_stroke_size(self, letter_scale, word_length):
        """Calculate optimal stroke size based on letter scale and word length"""
        # Base size is 6% of letter scale (was causing 50px+ thickness before)
        base_size = max(6, letter_scale * 0.06)
        
        # Reduce for longer words to maintain readability
        length_factor = max(0.7, 1 - (word_length - 3) * 0.04)
        
        return round(base_size * length_factor)
    
    def get_responsive_stroke_width(self, canvas_width):
        """Get CSS stroke width responsive to canvas size"""
        return max(1, round(canvas_width / 720))  # Scale with canvas
    
    def generate_from_script(self, script_json_path, output_dir="output_visuals"):
        """Generate word animation with adaptive stroke thickness"""
        
        print("\nAdaptive Word Animator V3 - Optimized Stroke Thickness")
        print("="*60)
        
        with open(script_json_path) as f:
            script_data = json.load(f)
        
        Path(output_dir).mkdir(exist_ok=True)
        
        visual_track = script_data.get('visual_track', [])
        all_word_data = []
        
        for scene in visual_track:
            word = scene.get('word', 'WORD')
            duration = scene.get('duration', 10)
            
            print(f"\nScene {scene['scene']}: '{word}'")
            
            # Extract letter paths with scale information
            letter_paths = self.path_extractor.extract_word_paths(word)
            
            # Calculate adaptive stroke parameters
            avg_scale = sum(lp['scale'] for lp in letter_paths) / len(letter_paths)
            letter_stroke_size = self.calculate_optimal_stroke_size(avg_scale, len(word))
            letter_stroke_width = self.get_responsive_stroke_width(self.width)
            
            # Doodle strokes should be thinner than letters
            doodle_stroke_size = max(4, letter_stroke_size * 0.5)
            doodle_stroke_width = max(1, letter_stroke_width - 1)
            
            print(f"  Adaptive strokes - Letters: size={letter_stroke_size}, width={letter_stroke_width}")
            print(f"                   - Doodles: size={doodle_stroke_size}, width={doodle_stroke_width}")
            
            # Generate background doodles
            background_doodles = self._generate_random_doodles_with_gemini(word)
            
            all_word_data.append({
                'word': word,
                'duration': duration,
                'letter_paths': letter_paths,
                'background_doodles': background_doodles,
                'stroke_config': {
                    'letter_size': letter_stroke_size,
                    'letter_width': letter_stroke_width,
                    'doodle_size': doodle_stroke_size,
                    'doodle_width': doodle_stroke_width
                }
            })
        
        # Create HTML animation with adaptive strokes
        total_duration = sum(w['duration'] for w in all_word_data)
        html_path = self._create_adaptive_html(all_word_data, total_duration, output_dir)
        
        # Record video
        final_video = self._record_video(html_path, total_duration, output_dir)
        
        print(f"\nFINAL VIDEO (OPTIMIZED THICKNESS): {final_video}")
        return final_video
    
    def _create_adaptive_html(self, all_word_data, total_duration, output_dir):
        """Create HTML with adaptive stroke sizing"""
        
        timeline = []
        current_time = 0
        
        for word_data in all_word_data:
            doodle_colors = [self._random_color() for _ in word_data['background_doodles']]
            letter_colors = [self._random_color() for _ in word_data['letter_paths']]
            
            timeline.append({
                'start_time': current_time,
                'duration': word_data['duration'],
                'word': word_data['word'],
                'letter_paths': word_data['letter_paths'],
                'letter_colors': letter_colors,
                'background_doodles': word_data['background_doodles'],
                'doodle_colors': doodle_colors,
                'stroke_config': word_data['stroke_config']
            })
            current_time += word_data['duration']
        
        js_timeline = json.dumps(timeline)
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        * {{ margin: 0; padding: 0; }}
        body {{ background: #ffffff; overflow: hidden; }}
        #canvas {{ display: block; }}
    </style>
</head>
<body>
    <svg id="canvas" width="1080" height="1920"></svg>
    
    <script type="module">
        import {{ getStroke }} from 'https://cdn.skypack.dev/perfect-freehand@1.2.0';
        
        function getSvgPathFromStroke(stroke) {{
            if (!stroke.length) return "";
            const d = stroke.reduce(
                (acc, [x0, y0], i, arr) => {{
                    const [x1, y1] = arr[(i + 1) % arr.length];
                    acc.push(x0, y0, (x0 + x1) / 2, (y0 + y1) / 2);
                    return acc;
                }},
                ["M", ...stroke[0], "Q"]
            );
            d.push("Z");
            return d.join(" ");
        }}
        
        const canvas = document.getElementById('canvas');
        const timeline = {js_timeline};
        
        timeline.forEach((wordScene, sceneIdx) => {{
            const sceneStart = wordScene.start_time * 1000;
            const sceneDuration = wordScene.duration * 1000;
            const strokeConfig = wordScene.stroke_config;
            
            const numDoodles = wordScene.background_doodles.length;
            const numLetters = wordScene.letter_paths.length;
            const totalElements = numDoodles + numLetters;
            
            const elementDuration = sceneDuration / totalElements;
            let elementIndex = 0;
            
            // Initial doodles with adaptive sizing
            const initialDoodleCount = Math.ceil(numDoodles * 0.3);
            
            for (let i = 0; i < initialDoodleCount && i < numDoodles; i++) {{
                const coords = wordScene.background_doodles[i];
                const color = wordScene.doodle_colors[i];
                const elementDelay = sceneStart + (elementIndex * elementDuration);
                elementIndex++;
                
                setTimeout(() => {{
                    const stroke = getStroke(coords, {{
                        size: strokeConfig.doodle_size,
                        thinning: 0.9,
                        smoothing: 0.8,
                        streamline: 0.6
                    }});
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 500;
                    
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = strokeConfig.doodle_width + 'px';
                    path.style.strokeLinecap = 'round';
                    path.style.strokeLinejoin = 'round';
                    path.style.strokeDasharray = length;
                    path.style.strokeDashoffset = length;
                    path.style.opacity = '0';
                    
                    canvas.appendChild(path);
                    
                    setTimeout(() => {{
                        path.style.transition = 'opacity 0.2s ease';
                        path.style.opacity = '0.8';
                        
                        setTimeout(() => {{
                            path.style.transition = `stroke-dashoffset ${{elementDuration / 1000}}s ease-out`;
                            path.style.strokeDashoffset = 0;
                            
                            setTimeout(() => {{
                                path.style.transition = 'fill 0.3s ease';
                                path.style.fill = color + '20';
                            }}, elementDuration * 0.7);
                        }}, 100);
                    }}, 50);
                }}, elementDelay);
            }}
            
            // Letters with adaptive sizing
            wordScene.letter_paths.forEach((letterData, letterIdx) => {{
                const coords = letterData.path;
                const color = wordScene.letter_colors[letterIdx];
                const elementDelay = sceneStart + (elementIndex * elementDuration);
                elementIndex++;
                
                setTimeout(() => {{
                    const stroke = getStroke(coords, {{
                        size: strokeConfig.letter_size,
                        thinning: 0.8,
                        smoothing: 0.6,
                        streamline: 0.4,
                        simulatePressure: true
                    }});
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 1000;
                    
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = strokeConfig.letter_width + 'px';
                    path.style.strokeLinecap = 'round';
                    path.style.strokeLinejoin = 'round';
                    path.style.strokeDasharray = length;
                    path.style.strokeDashoffset = length;
                    path.style.opacity = '0';
                    
                    canvas.appendChild(path);
                    
                    setTimeout(() => {{
                        path.style.transition = 'opacity 0.2s ease';
                        path.style.opacity = '1';
                        
                        setTimeout(() => {{
                            path.style.transition = `stroke-dashoffset ${{elementDuration / 1000}}s ease-out`;
                            path.style.strokeDashoffset = 0;
                            
                            setTimeout(() => {{
                                path.style.transition = 'fill 0.4s ease';
                                path.style.fill = color;
                            }}, elementDuration * 0.7);
                        }}, 100);
                    }}, 50);
                }}, elementDelay);
            }});
            
            // Remaining doodles
            for (let i = initialDoodleCount; i < numDoodles; i++) {{
                const coords = wordScene.background_doodles[i];
                const color = wordScene.doodle_colors[i];
                const elementDelay = sceneStart + (elementIndex * elementDuration);
                elementIndex++;
                
                setTimeout(() => {{
                    const stroke = getStroke(coords, {{
                        size: strokeConfig.doodle_size,
                        thinning: 0.9,
                        smoothing: 0.8,
                        streamline: 0.6
                    }});
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 500;
                    
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = strokeConfig.doodle_width + 'px';
                    path.style.strokeLinecap = 'round';
                    path.style.strokeLinejoin = 'round';
                    path.style.strokeDasharray = length;
                    path.style.strokeDashoffset = length;
                    path.style.opacity = '0';
                    
                    canvas.appendChild(path);
                    
                    setTimeout(() => {{
                        path.style.transition = 'opacity 0.2s ease';
                        path.style.opacity = '0.8';
                        
                        setTimeout(() => {{
                            path.style.transition = `stroke-dashoffset ${{elementDuration / 1000}}s ease-out`;
                            path.style.strokeDashoffset = 0;
                            
                            setTimeout(() => {{
                                path.style.transition = 'fill 0.3s ease';
                                path.style.fill = color + '20';
                            }}, elementDuration * 0.7);
                        }}, 100);
                    }}, 50);
                }}, elementDelay);
            }}
            
            // Clear for next word
            if (sceneIdx < timeline.length - 1) {{
                setTimeout(() => {{
                    const allPaths = canvas.querySelectorAll('path');
                    allPaths.forEach(p => {{
                        p.style.transition = 'opacity 0.5s ease';
                        p.style.opacity = '0';
                    }});
                    
                    setTimeout(() => {{
                        canvas.innerHTML = '';
                    }}, 500);
                }}, sceneStart + sceneDuration - 500);
            }}
        }});
    </script>
</body>
</html>"""
        
        html_path = os.path.join(output_dir, "adaptive_word_animation.html")
        with open(html_path, 'w') as f:
            f.write(html)
        
        print(f"\nAdaptive HTML created: {html_path}")
        return html_path
    
    def _generate_random_doodles_with_gemini(self, word):
        """Use Gemini to generate random colorful doodles"""
        
        prompt = f"""Generate 3-5 small random doodles as coordinate paths.

Canvas: 1080x1920 pixels (9:16 vertical format)

Create fun shapes: stars, hearts, spirals, arrows, clouds, flowers, squiggles.

Each doodle should have 8-15 coordinate points.

Place them in corners or edges (not in center).

Output ONLY valid JSON:
{{
  "doodles": [
    [[x1, y1], [x2, y2], ...],
    [[x1, y1], [x2, y2], ...]
  ]
}}"""

        headers = {
            'x-goog-api-key': GEMINI_API_KEY,
            'Content-Type': 'application/json'
        }
        
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.8,
                "maxOutputTokens": 4096
            }
        }
        
        try:
            response = requests.post(GEMINI_URL, headers=headers, json=payload, timeout=40)
            
            if response.status_code != 200:
                print(f"    API Error: {response.status_code}")
                return self._fallback_doodles()
            
            result = response.json()
            text = result['candidates'][0]['content']['parts'][0]['text']
            
            start = text.find('{')
            end = text.rfind('}') + 1
            
            if start == -1 or end == 0:
                print("    No JSON found, using fallback")
                return self._fallback_doodles()
            
            data = json.loads(text[start:end])
            doodles = data.get('doodles', [])
            
            if not doodles:
                return self._fallback_doodles()
            
            print(f"    Generated {len(doodles)} doodles with Gemini")
            return doodles
            
        except Exception as e:
            print(f"    Error: {e}")
            return self._fallback_doodles()
    
    def _fallback_doodles(self):
        """Generate simple fallback doodles if Gemini fails"""
        import math
        
        doodles = []
        
        # Simple star in top-left
        star = []
        cx, cy = 150, 250
        for i in range(10):
            angle = i * math.pi / 5
            r = 30 if i % 2 == 0 else 15
            x = cx + r * math.cos(angle)
            y = cy + r * math.sin(angle)
            star.append([x, y])
        doodles.append(star)
        
        # Simple circle in top-right
        circle = []
        cx, cy = 940, 250
        for i in range(12):
            angle = i / 12 * 2 * math.pi
            x = cx + 25 * math.cos(angle)
            y = cy + 25 * math.sin(angle)
            circle.append([x, y])
        doodles.append(circle)
        
        # Simple zigzag in bottom
        zigzag = []
        for i in range(8):
            x = 120 + i * 15
            y = 1650 + (30 if i % 2 == 0 else 0)
            zigzag.append([x, y])
        doodles.append(zigzag)
        
        return doodles
    
    def _random_color(self):
        """Generate a random vibrant color"""
        colors = [
            '#FF6B6B',  # Red
            '#4ECDC4',  # Teal
            '#45B7D1',  # Blue
            '#FFA07A',  # Light Salmon
            '#98D8C8',  # Mint
            '#F7DC6F',  # Yellow
            '#BB8FCE',  # Purple
            '#85C1E2',  # Sky Blue
            '#F8B739',  # Orange
            '#52B788',  # Green
            '#E63946',  # Crimson
            '#457B9D',  # Steel Blue
            '#F72585',  # Pink
            '#4CC9F0',  # Cyan
        ]
        return random.choice(colors)
    
    def _record_video(self, html_path, total_duration, output_dir):
        """Record animation as video"""
        
        video_path = os.path.join(output_dir, "final_optimized_video.mp4")
        temp_dir = os.path.join(output_dir, "recording_temp")
        Path(temp_dir).mkdir(exist_ok=True)
        
        print(f"\nRecording {total_duration:.1f}s optimized animation...")
        
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(
                viewport={'width': 1080, 'height': 1920},
                record_video_dir=temp_dir,
                record_video_size={'width': 1080, 'height': 1920}
            )
            
            page = context.new_page()
            page.goto(f'file://{os.path.abspath(html_path)}')
            page.wait_for_timeout(int(total_duration * 1000) + 2000)
            
            page.close()
            context.close()
            browser.close()
        
        # Convert to MP4
        webm = list(Path(temp_dir).glob('*.webm'))[0]
        
        subprocess.run([
            'ffmpeg', '-i', str(webm),
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',
            '-pix_fmt', 'yuv420p',
            '-movflags', '+faststart',
            '-y', video_path
        ], capture_output=True, check=True)
        
        import shutil
        shutil.rmtree(temp_dir)
        
        print(f"Optimized video saved: {video_path}")
        return video_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python word_visual_generator_adaptive.py <script.json>")
        print("This version uses adaptive stroke thickness for better readability")
        sys.exit(1)
    
    animator = AdaptiveWordAnimator()
    animator.generate_from_script(sys.argv[1])