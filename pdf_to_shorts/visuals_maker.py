"""
Gemini Visual Enhancer - Integrated into existing pipeline
"""

import json
import requests


class GeminiVisualEnhancer:
    """Uses Gemini to generate better visual descriptions"""
    
    def __init__(self):
        # Hardcoded API key for hackathon demo
        self.api_key = "AIzaSyClE_ltlDzUL2CoJxVyZw2y6pohmGQsGko"  # Replace with your actual key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent"
    
    def enhance_visual_description(self, scene_narration, original_visual):
        """Get enhanced visual from Gemini"""
        
        prompt = f"""Create a visual description for whiteboard animation.

Narration: "{scene_narration}"

Respond with ONE sentence describing a simple black and white doodle that represents this concept visually. Use metaphors, not literal text.

Example: "A lightbulb with radiating lines turning on, representing innovation"

Your visual description:"""
        
        try:
            headers = {
                'x-goog-api-key': self.api_key,
                'Content-Type': 'application/json'
            }
            
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }]
            }
            
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                enhanced = result['candidates'][0]['content']['parts'][0]['text'].strip()
                # Clean up response
                enhanced = enhanced.replace('"', '').replace('\n', ' ')
                return enhanced if len(enhanced) < 200 else original_visual
            else:
                print(f"      Gemini API error: {response.status_code}")
                return original_visual
                
        except Exception as e:
            print(f"      Gemini failed: {e}")
            return original_visual


def enhance_script_visuals(script_json_path):
    """Enhance visuals in existing script"""
    
    print("\n🧠 Enhancing visuals with Gemini AI...")
    
    with open(script_json_path, 'r') as f:
        script_data = json.load(f)
    
    enhancer = GeminiVisualEnhancer()
    
    visual_track = script_data.get('visual_track', [])
    narrations = script_data.get('audio_track', {}).get('narration', [])
    
    for i, (visual_scene, narration) in enumerate(zip(visual_track, narrations), 1):
        original = visual_scene.get('description', '')
        
        print(f"   Scene {i}/{len(visual_track)}: Consulting Gemini...")
        enhanced = enhancer.enhance_visual_description(narration, original)
        
        if enhanced != original:
            visual_scene['description'] = enhanced
            visual_scene['original_description'] = original
            print(f"      ✅ {enhanced[:60]}...")
    
    # Save enhanced script
    enhanced_path = script_json_path.replace('.json', '_enhanced.json')
    with open(enhanced_path, 'w') as f:
        json.dump(script_data, f, indent=2)
    
    print(f"\n   ✅ Enhanced script: {enhanced_path}")
    return enhanced_path


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python gemini_visual_enhancer.py directed_script_xxx.json")
        sys.exit(1)
    
    enhance_script_visuals(sys.argv[1])