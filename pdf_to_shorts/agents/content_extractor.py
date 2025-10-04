"""
ContentExtractor Agent - Step 3 Implementation
Robust PDF content extraction with multi-layer defense
Handles text, images, tables, citations, and document structure
"""

import os
import re
import json
import hashlib
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from collections import defaultdict
import warnings
warnings.filterwarnings("ignore")

# PDF Processing
import fitz  # PyMuPDF
import pdfplumber
from pypdf import PdfReader
import pikepdf

# Image Processing
from PIL import Image
import cv2
import numpy as np
from pdf2image import convert_from_path
import pytesseract

# NLP and Structure Detection
from transformers import (
    LayoutLMv3Processor, 
    LayoutLMv3ForTokenClassification,
    pipeline
)
import torch
import spacy
from sentence_transformers import SentenceTransformer

# Utilities
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import threading
import signal

# Import our security components
from security.security_gate import SecurityGate
from security.sanitizers import TextSanitizer, ImageSanitizer
from config import SECURITY_CONFIG, MODEL_CONFIG

logger = structlog.get_logger(__name__)


@dataclass
class ExtractedContent:
    """Data structure for extracted PDF content"""
    text: str
    sections: List[Dict[str, Any]]
    headings: List[Dict[str, Any]]
    bullet_points: List[Dict[str, Any]]
    figures: List[Dict[str, Any]]
    tables: List[Dict[str, Any]]
    citations: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    summary: str
    key_concepts: List[str]
    visual_elements: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2, default=str)


class ContentExtractor:
    """
    Advanced PDF content extraction with security and structure awareness
    Features:
    - Multi-method extraction with fallbacks
    - Layout-aware processing
    - Visual element detection
    - Citation extraction
    - Security validation at each step
    - Resource monitoring
    - Timeout protection
    """
    
    def __init__(self):
        """Initialize the content extractor with models and security"""
        self.security_gate = SecurityGate()
        self.text_sanitizer = TextSanitizer()
        self.image_sanitizer = ImageSanitizer()
        
        # Initialize extraction methods
        self.extractors = {
            'pymupdf': self._extract_with_pymupdf,
            'pdfplumber': self._extract_with_pdfplumber,
            'pypdf': self._extract_with_pypdf,
            'ocr': self._extract_with_ocr,
        }
        
        # Initialize NLP models (lazy loading for performance)
        self._layout_model = None
        self._layout_processor = None
        self._sentence_model = None
        self._nlp = None
        
        # Extraction settings
        self.max_pages = SECURITY_CONFIG["max_pdf_pages"]
        self.max_text_length = SECURITY_CONFIG["max_text_length"]
        self.max_images = SECURITY_CONFIG["max_images_per_pdf"]
        self.extraction_timeout = 30  # seconds per page
        
        # Structure detection patterns
        self.heading_patterns = self._compile_heading_patterns()
        self.citation_patterns = self._compile_citation_patterns()
        self.bullet_patterns = self._compile_bullet_patterns()
        
        # Cache for processed content
        self.cache = {}
        
        logger.info("ContentExtractor initialized")
    
    def _compile_heading_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for heading detection"""
        return [
            re.compile(r'^(?:Chapter|Section|Part)\s+\d+', re.IGNORECASE),
            re.compile(r'^\d+\.?\s+[A-Z][\w\s]+$'),  # 1. Introduction
            re.compile(r'^[A-Z][A-Z\s]{2,}$'),  # ALL CAPS HEADINGS
            re.compile(r'^(?:Introduction|Conclusion|Abstract|Summary|References)', re.IGNORECASE),
            re.compile(r'^[IVX]+\.?\s+[\w\s]+$'),  # Roman numerals
        ]
    
    def _compile_citation_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for citation detection"""
        return [
            re.compile(r'\[(\d+(?:,\s*\d+)*)\]'),  # [1], [1,2,3]
            re.compile(r'\(([A-Z][a-z]+(?:\s+(?:and|&)\s+[A-Z][a-z]+)*,?\s+\d{4}[a-z]?)\)'),  # (Smith, 2023)
            re.compile(r'\b(?:Fig(?:ure)?|Table|Equation|Eq\.?)\s+\d+'),  # Figure 1, Table 2
            re.compile(r'(?:doi|DOI):\s*[\w\.\/-]+'),  # DOI references
        ]
    
    def _compile_bullet_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for bullet point detection"""
        return [
            re.compile(r'^[\•\◦\▪\▫\‣\⁃]\s+'),  # Unicode bullets
            re.compile(r'^[-*+]\s+'),  # Markdown-style bullets
            re.compile(r'^\d+\.\s+'),  # Numbered lists
            re.compile(r'^[a-z]\)\s+'),  # a) b) c) style
            re.compile(r'^[ivx]+\.\s+', re.IGNORECASE),  # Roman numerals
        ]
    
    @property
    def layout_model(self):
        """Lazy load LayoutLM model"""
        if self._layout_model is None:
            try:
                model_name = MODEL_CONFIG["content_extraction"]["model"]
                self._layout_processor = LayoutLMv3Processor.from_pretrained(model_name)
                self._layout_model = LayoutLMv3ForTokenClassification.from_pretrained(model_name)
                logger.info("LayoutLM model loaded")
            except Exception as e:
                logger.error("Failed to load LayoutLM", error=str(e))
                self._layout_model = "failed"
        return self._layout_model if self._layout_model != "failed" else None
    
    @property
    def nlp(self):
        """Lazy load spaCy model"""
        if self._nlp is None:
            try:
                self._nlp = spacy.load("en_core_web_sm")
            except:
                # If not installed, use a simple fallback
                import subprocess
                subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"], 
                             capture_output=True)
                self._nlp = spacy.load("en_core_web_sm")
        return self._nlp
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    def extract(self, pdf_path: str, safe_mode: bool = True) -> ExtractedContent:
        """
        Main extraction method with security checks
        
        Args:
            pdf_path: Path to PDF file
            safe_mode: Whether to use security validation (should always be True in production)
        
        Returns:
            ExtractedContent object with all extracted information
        """
        
        # Security validation
        if safe_mode:
            logger.info("Running security validation", pdf_path=pdf_path)
            is_safe, sanitized_path, security_metadata = self.security_gate.validate_and_sanitize_pdf(pdf_path)
            
            if not is_safe:
                logger.error("PDF failed security validation", 
                           error=security_metadata.get('error'),
                           threats=security_metadata.get('threats', []))
                raise ValueError(f"PDF failed security validation: {security_metadata.get('error')}")
            
            # Use sanitized version
            pdf_path = sanitized_path
            logger.info("Using sanitized PDF", path=sanitized_path)
        
        # Check cache
        file_hash = self._calculate_file_hash(pdf_path)
        if file_hash in self.cache:
            logger.info("Using cached extraction", hash=file_hash[:8])
            return self.cache[file_hash]
        
        try:
            # Extract content using multiple methods
            logger.info("Starting content extraction", pdf_path=pdf_path)
            
            # Primary extraction
            raw_content = self._extract_with_fallback(pdf_path)
            
            # Structure detection
            structured_content = self._detect_structure(raw_content)
            
            # Visual element extraction
            visual_elements = self._extract_visual_elements(pdf_path)
            
            # Citation extraction
            citations = self._extract_citations(raw_content['text'])
            
            # Generate summary and key concepts
            summary = self._generate_summary(raw_content['text'])
            key_concepts = self._extract_key_concepts(raw_content['text'])
            
            # Build final content object
            extracted_content = ExtractedContent(
                text=self.text_sanitizer.sanitize(raw_content['text']),
                sections=structured_content['sections'],
                headings=structured_content['headings'],
                bullet_points=structured_content['bullet_points'],
                figures=visual_elements['figures'],
                tables=visual_elements['tables'],
                citations=citations,
                metadata=self._extract_metadata(pdf_path),
                summary=summary,
                key_concepts=key_concepts,
                visual_elements=visual_elements['all']
            )
            
            # Cache the result
            self.cache[file_hash] = extracted_content
            
            # Clean up if using sanitized file
            if safe_mode and sanitized_path != pdf_path:
                try:
                    os.unlink(sanitized_path)
                except:
                    pass
            
            logger.info("Content extraction complete",
                       text_length=len(extracted_content.text),
                       sections=len(extracted_content.sections),
                       figures=len(extracted_content.figures),
                       citations=len(extracted_content.citations))
            
            return extracted_content
            
        except Exception as e:
            logger.error("Extraction failed", error=str(e))
            raise
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash for caching"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def _extract_with_fallback(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract content using multiple methods with fallback
        """
        content = {
            'text': '',
            'pages': [],
            'images': [],
            'structure': {}
        }
        
        # Try each extraction method
        for method_name, method_func in self.extractors.items():
            try:
                logger.debug(f"Trying extraction method: {method_name}")
                
                # Use timeout for extraction
                with self._timeout_context(self.extraction_timeout * 10):
                    method_content = method_func(pdf_path)
                
                if method_content and method_content.get('text'):
                    # Merge content from different methods
                    if not content['text'] or len(method_content['text']) > len(content['text']):
                        content['text'] = method_content['text']
                    
                    if method_content.get('pages'):
                        content['pages'] = method_content['pages']
                    
                    if method_content.get('images'):
                        content['images'].extend(method_content['images'])
                    
                    logger.debug(f"Extraction with {method_name} successful")
                    
            except Exception as e:
                logger.warning(f"Extraction method {method_name} failed", error=str(e))
                continue
        
        if not content['text']:
            raise ValueError("Failed to extract any text from PDF")
        
        # Sanitize and validate extracted content
        content['text'] = self._validate_text(content['text'])
        content['images'] = self._validate_images(content['images'])
        
        return content
    
    def _extract_with_pymupdf(self, pdf_path: str) -> Dict[str, Any]:
        """Extract using PyMuPDF (fast and reliable)"""
        content = {
            'text': '',
            'pages': [],
            'images': []
        }
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(min(len(doc), self.max_pages)):
                page = doc[page_num]
                
                # Extract text with layout
                page_text = page.get_text("text")
                content['text'] += page_text + '\n'
                
                # Store page structure
                page_dict = page.get_text("dict")
                content['pages'].append({
                    'page_num': page_num,
                    'text': page_text,
                    'blocks': page_dict.get('blocks', []),
                    'width': page_dict.get('width', 0),
                    'height': page_dict.get('height', 0)
                })
                
                # Extract images
                image_list = page.get_images(full=True)
                for img_index, img_info in enumerate(image_list[:5]):  # Limit images per page
                    try:
                        xref = img_info[0]
                        pix = fitz.Pixmap(doc, xref)
                        
                        if pix.n - pix.alpha < 4:  # GRAY or RGB
                            img_data = pix.tobytes("png")
                            content['images'].append({
                                'page': page_num,
                                'index': img_index,
                                'data': img_data,
                                'bbox': img_info[1:5] if len(img_info) > 4 else None
                            })
                        
                        pix = None  # Free memory
                        
                    except Exception as e:
                        logger.debug(f"Failed to extract image", error=str(e))
            
            doc.close()
            
        except Exception as e:
            logger.error("PyMuPDF extraction failed", error=str(e))
            raise
        
        return content
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> Dict[str, Any]:
        """Extract using pdfplumber (good for tables and layout)"""
        content = {
            'text': '',
            'pages': [],
            'images': [],
            'tables': []
        }
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages[:self.max_pages]):
                    # Extract text
                    page_text = page.extract_text() or ''
                    content['text'] += page_text + '\n'
                    
                    # Extract tables
                    tables = page.extract_tables()
                    for table_idx, table in enumerate(tables):
                        if table:
                            content['tables'].append({
                                'page': page_num,
                                'index': table_idx,
                                'data': table
                            })
                    
                    # Store page info with bounding boxes
                    content['pages'].append({
                        'page_num': page_num,
                        'text': page_text,
                        'chars': page.chars[:1000],  # Limit for memory
                        'bbox': page.bbox
                    })
        
        except Exception as e:
            logger.error("pdfplumber extraction failed", error=str(e))
            raise
        
        return content
    
    def _extract_with_pypdf(self, pdf_path: str) -> Dict[str, Any]:
        """Extract using PyPDF (fallback method)"""
        content = {
            'text': '',
            'pages': [],
            'images': []
        }
        
        try:
            reader = PdfReader(pdf_path)
            
            for page_num in range(min(len(reader.pages), self.max_pages)):
                page = reader.pages[page_num]
                
                # Extract text
                page_text = page.extract_text()
                content['text'] += page_text + '\n'
                
                content['pages'].append({
                    'page_num': page_num,
                    'text': page_text
                })
        
        except Exception as e:
            logger.error("PyPDF extraction failed", error=str(e))
            raise
        
        return content
    
    def _extract_with_ocr(self, pdf_path: str) -> Dict[str, Any]:
        """Extract using OCR (for scanned PDFs)"""
        content = {
            'text': '',
            'pages': [],
            'images': []
        }
        
        try:
            # Convert PDF to images
            images = convert_from_path(pdf_path, dpi=150, last_page=self.max_pages)
            
            for page_num, image in enumerate(images):
                # Apply OCR
                page_text = pytesseract.image_to_string(image)
                content['text'] += page_text + '\n'
                
                content['pages'].append({
                    'page_num': page_num,
                    'text': page_text,
                    'ocr': True
                })
        
        except Exception as e:
            logger.error("OCR extraction failed", error=str(e))
            raise
        
        return content
    
    def _detect_structure(self, raw_content: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detect document structure (headings, sections, bullets)
        """
        structured = {
            'sections': [],
            'headings': [],
            'bullet_points': []
        }
        
        text = raw_content['text']
        lines = text.split('\n')
        
        current_section = None
        section_text = []
        
        for line_num, line in enumerate(lines):
            line_stripped = line.strip()
            
            if not line_stripped:
                continue
            
            # Check for headings
            is_heading = False
            for pattern in self.heading_patterns:
                if pattern.match(line_stripped):
                    # Save previous section
                    if current_section and section_text:
                        structured['sections'].append({
                            'title': current_section,
                            'content': '\n'.join(section_text),
                            'start_line': current_section_start,
                            'end_line': line_num - 1
                        })
                    
                    # Start new section
                    current_section = line_stripped
                    current_section_start = line_num
                    section_text = []
                    
                    structured['headings'].append({
                        'text': line_stripped,
                        'line': line_num,
                        'level': self._detect_heading_level(line_stripped)
                    })
                    
                    is_heading = True
                    break
            
            if not is_heading:
                # Check for bullet points
                for pattern in self.bullet_patterns:
                    if pattern.match(line_stripped):
                        structured['bullet_points'].append({
                            'text': pattern.sub('', line_stripped),
                            'line': line_num,
                            'type': 'bullet'
                        })
                        break
                
                # Add to current section
                section_text.append(line_stripped)
        
        # Save last section
        if current_section and section_text:
            structured['sections'].append({
                'title': current_section,
                'content': '\n'.join(section_text),
                'start_line': current_section_start,
                'end_line': len(lines) - 1
            })
        
        return structured
    
    def _detect_heading_level(self, heading_text: str) -> int:
        """Detect heading hierarchy level"""
        if re.match(r'^(?:Chapter|Part)', heading_text, re.IGNORECASE):
            return 1
        elif re.match(r'^\d+\.\s+', heading_text):
            return 2
        elif re.match(r'^\d+\.\d+\s+', heading_text):
            return 3
        elif heading_text.isupper():
            return 2
        else:
            return 3
    
    def _extract_visual_elements(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract and analyze visual elements (figures, diagrams, charts)
        """
        visual_elements = {
            'figures': [],
            'tables': [],
            'all': []
        }
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(min(len(doc), self.max_pages)):
                page = doc[page_num]
                
                # Extract images
                image_list = page.get_images(full=True)
                
                for img_index, img_info in enumerate(image_list[:self.max_images]):
                    try:
                        xref = img_info[0]
                        pix = fitz.Pixmap(doc, xref)
                        
                        if pix.n - pix.alpha < 4:  # GRAY or RGB
                            # Convert to PIL Image
                            img_data = pix.tobytes("png")
                            img = Image.open(io.BytesIO(img_data))
                            
                            # Analyze image type
                            img_type = self._classify_image(img)
                            
                            # Extract caption if available
                            caption = self._extract_image_caption(page, img_info)
                            
                            element = {
                                'page': page_num,
                                'index': img_index,
                                'type': img_type,
                                'caption': caption,
                                'bbox': img_info[1:5] if len(img_info) > 4 else None,
                                'size': (pix.width, pix.height)
                            }
                            
                            visual_elements['all'].append(element)
                            
                            if img_type in ['figure', 'chart', 'diagram']:
                                visual_elements['figures'].append(element)
                            elif img_type == 'table':
                                visual_elements['tables'].append(element)
                        
                        pix = None  # Free memory
                        
                    except Exception as e:
                        logger.debug(f"Failed to process image", error=str(e))
                
                # Also check for vector graphics
                drawings = page.get_drawings()
                if drawings:
                    visual_elements['all'].append({
                        'page': page_num,
                        'type': 'vector_drawing',
                        'items': len(drawings.get('items', []))
                    })
            
            doc.close()
            
        except Exception as e:
            logger.error("Visual element extraction failed", error=str(e))
        
        return visual_elements
    
    def _classify_image(self, img: Image.Image) -> str:
        """
        Classify image type using basic heuristics
        Could be enhanced with ML model
        """
        # Convert to numpy array
        img_array = np.array(img.convert('RGB'))
        
        # Check for chart/graph characteristics
        if self._is_chart(img_array):
            return 'chart'
        
        # Check for table characteristics
        if self._is_table(img_array):
            return 'table'
        
        # Check for diagram
        if self._is_diagram(img_array):
            return 'diagram'
        
        # Default to figure
        return 'figure'
    
    def _is_chart(self, img_array: np.ndarray) -> bool:
        """Detect if image is a chart/graph"""
        # Look for axes lines (horizontal and vertical edges)
        edges = cv2.Canny(cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY), 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=100, maxLineGap=10)
        
        if lines is not None and len(lines) > 5:
            # Check for perpendicular lines (axes)
            horizontal = sum(1 for line in lines if abs(line[0][1] - line[0][3]) < 10)
            vertical = sum(1 for line in lines if abs(line[0][0] - line[0][2]) < 10)
            
            if horizontal > 2 and vertical > 2:
                return True
        
        return False
    
    def _is_table(self, img_array: np.ndarray) -> bool:
        """Detect if image is a table"""
        # Look for grid pattern
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        
        # Detect lines
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, 80, minLineLength=50, maxLineGap=5)
        
        if lines is not None and len(lines) > 10:
            # Count horizontal and vertical lines
            horizontal = sum(1 for line in lines if abs(line[0][1] - line[0][3]) < 5)
            vertical = sum(1 for line in lines if abs(line[0][0] - line[0][2]) < 5)
            
            # Tables have many perpendicular lines
            if horizontal > 5 and vertical > 3:
                return True
        
        return False
    
    def _is_diagram(self, img_array: np.ndarray) -> bool:
        """Detect if image is a diagram"""
        # Check for shapes and connectors
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        
        # Find contours
        contours, _ = cv2.findContours(gray, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Diagrams often have multiple distinct shapes
        if len(contours) > 3:
            # Check for regular shapes (rectangles, circles)
            shape_count = 0
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 100:  # Filter small noise
                    perimeter = cv2.arcLength(contour, True)
                    approx = cv2.approxPolyDP(contour, 0.04 * perimeter, True)
                    
                    if len(approx) in [3, 4, 5]:  # Triangle, rectangle, pentagon
                        shape_count += 1
                    elif len(approx) > 6:  # Possibly circle
                        shape_count += 1
            
            if shape_count >= 2:
                return True
        
        return False
    
    def _extract_image_caption(self, page, img_info) -> Optional[str]:
        """Extract caption text near image"""
        try:
            # Get image bbox
            if len(img_info) > 4:
                img_rect = fitz.Rect(img_info[1:5])
                
                # Look for text below image
                search_rect = fitz.Rect(
                    img_rect.x0,
                    img_rect.y1,
                    img_rect.x1,
                    min(img_rect.y1 + 50, page.rect.height)
                )
                
                text = page.get_text("text", clip=search_rect).strip()
                
                # Check if it looks like a caption
                if text and (text.startswith(('Fig', 'Figure', 'Table')) or len(text) < 200):
                    return text
        
        except Exception as e:
            logger.debug("Failed to extract caption", error=str(e))
        
        return None
    
    def _extract_citations(self, text: str) -> List[Dict[str, Any]]:
        """Extract citations and references from text"""
        citations = []
        seen = set()
        
        for pattern in self.citation_patterns:
            matches = pattern.finditer(text)
            for match in matches:
                citation_text = match.group(0)
                
                if citation_text not in seen:
                    seen.add(citation_text)
                    
                    citation = {
                        'text': citation_text,
                        'type': self._classify_citation(citation_text),
                        'position': match.start(),
                        'context': text[max(0, match.start()-50):min(len(text), match.end()+50)]
                    }
                    
                    citations.append(citation)
        
        return citations
    
    def _classify_citation(self, citation_text: str) -> str:
        """Classify citation type"""
        if re.match(r'\[\d+\]', citation_text):
            return 'numbered'
        elif re.match(r'\([^)]+\d{4}', citation_text):
            return 'author-year'
        elif 'Fig' in citation_text or 'Table' in citation_text:
            return 'figure-table'
        elif 'doi' in citation_text.lower():
            return 'doi'
        else:
            return 'other'
    
    def _generate_summary(self, text: str) -> str:
        """Generate a brief summary of the content"""
        # Limit text length for summary
        text_for_summary = text[:5000] if len(text) > 5000 else text
        
        # Simple extractive summary (can be replaced with transformers)
        sentences = text_for_summary.split('.')
        
        # Take first few sentences and key sentences
        summary_sentences = []
        
        # First sentence (usually important)
        if sentences:
            summary_sentences.append(sentences[0].strip())
        
        # Look for sentences with keywords
        keywords = ['conclusion', 'result', 'found', 'show', 'demonstrate', 'important']
        for sentence in sentences[1:]:
            if any(keyword in sentence.lower() for keyword in keywords):
                summary_sentences.append(sentence.strip())
                if len(summary_sentences) >= 3:
                    break
        
        # If not enough, add more from beginning
        if len(summary_sentences) < 3:
            for sentence in sentences[1:4]:
                if sentence.strip() and sentence.strip() not in summary_sentences:
                    summary_sentences.append(sentence.strip())
        
        summary = '. '.join(summary_sentences[:3]) + '.'
        
        # Sanitize summary
        return self.text_sanitizer.sanitize(summary)
    
    def _extract_key_concepts(self, text: str) -> List[str]:
        """Extract key concepts and terms from text"""
        key_concepts = []
        
        # Use NLP to extract noun phrases
        try:
            if self.nlp:
                doc = self.nlp(text[:10000])  # Limit for performance
                
                # Extract noun chunks
                noun_phrases = [chunk.text.lower() for chunk in doc.noun_chunks]
                
                # Count frequency
                phrase_freq = defaultdict(int)
                for phrase in noun_phrases:
                    if len(phrase) > 3 and len(phrase.split()) <= 3:
                        phrase_freq[phrase] += 1
                
                # Get top concepts
                top_phrases = sorted(phrase_freq.items(), key=lambda x: x[1], reverse=True)
                key_concepts = [phrase for phrase, freq in top_phrases[:10] if freq > 1]
        
        except Exception as e:
            logger.debug("Failed to extract key concepts with NLP", error=str(e))
        
        # Fallback: Extract capitalized terms
        if not key_concepts:
            capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
            term_freq = defaultdict(int)
            
            for term in capitalized:
                if len(term) > 3:
                    term_freq[term] += 1
            
            top_terms = sorted(term_freq.items(), key=lambda x: x[1], reverse=True)
            key_concepts = [term for term, freq in top_terms[:10] if freq > 2]
        
        return key_concepts
    
    def _extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Extract PDF metadata"""
        metadata = {}
        
        try:
            with pikepdf.open(pdf_path) as pdf:
                if pdf.metadata:
                    for key in pdf.metadata.keys():
                        value = pdf.metadata.get(key)
                        if value:
                            metadata[key] = str(value)
                
                metadata['pages'] = len(pdf.pages)
                metadata['version'] = str(pdf.pdf_version)
        
        except Exception as e:
            logger.debug("Failed to extract metadata", error=str(e))
        
        return metadata
    
    def _validate_text(self, text: str) -> str:
        """Validate and clean extracted text"""
        if not text:
            return ""
        
        # Check length
        if len(text) > self.max_text_length:
            logger.warning("Text exceeds maximum length, truncating")
            text = text[:self.max_text_length]
        
        # Basic cleaning
        text = re.sub(r'\x00', '', text)  # Remove null bytes
        text = re.sub(r'[\x01-\x08\x0b-\x0c\x0e-\x1f\x7f]', '', text)  # Remove control chars
        
        # Fix common extraction issues
        text = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text)  # Add space between camelCase
        text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
        
        return text.strip()
    
    def _validate_images(self, images: List[Dict]) -> List[Dict]:
        """Validate and limit extracted images"""
        validated = []
        
        for img in images[:self.max_images]:
            if img.get('data'):
                # Sanitize image data
                try:
                    sanitized = self.image_sanitizer.sanitize(img['data'])
                    if sanitized:
                        img['data'] = sanitized
                        validated.append(img)
                except Exception as e:
                    logger.debug("Failed to validate image", error=str(e))
        
        return validated
    
    @contextmanager
    def _timeout_context(self, seconds: int):
        """Context manager for timeout protection"""
        def timeout_handler(signum, frame):
            raise TimeoutError(f"Operation timed out after {seconds} seconds")
        
        # Set the timeout handler
        if hasattr(signal, 'SIGALRM'):
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(seconds)
            
            try:
                yield
            finally:
                signal.alarm(0)  # Disable alarm
        else:
            # Fallback for Windows
            yield
    
    def get_content_for_video(self, extracted: ExtractedContent) -> Dict[str, Any]:
        """
        Prepare content specifically for video generation
        Returns simplified, visual-friendly content
        """
        video_content = {
            'main_points': [],
            'visual_cues': [],
            'narration_script': '',
            'citations': []
        }
        
        # Extract main points (for doodles)
        main_points = []
        
        # Use headings as main points
        for heading in extracted.headings[:5]:  # Max 5 for 60s video
            main_points.append({
                'text': heading['text'],
                'type': 'heading',
                'visual': self._suggest_visual_for_text(heading['text'])
            })
        
        # Add key bullet points
        for bullet in extracted.bullet_points[:5]:
            main_points.append({
                'text': bullet['text'],
                'type': 'bullet',
                'visual': self._suggest_visual_for_text(bullet['text'])
            })
        
        video_content['main_points'] = main_points
        
        # Generate visual cues
        for point in main_points:
            video_content['visual_cues'].append({
                'scene': point['text'][:50],
                'visual': point['visual'],
                'duration': 12  # seconds
            })
        
        # Create narration script
        narration_parts = [extracted.summary]
        for point in main_points[:3]:
            narration_parts.append(f"Key point: {point['text']}")
        
        video_content['narration_script'] = ' '.join(narration_parts)
        
        # Add citation info
        video_content['citations'] = [
            f"Source: {extracted.metadata.get('Title', 'PDF Document')}"
        ]
        
        return video_content
    
    def _suggest_visual_for_text(self, text: str) -> str:
        """
        Suggest a doodle visual based on text content
        This maps concepts to simple visual metaphors
        """
        text_lower = text.lower()
        
        # Concept to visual mapping
        visual_map = {
            'increase': 'arrow pointing up',
            'decrease': 'arrow pointing down',
            'growth': 'growing plant',
            'decline': 'falling graph',
            'process': 'flow chart with arrows',
            'cycle': 'circular arrows',
            'comparison': 'balance scale',
            'idea': 'light bulb',
            'question': 'question mark',
            'solution': 'puzzle pieces fitting',
            'problem': 'tangled lines',
            'success': 'trophy or star',
            'failure': 'broken object',
            'connection': 'chain links',
            'network': 'connected dots',
            'data': 'bar chart',
            'analysis': 'magnifying glass',
            'time': 'clock',
            'money': 'dollar sign',
            'people': 'stick figures',
            'communication': 'speech bubbles',
            'technology': 'computer or gear',
            'innovation': 'rocket ship',
            'strategy': 'chess pieces',
            'goal': 'target with arrow',
        }
        
        # Check for keywords
        for keyword, visual in visual_map.items():
            if keyword in text_lower:
                return visual
        
        # Default visuals based on text patterns
        if any(word in text_lower for word in ['how', 'why', 'what']):
            return 'question mark with thought bubble'
        elif any(word in text_lower for word in ['first', 'second', 'step']):
            return 'numbered list or steps'
        elif any(word in text_lower for word in ['vs', 'versus', 'compared']):
            return 'two items with vs in middle'
        else:
            return 'simple text bubble'


# Demonstration and testing
if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════╗
    ║   📄 ContentExtractor Agent - Test & Demo            ║
    ╚══════════════════════════════════════════════════════╝
    """)
    
    # Initialize extractor
    extractor = ContentExtractor()
    
    # Test with a sample PDF (you need to provide one)
    test_pdf = "tests/test_samples/sample.pdf"
    
    if Path(test_pdf).exists():
        print(f"\n🔍 Extracting content from: {test_pdf}\n")
        
        try:
            # Extract content
            content = extractor.extract(test_pdf, safe_mode=True)
            
            # Display results
            print("📊 Extraction Results:")
            print(f"  • Text length: {len(content.text)} characters")
            print(f"  • Sections found: {len(content.sections)}")
            print(f"  • Headings detected: {len(content.headings)}")
            print(f"  • Bullet points: {len(content.bullet_points)}")
            print(f"  • Figures/Images: {len(content.figures)}")
            print(f"  • Tables: {len(content.tables)}")
            print(f"  • Citations: {len(content.citations)}")
            print(f"  • Key concepts: {', '.join(content.key_concepts[:5])}")
            
            print(f"\n📝 Summary:\n{content.summary}\n")
            
            # Get video-ready content
            video_content = extractor.get_content_for_video(content)
            print("🎥 Video Content Prepared:")
            print(f"  • Main points: {len(video_content['main_points'])}")
            print(f"  • Visual cues: {len(video_content['visual_cues'])}")
            
            # Save extracted content
            output_file = "extracted_content.json"
            with open(output_file, 'w') as f:
                json.dump(content.to_dict(), f, indent=2, default=str)
            print(f"\n✅ Content saved to: {output_file}")
            
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            import traceback
            traceback.print_exc()
    
    else:
        print(f"⚠️  No test PDF found at {test_pdf}")
        print("\nCreate a test PDF with:")
        print("""
from reportlab.pdfgen import canvas

c = canvas.Canvas("tests/test_samples/sample.pdf")
c.drawString(100, 750, "Test PDF for ContentExtractor")
c.drawString(100, 700, "Chapter 1: Introduction")
c.drawString(100, 650, "This is a test document with:")
c.drawString(100, 600, "• Bullet point 1")
c.drawString(100, 550, "• Bullet point 2")
c.drawString(100, 500, "Figure 1: Test diagram")
c.drawString(100, 450, "According to Smith (2023), this is a citation.")
c.save()
        """)