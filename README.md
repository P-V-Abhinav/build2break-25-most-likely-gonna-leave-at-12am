# PDF to Colorful Doodle Video

Transform PDFs into engaging 60-second YouTube Shorts using colorful handwritten animations and AI-generated doodles.

## Features

- **PDF Text Extraction** - Automatically extracts key concepts from any PDF
- **AI-Powered Script Generation** - Uses Gemini 2.5 Flash to identify 5 key words
- **Algorithmic Handwriting** - Clean, precise letter drawing with natural curves
- **Gemini Doodles** - Random colorful background decorations (stars, hearts, spirals, etc.)
- **Live Animation** - Everything draws stroke-by-stroke using perfect-freehand
- **Audio Narration** - Synchronized voice narration with gTTS
- **Vertical Format** - 1080x1920 (9:16) perfect for YouTube Shorts, TikTok, Instagram Reels

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Playwright Browser

```bash
playwright install chromium
```

### 3. Install ffmpeg (System Package)

**Linux:**
```bash
sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
Download from https://ffmpeg.org/download.html

### 4. Verify Installation

```bash
python -c "import fitz, requests, playwright; print('✓ All packages installed')"
ffmpeg -version
```

## Project Structure

```
pdf_to_shorts/
├── interactive_pipeline.py          # Main entry point (interactive mode)
├── simple_word_animator.py          # Step 1: Extract words from PDF
├── narrator.py                       # Step 2: Generate audio
├── word_visual_generator.py         # Step 3: Create animations
├── video_assembler.py               # Step 4: Combine video + audio
├── handwritten_letter_generator.py  # Letter drawing algorithms
├── a.py                             # Create test PDFs (optional)
├── requirements.txt                 # Python dependencies
├── README.md                        # This file
├── word_script_*.json              # Generated scripts
├── final_video.mp4                  # Final output
├── output_audio/                    # Generated audio files
│   └── final_narration.wav
└── output_visuals/                  # Generated video files
    ├── word_animation.html
    └── final_gemini_video.mp4
```

All Python files are in the **root directory**. Only outputs are organized in subdirectories.

## Quick Start (Interactive Mode)

```bash
python interactive_pipeline.py
```

Follow the prompts:
1. Select PDF file (or create demo)
2. Confirm processing
3. Wait 1-2 minutes
4. Get your `final_video.mp4`

## Manual Step-by-Step

### Step 1: Extract Key Words

```bash
python simple_word_animator.py your_document.pdf
```

Output: `word_script_[timestamp].json`

### Step 2: Generate Audio

```bash
python narrator.py word_script_[timestamp].json
```

Output: `output_audio/final_narration.wav`

### Step 3: Generate Visual Animation

```bash
python word_visual_generator.py word_script_[timestamp].json
```

Output: `output_visuals/final_gemini_video.mp4`

### Step 4: Assemble Final Video

```bash
python video_assembler.py word_script_[timestamp].json
```

Output: `final_video.mp4`

## Configuration

### Gemini API Key

Set your Gemini API key in these files:
- `simple_word_animator.py`
- `word_visual_generator.py`

```python
GEMINI_API_KEY = "your-api-key-here"
```

Get your API key: https://makersuite.google.com/app/apikey

### Video Duration

Edit `simple_word_animator.py`:

```python
parser.add_argument('--duration', type=int, default=60)  # Change default
```

### Number of Words

Edit `simple_word_animator.py`:

```python
parser.add_argument('--scenes', type=int, default=5)  # Change default
```

## How It Works

### 1. Word Extraction (Gemini API)
- Analyzes PDF content
- Identifies 5 most important words
- Creates narration for each word

### 2. Letter Animation (Algorithmic)
- Uses mathematical letter definitions (A-Z, 0-9)
- Adds slight jitter for handwritten feel
- Scales and positions based on word length
- Prevents letter overlap

### 3. Background Doodles (Gemini API)
- Generates random decorative elements
- Places in corners/edges (avoids center)
- Creates variety: stars, hearts, spirals, flowers, etc.

### 4. Rendering (Perfect-Freehand)
- Converts coordinates to smooth strokes
- Animates with stroke-dashoffset
- Colorful random colors per element
- 30 FPS smooth animation

### 5. Audio Sync (gTTS + FFmpeg)
- Text-to-speech narration
- Timed to match visual scenes
- AAC audio codec
- Combined with video

## Output Specifications

- **Format:** MP4 (H.264 video, AAC audio)
- **Resolution:** 1080x1920 (9:16 vertical)
- **Frame Rate:** 30 FPS
- **Duration:** 60 seconds (configurable)
- **File Size:** ~5-15 MB
- **Audio:** Stereo, 192 kbps

## Troubleshooting

### "No module named 'fitz'"
```bash
pip install PyMuPDF
```

### "Gemini API error 400"
- Check API key is correct
- Fallback doodles will be used automatically

### "No audio in final video"
- Check `output_audio/final_narration.wav` exists
- Verify ffmpeg is installed: `ffmpeg -version`
- Check audio file is valid: `ffprobe output_audio/final_narration.wav`

### "Letters overlapping"
- Word is too long for canvas
- System automatically scales down
- Maximum tested: 14-letter words

### "playwright._impl._errors.Error"
```bash
playwright install chromium
```

### "No text extracted from PDF"
- PDF may contain only images
- Use `a.py` to create test PDFs with extractable text
- Try OCR tools for scanned PDFs

## Example Videos

**Input:** Research paper on AI (15 pages)
**Output:**
- Words: AI → LEARNING → DATA → MODELS → FUTURE
- Duration: 60 seconds
- Each word: ~12 seconds with colorful doodles

**Input:** Marketing document
**Output:**
- Words: INNOVATION → GROWTH → SUCCESS → CUSTOMERS → VALUE
- Colorful, energetic animations

## Technical Details

### Perfect-Freehand Integration
- Library: https://github.com/steveruizok/perfect-freehand
- Version: 1.2.0 (loaded via Skypack CDN)
- Purpose: Converts coordinate arrays to smooth handwritten strokes

### Gemini API Usage
- Model: gemini-2.5-flash
- Temperature: 0.8 (script), 1.0 (doodles)
- Max tokens: 4096
- Two API calls per video: word extraction + doodles per scene

### Font Rendering
- Algorithmic letter generation (not font files)
- Single-stroke definitions
- Natural stroke order (as you'd write by hand)
- Adaptive sizing based on word length

## Performance

- **PDF Analysis:** 2-5 seconds
- **Script Generation:** 3-8 seconds (Gemini API)
- **Audio Generation:** 10-20 seconds (gTTS)
- **Visual Generation:** 30-90 seconds (Gemini + Playwright recording)
- **Video Assembly:** 5-10 seconds (ffmpeg)

**Total:** 1-2 minutes per video

## Customization

### Change Colors

Edit `word_visual_generator.py`:

```python
def _random_color(self):
    colors = [
        '#FF6B6B',  # Add your colors here
        '#4ECDC4',
        # ...
    ]
```

### Change Letter Style

Edit `handwritten_letter_generator.py`:

```python
def __init__(self, jitter=5):  # Increase for messier handwriting
    self.jitter = jitter
```

### Change Animation Speed

Edit `word_visual_generator.py` HTML section:

```javascript
size: 50,        // Letter thickness
strokeWidth: 10, // Stroke width
```

## Credits

- **Perfect-Freehand:** https://github.com/steveruizok/perfect-freehand
- **Gemini API:** Google AI
- **Build2Break Hackathon** - Problem Statement 3

## License

MIT License - Feel free to use and modify

## Support

For issues or questions, check the troubleshooting section or review the error messages in the console output.
