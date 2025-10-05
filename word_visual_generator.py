#!/usr/bin/env python3
"""
Word Visual Generator V2
- Uses fontTools to extract REAL letter coordinates
- Uses Gemini only for random background doodles
"""

import os
import sys
import json
import subprocess
import random
from pathlib impo                setTimeout(() => {
                    const stroke = getStroke(coords, {
                        size: 8,
                        thinning: 0.9,
                        smoothing: 0.8,
                        streamline: 0.6
                    });
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 500;
                    
                    // Colorful styling
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = '1';uests
from playwright.sync_api imp                setTimeout(() => {
                    const stroke = getStroke(coords, {
                        size: 16,
                        thinning: 0.8,
                        smoothing: 0.6,
                        streamline: 0.4,
                        simulatePressure: true
                    });
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 1000;
                    
                    // Colorful letter styling
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = '2';

from handwritten_letter_generat                setTimeout(() => {
                    const stroke = getStroke(coords, {
                        size: 8,
                        thinning: 0.9,
                        smoothing: 0.8,
                        streamline: 0.6
                    });
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 500;
                    
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = '1';ttenLetterGenerator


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
            # Spacing must be larger than letter width to avoid overlap
            # Average letter width is ~0.6 * scale, add 40% buffer
            letter_spacing = int(letter_scale * 1.0)  # 100% of scale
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
        # First letter takes half scale, last letter takes half scale, middle letters take full spacing
        total_width = letter_scale + (word_length - 1) * letter_spacing
        
        # If still too wide, scale down proportionally
        max_width = canvas_width - 100  # 50px margin on each side
        if total_width > max_width:
            scale_factor = max_width / total_width
            letter_scale = int(letter_scale * scale_factor)
            letter_spacing = int(letter_spacing * scale_factor)
            total_width = int(max_width)
        
        # Ensure minimum spacing to prevent overlap (at least 70% of letter scale)
        min_spacing = int(letter_scale * 0.7)
        if letter_spacing < min_spacing:
            letter_spacing = min_spacing
            # Recalculate total width with new spacing
            total_width = letter_scale + (word_length - 1) * letter_spacing
            # If now too wide, reduce letter scale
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
        max_height = canvas_height - 200  # 100px margin top and bottom
        if letter_scale > max_height:
            letter_scale = max_height
        
        letter_paths = []
        
        for i, letter in enumerate(word):
            # Position each letter with proper spacing
            x = start_x + (i * letter_spacing) + letter_scale // 2
            path = self.generator.get_letter(letter, x, center_y, letter_scale)
            
            letter_paths.append({
                'letter': letter,
                'path': path
            })
        
        print(f"    Word '{word}': {word_length} letters, scale={letter_scale}, spacing={letter_spacing}, total_width={total_width}px")
        
        return letter_paths


class WordAnimator:
    
    def __init__(self):
        self.width = 1080
        self.height = 1920
        self.path_extractor = HandwrittenPathExtractor()
    
    def generate_from_script(self, script_json_path, output_dir="output_visuals"):
        """Generate word animation with background doodles"""
        
        print("\nWord Animator V2 - Real Font + Gemini Doodles")
        print("="*60)
        
        with open(script_json_path) as f:
            script_data = json.load(f)
        
        Path(output_dir).mkdir(exist_ok=True)
        
        visual_track = script_data.get('visual_track', [])
        
        # Generate data for each word
        all_word_data = []
        
        for scene in visual_track:
            word = scene.get('word', 'WORD')
            duration = scene.get('duration', 10)
            narration = script_data.get('audio_track', {}).get('narration', [])[scene['scene']-1] if 'scene' in scene else ""
            
            print(f"\nScene {scene['scene']}: '{word}'")
            
            # Extract real letter paths from handwriting generator
            print(f"  Extracting handwritten paths...")
            letter_paths = self.path_extractor.extract_word_paths(word)
            print(f"  Got {len(letter_paths)} letters")
            
            # Generate background doodles with Gemini
            print(f"  Generating random doodles with Gemini...")
            background_doodles = self._generate_random_doodles_with_gemini(word)
            print(f"  Got {len(background_doodles)} doodle paths")
            
            all_word_data.append({
                'word': word,
                'duration': duration,
                'letter_paths': letter_paths,
                'background_doodles': background_doodles
            })
        
        # Create HTML animation
        total_duration = sum(w['duration'] for w in all_word_data)
        html_path = self._create_html(all_word_data, total_duration, output_dir)
        
        # Record video
        final_video = self._record_video(html_path, total_duration, output_dir)
        
        print(f"\nFINAL VIDEO: {final_video}")
        return final_video
    
    def _create_html(self, all_word_data, total_duration, output_dir):
        """Create HTML with word + doodle animations"""
        
        timeline = []
        current_time = 0
        
        for word_data in all_word_data:
            # Assign random colors to elements
            doodle_colors = [self._random_color() for _ in word_data['background_doodles']]
            letter_colors = [self._random_color() for _ in word_data['letter_paths']]
            
            timeline.append({
                'start_time': current_time,
                'duration': word_data['duration'],
                'word': word_data['word'],
                'letter_paths': word_data['letter_paths'],
                'letter_colors': letter_colors,
                'background_doodles': word_data['background_doodles'],
                'doodle_colors': doodle_colors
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
            
            const numDoodles = wordScene.background_doodles.length;
            const numLetters = wordScene.letter_paths.length;
            const totalElements = numDoodles + numLetters;
            
            // Distribute all animations across scene duration
            const elementDuration = sceneDuration / totalElements;
            let elementIndex = 0;
            
            // PHASE 1: Animate doodles (mixed with letters for variety)
            // Draw some doodles first (30% of doodles)
            const initialDoodleCount = Math.ceil(numDoodles * 0.3);
            
            for (let i = 0; i < initialDoodleCount && i < numDoodles; i++) {{
                const coords = wordScene.background_doodles[i];
                const color = wordScene.doodle_colors[i];
                const elementDelay = sceneStart + (elementIndex * elementDuration);
                elementIndex++;
                
                setTimeout(() => {{
                    const stroke = getStroke(coords, {{
                        size: 35,
                        thinning: 0.4,
                        smoothing: 0.7,
                        streamline: 0.6
                    }});
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 500;
                    
                    // Colorful styling
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = '5';
                    path.style.strokeLinecap = 'round';
                    path.style.strokeLinejoin = 'round';
                    path.style.strokeDasharray = length;
                    path.style.strokeDashoffset = length;
                    path.style.opacity = '0';
                    
                    canvas.appendChild(path);
                    
                    // Animate drawing
                    setTimeout(() => {{
                        path.style.transition = 'opacity 0.2s ease';
                        path.style.opacity = '0.8';
                        
                        setTimeout(() => {{
                            path.style.transition = `stroke-dashoffset ${{elementDuration / 1000}}s ease-out`;
                            path.style.strokeDashoffset = 0;
                            
                            // Subtle fill after drawing
                            setTimeout(() => {{
                                path.style.transition = 'fill 0.3s ease';
                                path.style.fill = color + '20';  // 20% opacity
                            }}, elementDuration * 0.7);
                        }}, 100);
                    }}, 50);
                }}, elementDelay);
            }}
            
            // PHASE 2: Draw letters (main content)
            wordScene.letter_paths.forEach((letterData, letterIdx) => {{
                const coords = letterData.path;
                const color = wordScene.letter_colors[letterIdx];
                const elementDelay = sceneStart + (elementIndex * elementDuration);
                elementIndex++;
                
                setTimeout(() => {{
                    const stroke = getStroke(coords, {{
                        size: 50,
                        thinning: 0.6,
                        smoothing: 0.5,
                        streamline: 0.5,
                        simulatePressure: true
                    }});
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 1000;
                    
                    // Colorful letter styling
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = '10';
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
                            
                            // Fill after drawing
                            setTimeout(() => {{
                                path.style.transition = 'fill 0.4s ease';
                                path.style.fill = color;
                            }}, elementDuration * 0.7);
                        }}, 100);
                    }}, 50);
                }}, elementDelay);
            }});
            
            // PHASE 3: Draw remaining doodles (background accents)
            for (let i = initialDoodleCount; i < numDoodles; i++) {{
                const coords = wordScene.background_doodles[i];
                const color = wordScene.doodle_colors[i];
                const elementDelay = sceneStart + (elementIndex * elementDuration);
                elementIndex++;
                
                setTimeout(() => {{
                    const stroke = getStroke(coords, {{
                        size: 35,
                        thinning: 0.4,
                        smoothing: 0.7,
                        streamline: 0.6
                    }});
                    
                    const pathData = getSvgPathFromStroke(stroke);
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('d', pathData);
                    
                    const length = path.getTotalLength ? path.getTotalLength() : 500;
                    
                    path.style.fill = 'none';
                    path.style.stroke = color;
                    path.style.strokeWidth = '5';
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
            
            // PHASE 4: Clear for next word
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
        
        html_path = os.path.join(output_dir, "word_animation.html")
        with open(html_path, 'w') as f:
            f.write(html)
        
        print(f"\nHTML created: {html_path}")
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
            
            # Extract JSON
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
        
        video_path = os.path.join(output_dir, "final_gemini_video.mp4")
        temp_dir = os.path.join(output_dir, "recording_temp")
        Path(temp_dir).mkdir(exist_ok=True)
        
        print(f"\nRecording {total_duration:.1f}s animation...")
        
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
        
        print(f"Video saved: {video_path}")
        return video_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python word_visual_generator_v2.py <script.json>")
        sys.exit(1)
    
    animator = WordAnimator()
    animator.generate_from_script(sys.argv[1])