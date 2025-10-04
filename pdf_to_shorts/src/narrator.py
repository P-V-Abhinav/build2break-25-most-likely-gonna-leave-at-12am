"""
Narrator - Audio generation with gTTS
"""

import os
import json
from pathlib import Path
from gtts import gTTS
from pydub import AudioSegment


def generate_audio(script_json_path, output_dir="audio_output"):
    """Generate complete audio track"""
    
    print("\n🎤 Narrator: Generating Audio")
    print("="*60)
    
    with open(script_json_path, 'r') as f:
        script_data = json.load(f)
    
    Path(output_dir).mkdir(exist_ok=True)
    
    narrations = script_data.get('audio_track', {}).get('narration', [])
    timings = script_data.get('audio_track', {}).get('timing', [])
    total_duration = script_data.get('duration', 60)
    
    print(f"\nGenerating {len(narrations)} audio clips...")
    
    audio_clips = []
    
    for i, (narration, timing) in enumerate(zip(narrations, timings), 1):
        clip_path = os.path.join(output_dir, f"clip_{i:02d}.mp3")
        
        print(f"  Scene {i}: {narration[:50]}...")
        
        tts = gTTS(text=narration, lang='en', slow=False)
        tts.save(clip_path)
        
        audio = AudioSegment.from_mp3(clip_path)
        audio_clips.append({
            'audio': audio,
            'start_ms': int(timing['start'] * 1000)
        })
        
        print(f"    Duration: {len(audio)/1000:.1f}s")
    
    # Combine with timing
    combined = AudioSegment.silent(duration=int(total_duration * 1000))
    
    for clip_info in audio_clips:
        combined = combined.overlay(clip_info['audio'], position=clip_info['start_ms'])
    
    final_path = os.path.join(output_dir, "final_narration.wav")
    combined.export(final_path, format='wav')
    
    print(f"\n✅ Final audio: {final_path}")
    print(f"   Duration: {len(combined)/1000:.1f}s")
    
    return final_path


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python narrator.py <script.json>")
        sys.exit(1)
    
    generate_audio(sys.argv[1])