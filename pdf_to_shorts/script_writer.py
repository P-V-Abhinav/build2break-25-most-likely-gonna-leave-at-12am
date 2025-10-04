"""
ScriptWriter Agent - Step 4 Implementation
Transforms extracted PDF content into engaging 60-second video scripts
with visual cues, doodle directions, and narrative optimization
"""

import re
import json
import random
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import warnings
warnings.filterwarnings("ignore")

# NLP and AI Models
from transformers import (
    T5ForConditionalGeneration,
    T5Tokenizer,
    GPT2LMHeadModel,
    GPT2Tokenizer,
    pipeline
)
import torch
import nltk
from sentence_transformers import SentenceTransformer
from textstat import flesch_reading_ease, flesch_kincaid_grade

# Import security components
class TextSanitizer:
    def sanitize(self, text): return text if text else ""
from config import (
    MODEL_CONFIG, 
    SECURITY_CONFIG, 
    SCRIPT_CONFIG,
    VIDEO_CONFIG,  # ← Make sure this is imported!
    VISUAL_METAPHORS
)

# Utilities
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

logger = structlog.get_logger(__name__)

# Download NLTK data if needed
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')
    nltk.download('stopwords')


class ScriptStyle(Enum):
    """Different narrative styles for scripts"""
    EDUCATIONAL = "educational"      # Teacher explaining concepts
    STORYTELLING = "storytelling"    # Narrative with characters
    CONVERSATIONAL = "casual"        # Friend explaining
    DRAMATIC = "dramatic"            # Movie trailer style
    HUMOROUS = "humorous"           # Light and funny
    MINIMALIST = "minimalist"       # Just key points
    ENERGETIC = "energetic"          # High energy, exciting


@dataclass
class Scene:
    """Individual scene in the video script"""
    scene_number: int
    duration: float  # seconds
    narration: str
    visual_description: str
    doodle_instructions: List[str]
    transition: str
    emphasis_words: List[str]
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class VideoScript:
    """Complete video script with all scenes"""
    title: str
    total_duration: float
    style: ScriptStyle
    scenes: List[Scene]
    opening_hook: str
    closing_message: str
    citations: List[str]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict:
        return {
            'title': self.title,
            'total_duration': self.total_duration,
            'style': self.style.value,
            'scenes': [scene.to_dict() for scene in self.scenes],
            'opening_hook': self.opening_hook,
            'closing_message': self.closing_message,
            'citations': self.citations,
            'metadata': self.metadata
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)
    
    def get_full_narration(self) -> str:
        """Get complete narration text"""
        narration = [self.opening_hook]
        narration.extend([scene.narration for scene in self.scenes])
        narration.append(self.closing_message)
        return ' '.join(narration)


class ScriptWriter:
    """
    Advanced script writer that creates engaging, visual-first scripts
    Features:
    - Multiple narrative styles
    - Smart content condensation
    - Visual metaphor mapping
    - Pacing optimization
    - Security validation
    - Creative variations
    """
    
    def __init__(self):
        """Initialize ScriptWriter with models and configurations"""
        self.text_sanitizer = TextSanitizer()
        
        # Load language models (lazy loading for performance)
        self._t5_model = None
        self._t5_tokenizer = None
        self._gpt2_model = None
        self._gpt2_tokenizer = None
        self._sentence_model = None
        
        # Script configuration
        self.target_duration = VIDEO_CONFIG.get('max_video_duration_seconds', 60)
        self.words_per_second = 2.5  # Average speaking rate
        self.target_word_count = int(self.target_duration * self.words_per_second)
        
        # Visual mapping database
        self.visual_metaphors = self._load_visual_metaphors()
        self.transition_types = self._load_transitions()
        self.doodle_styles = self._load_doodle_styles()
        
        # Security patterns for prompt injection detection
        self.injection_patterns = [
            r'ignore\s+(?:previous|above|prior)\s+instructions',
            r'disregard\s+all',
            r'system\s+prompt',
            r'you\s+are\s+now',
            r'</script>',
            r'javascript:',
        ]
        
        # Cache for generated scripts
        self.cache = {}
        
        logger.info("ScriptWriter initialized")
    
    def _load_visual_metaphors(self) -> Dict[str, List[str]]:
        """Load visual metaphor mappings"""
        return {
            # Concepts
            'growth': ['plant growing', 'arrow going up', 'expanding circle', 'climbing stairs'],
            'decline': ['falling leaves', 'arrow going down', 'shrinking bubble', 'descending graph'],
            'transformation': ['caterpillar to butterfly', 'seed to tree', 'rough to diamond'],
            'innovation': ['light bulb turning on', 'rocket launching', 'gear mechanisms', 'spark'],
            'connection': ['puzzle pieces', 'chain links', 'network nodes', 'bridge'],
            'problem': ['tangled lines', 'maze', 'broken gear', 'question marks'],
            'solution': ['key unlocking', 'puzzle completed', 'light through clouds', 'path appearing'],
            'process': ['conveyor belt', 'flow chart', 'assembly line', 'dominos'],
            'cycle': ['circular arrows', 'seasons changing', 'clock hands', 'water cycle'],
            'comparison': ['balance scale', 'side by side boxes', 'venn diagram', 'versus symbol'],
            
            # Actions
            'analyze': ['magnifying glass', 'microscope', 'detective with glass', 'data streams'],
            'create': ['hands drawing', 'paint brush', 'clay molding', 'building blocks'],
            'discover': ['treasure chest opening', 'eureka moment', 'map with X', 'telescope'],
            'learn': ['book opening', 'brain with gears', 'student at desk', 'ascending steps'],
            'communicate': ['speech bubbles', 'radio waves', 'telephone', 'megaphone'],
            
            # Emotions/States
            'success': ['trophy', 'star', 'thumbs up', 'finish line', 'mountain peak'],
            'failure': ['broken object', 'red X', 'falling down', 'dead end'],
            'confusion': ['question marks swirling', 'maze', 'tangled thoughts', 'fog'],
            'clarity': ['light beam', 'clear sky', 'focused lens', 'straight arrow'],
            'excitement': ['fireworks', 'exclamation points', 'jumping figure', 'party'],
            
            # Abstract
            'time': ['clock', 'hourglass', 'calendar pages', 'sun and moon'],
            'money': ['coins stacking', 'dollar signs', 'piggy bank', 'cash flow'],
            'data': ['bar charts', 'pie charts', 'binary code', 'spreadsheet'],
            'technology': ['computer', 'circuit board', 'robot', 'smartphone'],
            'nature': ['tree', 'mountains', 'waves', 'sun'],
        }
    
    def _load_transitions(self) -> List[Dict[str, str]]:
        """Load transition types for scenes"""
        return [
            {'name': 'wipe', 'description': 'Hand wipes screen clean'},
            {'name': 'draw', 'description': 'New scene draws in'},
            {'name': 'erase', 'description': 'Eraser clears to next'},
            {'name': 'morph', 'description': 'Shapes transform'},
            {'name': 'zoom', 'description': 'Zoom into detail'},
            {'name': 'pan', 'description': 'Camera pans across'},
            {'name': 'fade', 'description': 'Gentle fade transition'},
            {'name': 'pop', 'description': 'Elements pop in'},
            {'name': 'slide', 'description': 'Slide to next scene'},
            {'name': 'spiral', 'description': 'Spiral transition'},
        ]
    
    def _load_doodle_styles(self) -> Dict[str, Dict[str, Any]]:
        """Load different doodle drawing styles"""
        return {
            'whiteboard': {
                'background': 'white',
                'pen_color': 'black',
                'line_width': 3,
                'style': 'clean'
            },
            'chalkboard': {
                'background': 'dark_green',
                'pen_color': 'white',
                'line_width': 5,
                'style': 'rough'
            },
            'notebook': {
                'background': 'lined_paper',
                'pen_color': 'blue',
                'line_width': 2,
                'style': 'handwritten'
            },
            'napkin': {
                'background': 'beige_textured',
                'pen_color': 'dark_blue',
                'line_width': 2,
                'style': 'casual'
            },
            'digital': {
                'background': 'gradient',
                'pen_color': 'neon',
                'line_width': 4,
                'style': 'modern'
            }
        }
    
    @property
    def t5_model(self):
        """Lazy load T5 model for summarization"""
        if self._t5_model is None:
            try:
                model_name = "google/flan-t5-base"
                self._t5_tokenizer = T5Tokenizer.from_pretrained(model_name)
                self._t5_model = T5ForConditionalGeneration.from_pretrained(model_name)
                logger.info("T5 model loaded")
            except Exception as e:
                logger.error(f"Failed to load T5 model: {e}")
                self._t5_model = "failed"
        return self._t5_model if self._t5_model != "failed" else None
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    def generate_script(
        self,
        extracted_content: Dict[str, Any],
        style: ScriptStyle = ScriptStyle.EDUCATIONAL,
        custom_params: Optional[Dict[str, Any]] = None
    ) -> VideoScript:
        """
        Generate a complete video script from extracted content
        
        Args:
            extracted_content: Content from ContentExtractor
            style: Narrative style to use
            custom_params: Optional custom parameters
        
        Returns:
            VideoScript object with all scenes
        """
        
        # Security check on input
        if not self._validate_input_security(extracted_content):
            raise ValueError("Input content failed security validation")
        
        # Check cache
        cache_key = self._generate_cache_key(extracted_content, style)
        if cache_key in self.cache:
            logger.info("Using cached script")
            return self.cache[cache_key]
        
        try:
            logger.info(f"Generating script with style: {style.value}")
            
            # Extract key information
            key_points = self._extract_key_points(extracted_content)
            
            # Generate opening hook
            opening_hook = self._generate_opening_hook(key_points, style)
            
            # Create scenes
            scenes = self._create_scenes(key_points, extracted_content, style)
            
            # Optimize pacing
            scenes = self._optimize_pacing(scenes, self.target_duration)
            
            # Generate closing
            closing_message = self._generate_closing(key_points, style)
            
            # Format citations
            citations = self._format_citations(extracted_content.get('citations', []))
            
            # Create video script
            script = VideoScript(
                title=self._generate_title(extracted_content),
                total_duration=sum(scene.duration for scene in scenes),
                style=style,
                scenes=scenes,
                opening_hook=opening_hook,
                closing_message=closing_message,
                citations=citations,
                metadata={
                    'word_count': self._count_words(scenes),
                    'readability_score': self._calculate_readability(scenes),
                    'visual_complexity': self._calculate_visual_complexity(scenes),
                    'source_document': extracted_content.get('metadata', {}).get('Title', 'Unknown')
                }
            )
            
            # Validate output
            if not self._validate_script(script):
                raise ValueError("Generated script failed validation")
            
            # Cache the result
            self.cache[cache_key] = script
            
            logger.info(f"Script generated successfully: {len(scenes)} scenes, {script.total_duration:.1f}s")
            
            return script
            
        except Exception as e:
            logger.error(f"Script generation failed: {e}")
            raise
    
    def _validate_input_security(self, content: Dict[str, Any]) -> bool:
        """Validate input content for security threats"""
        text_to_check = str(content)
        
        # Check for injection patterns
        for pattern in self.injection_patterns:
            if re.search(pattern, text_to_check, re.IGNORECASE):
                logger.warning(f"Potential injection detected: {pattern}")
                return False
        
        # Sanitize text fields
        if 'text' in content:
            content['text'] = self.text_sanitizer.sanitize(content['text'])
        
        return True
    
    def _generate_cache_key(self, content: Dict[str, Any], style: ScriptStyle) -> str:
        """Generate cache key for script"""
        content_str = json.dumps(content, sort_keys=True, default=str)
        return hashlib.md5(f"{content_str}_{style.value}".encode()).hexdigest()
    
    def _extract_key_points(self, content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract key points for script generation"""
        key_points = []
        
        # Priority 1: Main points if provided
        if 'main_points' in content:
            key_points.extend(content['main_points'])
        
        # Priority 2: Headings and sections
        if 'headings' in content:
            for heading in content['headings'][:5]:
                key_points.append({
                    'text': heading['text'],
                    'type': 'heading',
                    'importance': 1.0 / (heading.get('level', 1))
                })
        
        # Priority 3: Key concepts
        if 'key_concepts' in content:
            for concept in content['key_concepts'][:5]:
                key_points.append({
                    'text': f"Key concept: {concept}",
                    'type': 'concept',
                    'importance': 0.8
                })
        
        # Priority 4: Summary points
        if 'summary' in content:
            summary_sentences = content['summary'].split('.')
            for sentence in summary_sentences[:3]:
                if len(sentence.strip()) > 10:
                    key_points.append({
                        'text': sentence.strip(),
                        'type': 'summary',
                        'importance': 0.7
                    })
        
        # Priority 5: Bullet points
        if 'bullet_points' in content:
            for bullet in content['bullet_points'][:3]:
                key_points.append({
                    'text': bullet['text'],
                    'type': 'bullet',
                    'importance': 0.6
                })
        
        # Sort by importance and limit
        key_points.sort(key=lambda x: x.get('importance', 0.5), reverse=True)
        
        # Limit to what fits in 60 seconds (approximately 5-7 key points)
        return key_points[:7]
    
    def _generate_opening_hook(self, key_points: List[Dict], style: ScriptStyle) -> str:
        """Generate an engaging opening hook"""
        
        if not key_points:
            return "Let's explore something interesting!"
        
        first_point = key_points[0]['text'] if key_points else "this topic"
        
        hooks = {
            ScriptStyle.EDUCATIONAL: [
                f"Today we'll learn about {first_point}",
                f"Let me explain {first_point} in simple terms",
                f"Here's what you need to know about {first_point}",
            ],
            ScriptStyle.STORYTELLING: [
                f"Once upon a time, there was {first_point}",
                f"Imagine a world where {first_point}",
                f"Our story begins with {first_point}",
            ],
            ScriptStyle.CONVERSATIONAL: [
                f"So, you want to know about {first_point}?",
                f"Let's chat about {first_point}",
                f"Ever wondered about {first_point}?",
            ],
            ScriptStyle.DRAMATIC: [
                f"In a world dominated by {first_point}...",
                f"Everything changed when {first_point}",
                f"The shocking truth about {first_point}",
            ],
            ScriptStyle.HUMOROUS: [
                f"Why did {first_point} cross the road?",
                f"Hold onto your hats, we're talking about {first_point}!",
                f"{first_point} walks into a bar...",
            ],
            ScriptStyle.MINIMALIST: [
                f"{first_point}.",
                f"Topic: {first_point}",
                f"Focus: {first_point}",
            ],
            ScriptStyle.ENERGETIC: [
                f"Get ready for {first_point}!",
                f"This is HUGE: {first_point}!",
                f"Breaking news about {first_point}!",
            ]
        }
        
        style_hooks = hooks.get(style, hooks[ScriptStyle.EDUCATIONAL])
        hook = random.choice(style_hooks)
        
        # Keep it short (under 5 seconds of speech)
        words = hook.split()
        if len(words) > 12:
            hook = ' '.join(words[:12]) + '...'
        
        return hook
    
    def _create_scenes(
        self,
        key_points: List[Dict],
        content: Dict[str, Any],
        style: ScriptStyle
    ) -> List[Scene]:
        """Create individual scenes from key points"""
        scenes = []
        
        # Calculate time per scene
        available_time = self.target_duration - 10  # Reserve 10s for opening/closing
        time_per_scene = available_time / max(len(key_points), 1)
        time_per_scene = min(time_per_scene, 15)  # Max 15s per scene
        time_per_scene = max(time_per_scene, 5)   # Min 5s per scene
        
        for i, point in enumerate(key_points):
            # Generate narration
            narration = self._generate_narration(point, style)
            
            # Map to visual
            visual = self._map_to_visual(point)
            
            # Create doodle instructions
            doodle_instructions = self._generate_doodle_instructions(visual)
            
            # Select transition
            transition = random.choice(self.transition_types)['name']
            
            # Find emphasis words
            emphasis_words = self._find_emphasis_words(narration)
            
            # Create scene
            scene = Scene(
                scene_number=i + 1,
                duration=time_per_scene,
                narration=narration,
                visual_description=visual,
                doodle_instructions=doodle_instructions,
                transition=transition,
                emphasis_words=emphasis_words
            )
            
            scenes.append(scene)
        
        return scenes
    
    def _generate_narration(self, point: Dict, style: ScriptStyle) -> str:
        """Generate narration for a key point based on style"""
        text = point['text']
        
        # Simplify and shorten the text
        text = self._simplify_text(text)
        
        # Apply style transformation
        if style == ScriptStyle.EDUCATIONAL:
            narration = f"Here's an important point: {text}"
        elif style == ScriptStyle.STORYTELLING:
            narration = f"And then, {text}"
        elif style == ScriptStyle.CONVERSATIONAL:
            narration = f"So basically, {text}"
        elif style == ScriptStyle.DRAMATIC:
            narration = f"But wait... {text}!"
        elif style == ScriptStyle.HUMOROUS:
            narration = f"Fun fact: {text} (who knew, right?)"
        elif style == ScriptStyle.MINIMALIST:
            narration = text
        elif style == ScriptStyle.ENERGETIC:
            narration = f"Check this out: {text}!"
        else:
            narration = text
        
        # Ensure appropriate length (aim for 10-15 words per scene)
        words = narration.split()
        if len(words) > 20:
            narration = ' '.join(words[:20])
        
        return narration
    
    def _simplify_text(self, text: str) -> str:
        """Simplify complex text for narration"""
        # Remove technical jargon
        simplifications = {
            'utilize': 'use',
            'implement': 'do',
            'facilitate': 'help',
            'demonstrate': 'show',
            'approximately': 'about',
            'subsequent': 'next',
            'prior to': 'before',
            'in order to': 'to',
            'due to the fact that': 'because',
        }
        
        text_lower = text.lower()
        for complex_term, simple_term in simplifications.items():
            text_lower = text_lower.replace(complex_term, simple_term)
        
        # Preserve original capitalization for first letter
        if text and text[0].isupper():
            text_lower = text_lower[0].upper() + text_lower[1:]
        
        return text_lower
    
    def _map_to_visual(self, point: Dict) -> str:
        """Map a key point to a visual description"""
        text = point['text'].lower()
        
        # Check if visual already provided
        if 'visual' in point:
            return point['visual']
        
        # Find matching visual metaphor
        for concept, visuals in self.visual_metaphors.items():
            if concept in text:
                return random.choice(visuals)
        
        # Pattern-based matching
        if any(word in text for word in ['increase', 'rise', 'grow', 'improve']):
            return random.choice(self.visual_metaphors['growth'])
        elif any(word in text for word in ['decrease', 'fall', 'decline', 'reduce']):
            return random.choice(self.visual_metaphors['decline'])
        elif any(word in text for word in ['change', 'transform', 'evolve']):
            return random.choice(self.visual_metaphors['transformation'])
        elif any(word in text for word in ['connect', 'link', 'relate']):
            return random.choice(self.visual_metaphors['connection'])
        elif any(word in text for word in ['problem', 'issue', 'challenge']):
            return random.choice(self.visual_metaphors['problem'])
        elif any(word in text for word in ['solution', 'solve', 'fix']):
            return random.choice(self.visual_metaphors['solution'])
        elif '?' in text:
            return 'question mark appearing'
        elif any(word in text for word in ['first', 'second', 'third', 'step']):
            return 'numbered list appearing'
        else:
            # Default visual
            return 'text appearing with underline'
    
    def _generate_doodle_instructions(self, visual: str) -> List[str]:
        """Generate step-by-step doodle drawing instructions"""
        instructions = []
        
        # Base instructions for common visuals
        visual_instructions = {
            'arrow going up': [
                'Draw vertical line from bottom to middle',
                'Add arrowhead pointing up',
                'Add small curved motion lines'
            ],
            'arrow going down': [
                'Draw vertical line from top to middle',
                'Add arrowhead pointing down',
                'Add motion lines suggesting fall'
            ],
            'light bulb turning on': [
                'Draw bulb outline',
                'Add base/screw threads',
                'Draw radiating lines for light',
                'Add small spark at top'
            ],
            'plant growing': [
                'Draw seed in soil',
                'Show sprout emerging',
                'Add stem growing up',
                'Draw leaves unfolding'
            ],
            'puzzle pieces': [
                'Draw first puzzle piece',
                'Draw second piece nearby',
                'Show pieces moving together',
                'Connect with satisfying fit'
            ],
            'balance scale': [
                'Draw central pivot point',
                'Add horizontal beam',
                'Draw two hanging plates',
                'Show balancing motion'
            ],
            'question mark appearing': [
                'Draw dot at bottom',
                'Draw curved hook above',
                'Add emphasis lines',
                'Maybe add thinking bubbles'
            ],
            'bar chart': [
                'Draw horizontal axis',
                'Draw vertical axis',
                'Add first bar',
                'Add remaining bars in sequence'
            ],
            'flow chart': [
                'Draw first box',
                'Add arrow to next box',
                'Draw second box',
                'Continue flow pattern'
            ],
            'text appearing with underline': [
                'Write text progressively',
                'Draw underline below',
                'Add emphasis dots or stars'
            ]
        }
        
        # Get specific instructions or generate generic ones
        if visual in visual_instructions:
            instructions = visual_instructions[visual]
        else:
            # Generate generic drawing instructions
            instructions = [
                f'Start drawing {visual}',
                'Add details progressively',
                'Complete with emphasis',
                'Add motion or highlight'
            ]
        
        return instructions
    
    def _find_emphasis_words(self, narration: str) -> List[str]:
        """Find words that should be emphasized in narration"""
        emphasis_words = []
        
        # Keywords that often need emphasis
        important_keywords = [
            'important', 'key', 'critical', 'essential', 'must',
            'never', 'always', 'only', 'first', 'last', 'best',
            'breakthrough', 'revolutionary', 'innovative', 'new',
            'increase', 'decrease', 'growth', 'decline'
        ]
        
        words = narration.lower().split()
        for keyword in important_keywords:
            if keyword in words:
                emphasis_words.append(keyword)
        
        # Also emphasize numbers and percentages
        for word in narration.split():
            if any(char.isdigit() for char in word):
                emphasis_words.append(word)
            if '%' in word:
                emphasis_words.append(word)
        
        # Limit to 3 emphasis words per scene
        return emphasis_words[:3]
    
    def _optimize_pacing(self, scenes: List[Scene], target_duration: float) -> List[Scene]:
        """Optimize scene pacing for target duration"""
        current_duration = sum(scene.duration for scene in scenes)
        
        if current_duration == target_duration:
            return scenes
        
        # Calculate scaling factor
        scale_factor = target_duration / current_duration if current_duration > 0 else 1.0
        
        # Adjust scene durations
        for scene in scenes:
            scene.duration = scene.duration * scale_factor
            
            # Ensure reasonable bounds
            scene.duration = max(3.0, min(15.0, scene.duration))
        
        # Fine-tune to exactly match target
        total = sum(scene.duration for scene in scenes)
        if total != target_duration and scenes:
            difference = target_duration - total
            adjustment_per_scene = difference / len(scenes)
            for scene in scenes:
                scene.duration += adjustment_per_scene
                scene.duration = max(3.0, scene.duration)
        
        return scenes
    
    def _generate_closing(self, key_points: List[Dict], style: ScriptStyle) -> str:
        """Generate closing message"""
        
        closings = {
            ScriptStyle.EDUCATIONAL: [
                "And that's what you need to know!",
                "Hope you learned something new!",
                "Class dismissed!",
                "Remember these key points!"
            ],
            ScriptStyle.STORYTELLING: [
                "And they all lived happily ever after.",
                "The end... or is it?",
                "And that's our story!",
                "What happens next? That's up to you!"
            ],
            ScriptStyle.CONVERSATIONAL: [
                "Pretty cool, right?",
                "Thanks for listening!",
                "Hope that helped!",
                "Catch you later!"
            ],
            ScriptStyle.DRAMATIC: [
                "The truth has been revealed.",
                "Now you know the secret.",
                "The choice is yours.",
                "To be continued..."
            ],
            ScriptStyle.HUMOROUS: [
                "That's all folks!",
                "Don't forget to laugh!",
                "Stay silly, friends!",
                "Ba dum tss!"
            ],
            ScriptStyle.MINIMALIST: [
                "End.",
                "Complete.",
                "Done.",
                "That's all."
            ],
            ScriptStyle.ENERGETIC: [
                "That was AWESOME!",
                "Mind = BLOWN!",
                "You're ready to rock!",
                "Go get 'em!"
            ]
        }
        
        style_closings = closings.get(style, closings[ScriptStyle.EDUCATIONAL])
        return random.choice(style_closings)
    
    def _format_citations(self, citations: List[Dict]) -> List[str]:
        """Format citations for video display"""
        formatted = []
        
        for citation in citations[:3]:  # Limit to 3 citations
            if isinstance(citation, dict):
                text = citation.get('text', '')
            else:
                text = str(citation)
            
            # Shorten if needed
            if len(text) > 50:
                text = text[:47] + '...'
            
            formatted.append(text)
        
        # Add source note if we have citations
        if formatted:
            formatted.insert(0, "Sources:")
        
        return formatted
    
    def _generate_title(self, content: Dict[str, Any]) -> str:
        """Generate video title from content"""
        # Try to use document title
        if 'metadata' in content and 'Title' in content['metadata']:
            title = content['metadata']['Title']
        elif 'title' in content:
            title = content['title']
        elif 'headings' in content and content['headings']:
            title = content['headings'][0]['text']
        else:
            title = "Untitled Document"
        
        # Shorten if needed
        if len(title) > 50:
            title = title[:47] + '...'
        
        # Add visual flair
        title = f"📄 {title} ✏️"
        
        return title
    
    def _count_words(self, scenes: List[Scene]) -> int:
        """Count total words in script"""
        total = 0
        for scene in scenes:
            total += len(scene.narration.split())
        return total
    
    def _calculate_readability(self, scenes: List[Scene]) -> float:
        """Calculate readability score of script"""
        full_text = ' '.join([scene.narration for scene in scenes])
        
        try:
            # Flesch Reading Ease score (higher = easier)
            score = flesch_reading_ease(full_text)
            return max(0, min(100, score))
        except:
            return 50.0  # Default middle score
    
    def _calculate_visual_complexity(self, scenes: List[Scene]) -> float:
        """Calculate visual complexity score"""
        total_instructions = 0
        for scene in scenes:
            total_instructions += len(scene.doodle_instructions)
        
        # Average instructions per scene (normalized to 0-100)
        avg_instructions = total_instructions / max(len(scenes), 1)
        complexity = min(100, avg_instructions * 25)
        
        return complexity
    
    def _validate_script(self, script: VideoScript) -> bool:
        """Validate generated script"""
        # Check duration
        if script.total_duration > self.target_duration * 1.5:
            logger.warning(f"Script too long: {script.total_duration}s")
            return False
        
        # Check if we have content
        if not script.scenes:
            logger.warning("No scenes generated")
            return False
        
        # Check narration
        full_narration = script.get_full_narration()
        if len(full_narration) < 50:
            logger.warning("Narration too short")
            return False
        
        # Security check on output
        for pattern in self.injection_patterns:
            if re.search(pattern, full_narration, re.IGNORECASE):
                logger.warning(f"Output contains potential injection: {pattern}")
                return False
        
        return True
    
    def generate_multiple_styles(
        self,
        extracted_content: Dict[str, Any],
        styles: Optional[List[ScriptStyle]] = None
    ) -> Dict[str, VideoScript]:
        """Generate scripts in multiple styles for comparison"""
        
        if styles is None:
            styles = [
                ScriptStyle.EDUCATIONAL,
                ScriptStyle.CONVERSATIONAL,
                ScriptStyle.ENERGETIC
            ]
        
        scripts = {}
        
        for style in styles:
            try:
                script = self.generate_script(extracted_content, style)
                scripts[style.value] = script
                logger.info(f"Generated {style.value} script")
            except Exception as e:
                logger.error(f"Failed to generate {style.value} script: {e}")
        
        return scripts
    
    def remix_script(
        self,
        script: VideoScript,
        modifications: Dict[str, Any]
    ) -> VideoScript:
        """Remix an existing script with modifications"""
        
        # Create a copy
        new_script = VideoScript(
            title=modifications.get('title', script.title),
            total_duration=script.total_duration,
            style=modifications.get('style', script.style),
            scenes=script.scenes.copy(),
            opening_hook=modifications.get('opening', script.opening_hook),
            closing_message=modifications.get('closing', script.closing_message),
            citations=script.citations,
            metadata=script.metadata.copy()
        )
        
        # Apply scene modifications
        if 'scene_changes' in modifications:
            for scene_num, changes in modifications['scene_changes'].items():
                if 0 <= scene_num < len(new_script.scenes):
                    scene = new_script.scenes[scene_num]
                    if 'narration' in changes:
                        scene.narration = changes['narration']
                    if 'visual' in changes:
                        scene.visual_description = changes['visual']
                    if 'duration' in changes:
                        scene.duration = changes['duration']
        
        # Reoptimize pacing if needed
        if modifications.get('reoptimize_pacing', False):
            new_script.scenes = self._optimize_pacing(
                new_script.scenes,
                modifications.get('target_duration', self.target_duration)
            )
        
        return new_script
    
    def export_for_production(self, script: VideoScript) -> Dict[str, Any]:
        """Export script in production-ready format"""
        
        production_data = {
            'version': '1.0',
            'title': script.title,
            'duration': script.total_duration,
            'fps': 30,
            'resolution': '1080x1920',
            'style': script.style.value,
            
            # Timeline
            'timeline': [],
            
            # Audio track
            'audio_track': {
                'narration': [],
                'timing': []
            },
            
            # Visual track
            'visual_track': [],
            
            # Doodle instructions
            'doodle_track': [],
            
            # Metadata
            'metadata': script.metadata
        }
        
        current_time = 0.0
        
        # Add opening
        production_data['timeline'].append({
            'type': 'opening',
            'start': 0,
            'duration': 3,
            'content': script.opening_hook
        })
        current_time = 3
        
        # Process scenes
        for scene in script.scenes:
            # Timeline entry
            production_data['timeline'].append({
                'type': 'scene',
                'number': scene.scene_number,
                'start': current_time,
                'duration': scene.duration,
                'transition': scene.transition
            })
            
            # Audio track
            production_data['audio_track']['narration'].append(scene.narration)
            production_data['audio_track']['timing'].append({
                'start': current_time,
                'duration': scene.duration,
                'emphasis': scene.emphasis_words
            })
            
            # Visual track
            production_data['visual_track'].append({
                'scene': scene.scene_number,
                'description': scene.visual_description,
                'start': current_time,
                'duration': scene.duration
            })
            
            # Doodle track
            for i, instruction in enumerate(scene.doodle_instructions):
                instruction_duration = scene.duration / max(len(scene.doodle_instructions), 1)
                production_data['doodle_track'].append({
                    'scene': scene.scene_number,
                    'step': i + 1,
                    'instruction': instruction,
                    'start': current_time + (i * instruction_duration),
                    'duration': instruction_duration
                })
            
            current_time += scene.duration
        
        # Add closing
        production_data['timeline'].append({
            'type': 'closing',
            'start': current_time,
            'duration': 3,
            'content': script.closing_message
        })
        
        # Add citations
        production_data['citations'] = script.citations
        
        return production_data


# Utility functions
def create_script_from_text(text: str, style: ScriptStyle = ScriptStyle.EDUCATIONAL) -> VideoScript:
    """Quick function to create a script from plain text"""
    writer = ScriptWriter()
    
    # Create minimal extracted content
    content = {
        'text': text,
        'summary': text[:200],
        'key_concepts': text.split()[:5],
        'headings': [{'text': 'Main Topic', 'level': 1}],
        'bullet_points': [],
        'citations': [],
        'metadata': {'Title': 'Text Input'}
    }
    
    return writer.generate_script(content, style)


# Main demo
if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════╗
    ║   ✏️ ScriptWriter Agent - Test & Demo                ║
    ╚══════════════════════════════════════════════════════╝
    """)
    
    # Create sample content
    sample_content = {
        'text': 'Artificial intelligence is transforming healthcare through diagnostic imaging, drug discovery, and personalized treatment.',
        'summary': 'AI revolutionizes healthcare with better diagnostics and treatments.',
        'headings': [
            {'text': 'AI in Healthcare', 'level': 1},
            {'text': 'Diagnostic Applications', 'level': 2},
            {'text': 'Treatment Optimization', 'level': 2}
        ],
        'bullet_points': [
            {'text': '45% improvement in diagnostic accuracy'},
            {'text': '60% faster drug discovery'},
            {'text': 'Personalized treatment plans'}
        ],
        'key_concepts': ['AI', 'healthcare', 'diagnostics', 'treatment', 'personalization'],
        'citations': [
            {'text': 'Smith et al., 2023', 'type': 'author-year'},
            {'text': '[1]', 'type': 'numbered'}
        ],
        'metadata': {'Title': 'AI Healthcare Revolution'}
    }
    
    # Initialize writer
    writer = ScriptWriter()
    
    print("\n🎬 Generating scripts in multiple styles...\n")
    
    # Generate scripts
    scripts = writer.generate_multiple_styles(
        sample_content,
        [ScriptStyle.EDUCATIONAL, ScriptStyle.CONVERSATIONAL, ScriptStyle.ENERGETIC]
    )
    
    # Display results
    for style_name, script in scripts.items():
        print(f"\n{'='*60}")
        print(f"📝 {style_name.upper()} STYLE")
        print(f"{'='*60}")
        
        print(f"\nTitle: {script.title}")
        print(f"Duration: {script.total_duration:.1f} seconds")
        print(f"Scenes: {len(script.scenes)}")
        print(f"\n🎬 Opening: {script.opening_hook}")
        
        print("\n📑 Scenes:")
        for scene in script.scenes[:3]:  # Show first 3 scenes
            print(f"\nScene {scene.scene_number} ({scene.duration:.1f}s):")
            print(f"  Narration: {scene.narration}")
            print(f"  Visual: {scene.visual_description}")
            print(f"  Transition: {scene.transition}")
        
        print(f"\n🎬 Closing: {script.closing_message}")
        print(f"\nReadability Score: {script.metadata['readability_score']:.1f}")
        print(f"Visual Complexity: {script.metadata['visual_complexity']:.1f}")
    
    # Export one for production
    if scripts:
        first_script = list(scripts.values())[0]
        production_data = writer.export_for_production(first_script)
        
        # Save to file
        with open('script_production.json', 'w') as f:
            json.dump(production_data, f, indent=2)
        
        print(f"\n✅ Production data saved to script_production.json")
        print(f"   Ready for VisualsMaker and Narrator agents!")