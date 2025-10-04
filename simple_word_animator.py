#!/usr/bin/env python3
"""
Simple Word Animator - Extract key words and animate them being drawn
"""

import os
import sys
import json
import requests
from pathlib import Path
import fitz  # PyMuPDF


GEMINI_API_KEY = "AIzaSyClE_ltlDzUL2CoJxVyZw2y6pohmGQsGko"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"


def extract_text_from_pdf(pdf_path, max_pages=20):
    """Extract text from PDF"""
    print(f"\nExtracting text from: {pdf_path}")
    
    doc = fitz.open(pdf_path)
    text_parts = []
    
    num_pages = min(len(doc), max_pages)
    
    for page_num in range(num_pages):
        page = doc[page_num]
        page_text = page.get_text("text")
        if page_text.strip():
            text_parts.append(page_text)
    
    doc.close()
    
    full_text = "\n\n".join(text_parts)
    print(f"Extracted: {len(full_text)} characters")
    
    return full_text


def extract_key_words_with_gemini(pdf_text, num_scenes=5):
    """Extract one key word per scene using Gemini"""
    
    print(f"\nExtracting {num_scenes} key words from document...")
    
    # Truncate if too long
    if len(pdf_text) > 50000:
        pdf_text = pdf_text[:50000]
    
    prompt = f"""Analyze this document and extract {num_scenes} single KEY WORDS that represent the main concepts.

SOURCE DOCUMENT:
{pdf_text}

REQUIREMENTS:
1. Extract exactly {num_scenes} words
2. Each word should be a SINGLE important concept from the document
3. Words should be nouns (things, concepts, ideas)
4. Words should flow in logical order through the document's narrative
5. Words should be visually interesting when hand-drawn
6. Prefer concrete words over abstract ones when possible

EXAMPLES:
- If document is about AI in healthcare: ["AI", "DIAGNOSIS", "ACCURACY", "PATIENTS", "FUTURE"]
- If document is about climate change: ["EARTH", "TEMPERATURE", "EMISSIONS", "IMPACT", "SOLUTIONS"]
- If document is about technology: ["INNOVATION", "SOFTWARE", "DATA", "ALGORITHMS", "AUTOMATION"]

Output ONLY a JSON array with narration for each word:
{{
  "words": [
    {{"word": "WORD1", "narration": "Brief sentence explaining this concept from the document"}},
    {{"word": "WORD2", "narration": "Brief sentence explaining this concept from the document"}},
    {{"word": "WORD3", "narration": "Brief sentence explaining this concept from the document"}},
    {{"word": "WORD4", "narration": "Brief sentence explaining this concept from the document"}},
    {{"word": "WORD5", "narration": "Brief sentence explaining this concept from the document"}}
  ],
  "title": "Brief title for the video"
}}

Generate now:"""

    headers = {
        'x-goog-api-key': GEMINI_API_KEY,
        'Content-Type': 'application/json'
    }
    
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 2048
        }
    }
    
    try:
        response = requests.post(GEMINI_URL, headers=headers, json=payload, timeout=60)
        
        if response.status_code != 200:
            print(f"API Error: {response.status_code}")
            return None
        
        result = response.json()
        text = result['candidates'][0]['content']['parts'][0]['text']
        
        # Extract JSON
        start = text.find('{')
        end = text.rfind('}') + 1
        
        if start == -1 or end == 0:
            print("No JSON found in response")
            return None
        
        data = json.loads(text[start:end])
        
        print(f"\nExtracted words:")
        for i, item in enumerate(data['words'], 1):
            print(f"  {i}. {item['word']}")
        
        return data
        
    except Exception as e:
        print(f"Error: {e}")
        return None


def create_script_with_words(words_data, target_duration=60):
    """Create script structure from extracted words"""
    
    words = words_data['words']
    title = words_data.get('title', 'Document Summary')
    
    num_scenes = len(words)
    time_per_scene = target_duration / num_scenes
    
    script = {
        "title": title,
        "duration": target_duration,
        "style": "minimalist",
        "audio_track": {
            "narration": [],
            "timing": []
        },
        "visual_track": [],
        "timeline": []
    }
    
    current_time = 0
    
    for i, item in enumerate(words, 1):
        word = item['word']
        narration = item['narration']
        
        # Audio track
        script['audio_track']['narration'].append(narration)
        script['audio_track']['timing'].append({
            "start": current_time,
            "duration": time_per_scene,
            "emphasis": [word]
        })
        
        # Visual track - just the word to draw
        script['visual_track'].append({
            "scene": i,
            "description": f"Hand-draw the word '{word}' in large, bold letters",
            "word": word,
            "start": current_time,
            "duration": time_per_scene
        })
        
        # Timeline
        script['timeline'].append({
            "type": "scene",
            "number": i,
            "start": current_time,
            "duration": time_per_scene,
            "transition": "fade"
        })
        
        current_time += time_per_scene
    
    script['metadata'] = {
        "word_count": sum(len(n.split()) for n in script['audio_track']['narration']),
        "readability_score": 85,
        "source_document": "PDF Document"
    }
    
    return script


def generate_simple_script(pdf_path, output_path=None, num_scenes=5, target_duration=60):
    """Main function - extract words and create script"""
    
    print("\n" + "="*60)
    print("SIMPLE WORD ANIMATOR - PDF TO KEY WORDS")
    print("="*60)
    
    if not os.path.exists(pdf_path):
        print(f"\nError: PDF not found: {pdf_path}")
        return None
    
    # Step 1: Extract text
    pdf_text = extract_text_from_pdf(pdf_path)
    
    if not pdf_text or len(pdf_text) < 100:
        print(f"\nError: Insufficient text extracted")
        return None
    
    # Step 2: Extract key words with Gemini
    words_data = extract_key_words_with_gemini(pdf_text, num_scenes)
    
    if not words_data:
        print(f"\nError: Failed to extract words")
        return None
    
    # Step 3: Create script structure
    script = create_script_with_words(words_data, target_duration)
    
    # Step 4: Save
    if not output_path:
        output_path = f"word_script_{int(os.times().elapsed)}.json"
    
    with open(output_path, 'w') as f:
        json.dump(script, f, indent=2)
    
    print("\n" + "="*60)
    print("SCRIPT COMPLETE")
    print("="*60)
    print(f"Output: {output_path}")
    print(f"Words: {[w['word'] for w in words_data['words']]}")
    print(f"Duration: {target_duration}s")
    
    print("\nNext Steps:")
    print(f"   1. python narrator.py {output_path}")
    print(f"   2. python word_visual_generator.py {output_path}")
    print(f"   3. python video_assembler.py {output_path}")
    
    return output_path


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Simple Word Animator - Extract key words from PDF")
    parser.add_argument('pdf_file', help='PDF file to process')
    parser.add_argument('--output', type=str, help='Output JSON path')
    parser.add_argument('--scenes', type=int, default=5, help='Number of words to extract (default: 5)')
    parser.add_argument('--duration', type=int, default=60, help='Target duration in seconds')
    
    args = parser.parse_args()
    
    result = generate_simple_script(args.pdf_file, args.output, args.scenes, args.duration)
    
    sys.exit(0 if result else 1)