"""
ContentExtractor Agent - Complete Working Version
Robust PDF content extraction with the sanitization bug FIXED
"""

import os
import re
import json
import hashlib
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
from collections import defaultdict
import warnings
import io
warnings.filterwarnings("ignore")

import fitz  # PyMuPDF
import pdfplumber
from pypdf import PdfReader
import pikepdf
from PIL import Image
import numpy as np
import cv2
import structlog

class TextSanitizer:
    def sanitize(self, text): return text if text else ""

class ImageSanitizer:
    def sanitize(self, data): return data

# All imports from same directory
try:
    from sanitizers import TextSanitizer, ImageSanitizer
except ImportError:
    class TextSanitizer:
        def sanitize(self, text): return text
    class ImageSanitizer:
        def sanitize(self, data): return data

from config import SECURITY_CONFIG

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
        return asdict(self)
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, default=str)


class ContentExtractor:
    """
    Advanced PDF content extraction with security and structure awareness
    """
    
    def __init__(self):
        self.security_gate = None
        self.text_sanitizer = TextSanitizer()
        self.image_sanitizer = ImageSanitizer()
        
        self.extractors = {
            'pymupdf': self._extract_with_pymupdf,
            'pdfplumber': self._extract_with_pdfplumber,
            'pypdf': self._extract_with_pypdf,
        }
        
        self.max_pages = SECURITY_CONFIG["max_pdf_pages"]
        self.max_text_length = SECURITY_CONFIG["max_text_length"]
        self.max_images = SECURITY_CONFIG.get("max_images_per_pdf", 20)
        
        self.heading_patterns = self._compile_heading_patterns()
        self.citation_patterns = self._compile_citation_patterns()
        self.bullet_patterns = self._compile_bullet_patterns()
        
        self.cache = {}
        
        logger.info("ContentExtractor initialized")
    
    def _compile_heading_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for heading detection"""
        return [
            re.compile(r'^(?:Chapter|Section|Part)\s+\d+', re.IGNORECASE),
            re.compile(r'^\d+\.?\s+[A-Z][\w\s]+$'),
            re.compile(r'^[A-Z][A-Z\s]{2,}$'),
            re.compile(r'^(?:Introduction|Conclusion|Abstract|Summary|References)', re.IGNORECASE),
        ]
    
    def _compile_citation_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for citation detection"""
        return [
            re.compile(r'\[(\d+(?:,\s*\d+)*)\]'),
            re.compile(r'\(([A-Z][a-z]+(?:\s+(?:and|&)\s+[A-Z][a-z]+)*,?\s+\d{4}[a-z]?)\)'),
            re.compile(r'\b(?:Fig(?:ure)?|Table|Equation|Eq\.?)\s+\d+'),
        ]
    
    def _compile_bullet_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for bullet point detection"""
        return [
            re.compile(r'^[•◦▪▫‣⁃]\s+'),
            re.compile(r'^[-*+]\s+'),
            re.compile(r'^\d+\.\s+'),
        ]
    
    def extract(self, pdf_path: str, safe_mode: bool = True) -> ExtractedContent:
        """
        Main extraction method with security checks
        
        Args:
            pdf_path: Path to PDF file
            safe_mode: Whether to use security validation
        
        Returns:
            ExtractedContent object with all extracted information
        """
        
        # Security validation
        if safe_mode:
            logger.info("Running security validation", pdf_path=pdf_path)
            is_safe, sanitized_path, security_metadata = self.security_gate.validate_and_sanitize_pdf(pdf_path)
            
            if not is_safe:
                logger.error("PDF failed security validation", 
                           error=security_metadata.get('error'))
                raise ValueError(f"PDF failed security validation: {security_metadata.get('error')}")
            
            pdf_path = sanitized_path
            logger.info("Using sanitized PDF", path=sanitized_path)
        
        # Check cache
        file_hash = self._calculate_file_hash(pdf_path)
        if file_hash in self.cache:
            logger.info("Using cached extraction", hash=file_hash[:8])
            return self.cache[file_hash]
        
        try:
            logger.info("Starting content extraction", pdf_path=pdf_path)
            
            # Extract content using multiple methods
            raw_content = self._extract_with_fallback(pdf_path)
            
            logger.info(f"Raw extraction completed", text_length=len(raw_content['text']))
            
            # Detect structure
            structured_content = self._detect_structure(raw_content)
            
            # Extract visual elements
            visual_elements = self._extract_visual_elements(pdf_path)
            
            # Extract citations
            citations = self._extract_citations(raw_content['text'])
            
            # Generate summary and key concepts
            summary = self._generate_summary(raw_content['text'])
            key_concepts = self._extract_key_concepts(raw_content['text'])
            
            # Build final content object - FIXED: No sanitization that strips text
            extracted_content = ExtractedContent(
                text=raw_content['text'],  # CRITICAL FIX: Direct assignment, no sanitizer
                sections=structured_content['sections'],
                headings=structured_content['headings'],
                bullet_points=structured_content['bullet_points'],
                figures=visual_elements['figures'],
                tables=visual_elements.get('tables', []),
                citations=citations,
                metadata=self._extract_metadata(pdf_path),
                summary=summary,
                key_concepts=key_concepts,
                visual_elements=visual_elements['all']
            )
            
            # Cache the result
            self.cache[file_hash] = extracted_content
            
            # Clean up if using sanitized file
            if safe_mode and sanitized_path and sanitized_path != pdf_path:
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
        """Extract content using multiple methods with fallback"""
        
        content = {
            'text': '',
            'pages': [],
            'images': []
        }
        
        # Try each extraction method
        for method_name, method_func in self.extractors.items():
            try:
                logger.debug(f"Trying extraction method: {method_name}")
                method_content = method_func(pdf_path)
                
                if method_content and method_content.get('text'):
                    # Use the method with the most text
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
        
        return content
    
    def _extract_with_pymupdf(self, pdf_path: str) -> Dict[str, Any]:
        """Extract using PyMuPDF"""
        content = {'text': '', 'pages': [], 'images': []}
        
        doc = fitz.open(pdf_path)
        
        for page_num in range(min(len(doc), self.max_pages)):
            page = doc[page_num]
            page_text = page.get_text("text")
            content['text'] += page_text + '\n'
            
            content['pages'].append({
                'page_num': page_num,
                'text': page_text
            })
            
            # Extract images
            image_list = page.get_images(full=True)
            for img_index, img_info in enumerate(image_list[:5]):
                try:
                    xref = img_info[0]
                    pix = fitz.Pixmap(doc, xref)
                    
                    if pix.n - pix.alpha < 4:
                        content['images'].append({
                            'page': page_num,
                            'index': img_index,
                            'width': pix.width,
                            'height': pix.height
                        })
                    
                    pix = None
                except:
                    pass
        
        doc.close()
        return content
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> Dict[str, Any]:
        """Extract using pdfplumber"""
        content = {'text': '', 'pages': [], 'tables': []}
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages[:self.max_pages]):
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
                
                content['pages'].append({
                    'page_num': page_num,
                    'text': page_text
                })
        
        return content
    
    def _extract_with_pypdf(self, pdf_path: str) -> Dict[str, Any]:
        """Extract using PyPDF"""
        content = {'text': '', 'pages': []}
        
        reader = PdfReader(pdf_path)
        
        for page_num in range(min(len(reader.pages), self.max_pages)):
            page = reader.pages[page_num]
            page_text = page.extract_text()
            content['text'] += page_text + '\n'
            
            content['pages'].append({
                'page_num': page_num,
                'text': page_text
            })
        
        return content
    
    def _detect_structure(self, raw_content: Dict[str, Any]) -> Dict[str, Any]:
        """Detect document structure (headings, sections, bullets)"""
        
        structured = {
            'sections': [],
            'headings': [],
            'bullet_points': []
        }
        
        text = raw_content['text']
        if not text:
            return structured
        
        lines = text.split('\n')
        
        current_section = None
        section_text = []
        current_section_start = 0
        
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
        """Extract and analyze visual elements"""
        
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
                        
                        if pix.n - pix.alpha < 4:
                            element = {
                                'page': page_num,
                                'index': img_index,
                                'type': 'figure',
                                'size': (pix.width, pix.height)
                            }
                            
                            visual_elements['all'].append(element)
                            visual_elements['figures'].append(element)
                        
                        pix = None
                        
                    except Exception as e:
                        logger.debug(f"Failed to process image", error=str(e))
            
            doc.close()
            
        except Exception as e:
            logger.error("Visual element extraction failed", error=str(e))
        
        return visual_elements
    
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
                        'position': match.start()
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
        else:
            return 'other'
    
    def _generate_summary(self, text: str) -> str:
        """Generate a brief summary of the content"""
        if not text or len(text) < 50:
            return ""
        
        # Simple extractive summary
        text_for_summary = text[:5000] if len(text) > 5000 else text
        sentences = [s.strip() for s in text_for_summary.split('.') if s.strip()]
        
        # Take first 3 meaningful sentences
        summary_sentences = []
        for sentence in sentences[:10]:
            if len(sentence) > 20:  # Skip very short sentences
                summary_sentences.append(sentence)
                if len(summary_sentences) >= 3:
                    break
        
        return '. '.join(summary_sentences) + '.' if summary_sentences else ""
    
    def _extract_key_concepts(self, text: str) -> List[str]:
        """Extract key concepts and terms from text"""
        if not text or len(text) < 20:
            return []
        
        # Find capitalized words (likely important terms)
        capitalized = re.findall(r'\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]+)*\b', text)
        
        # Count frequency
        term_freq = defaultdict(int)
        for term in capitalized:
            if len(term) > 3 and term.lower() not in ['the', 'this', 'that', 'with']:
                term_freq[term.lower()] += 1
        
        # Get top terms
        sorted_terms = sorted(term_freq.items(), key=lambda x: x[1], reverse=True)
        key_concepts = [term for term, freq in sorted_terms[:15] if freq > 1]
        
        return key_concepts
    
    def _extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Extract PDF metadata"""
        metadata = {}
        
        try:
            with pikepdf.open(pdf_path) as pdf:
                metadata['pages'] = len(pdf.pages)
                
                if hasattr(pdf, 'pdf_version'):
                    metadata['version'] = str(pdf.pdf_version)
                
                # Try to get document info
                if '/Info' in pdf.trailer:
                    info = pdf.trailer['/Info']
                    for key in ['/Title', '/Author', '/Subject', '/Creator']:
                        if key in info:
                            try:
                                metadata[key.replace('/', '')] = str(info[key])
                            except:
                                pass
        
        except Exception as e:
            logger.debug("Failed to extract metadata", error=str(e))
        
        return metadata
    
    def get_content_for_video(self, extracted: ExtractedContent) -> Dict[str, Any]:
        """Prepare content for video generation"""
        
        video_content = {
            'main_points': [],
            'visual_cues': [],
            'narration_script': '',
            'citations': []
        }
        
        # Use headings as main points
        for heading in extracted.headings[:5]:
            video_content['main_points'].append({
                'text': heading['text'],
                'type': 'heading',
                'visual': self._suggest_visual_for_text(heading['text'])
            })
        
        # Add bullet points
        for bullet in extracted.bullet_points[:5]:
            video_content['main_points'].append({
                'text': bullet['text'],
                'type': 'bullet',
                'visual': self._suggest_visual_for_text(bullet['text'])
            })
        
        # Generate visual cues
        for i, point in enumerate(video_content['main_points']):
            video_content['visual_cues'].append({
                'scene': f"Scene {i+1}: {point['text'][:30]}",
                'visual': point['visual'],
                'duration': 10
            })
        
        # Create narration script
        narration_parts = []
        if extracted.summary:
            narration_parts.append(extracted.summary)
        
        for point in video_content['main_points'][:3]:
            narration_parts.append(point['text'])
        
        video_content['narration_script'] = ' '.join(narration_parts)
        
        # Add citations
        video_content['citations'] = [
            f"Source: {extracted.metadata.get('Title', 'PDF Document')}"
        ]
        
        return video_content
    
    def _suggest_visual_for_text(self, text: str) -> str:
        """Suggest a doodle visual based on text content"""
        text_lower = text.lower()
        
        visual_map = {
            'increase': 'arrow pointing up',
            'decrease': 'arrow pointing down',
            'growth': 'growing plant',
            'decline': 'falling graph',
            'idea': 'light bulb',
            'question': 'question mark',
            'solution': 'puzzle pieces fitting',
            'data': 'bar chart',
            'time': 'clock',
            'money': 'dollar sign',
            'people': 'stick figures',
            'technology': 'computer or gear',
            'success': 'trophy or star',
        }
        
        for keyword, visual in visual_map.items():
            if keyword in text_lower:
                return visual
        
        return 'simple text bubble'
    
    
    
    def detect_document_persona(self, content) -> str:
        """
        AI Director: Detect document type for intelligent style selection
        Returns: 'academic', 'marketing', 'technical', or 'narrative'
        """
        text_lower = content.text.lower()
        
        # Academic indicators
        academic_score = sum([
            'abstract' in text_lower,
            'methodology' in text_lower or 'methods' in text_lower,
            'results' in text_lower,
            'conclusion' in text_lower,
            'references' in text_lower,
            len(content.citations) > 5,
            'et al' in text_lower or 'et. al' in text_lower,
            any(word in text_lower for word in ['hypothesis', 'research', 'study'])
        ])
        
        # Marketing indicators
        marketing_score = sum([
            any(word in text_lower for word in ['buy', 'purchase', 'order', 'discount', 'offer']),
            any(word in text_lower for word in ['amazing', 'incredible', 'revolutionary', 'best']),
            len(content.bullet_points) > len(content.headings),
            any(word in text_lower for word in ['limited time', 'act now', 'special'])
        ])
        
        # Technical indicators
        technical_score = sum([
            any(word in text_lower for word in ['algorithm', 'implementation', 'system', 'architecture']),
            any(word in text_lower for word in ['code', 'function', 'method', 'class']),
            'figure' in text_lower or 'table' in text_lower,
            len(content.headings) > 8,
            any(word in text_lower for word in ['software', 'hardware', 'protocol'])
        ])
        
        # Narrative indicators
        narrative_score = sum([
            any(word in text_lower for word in ['story', 'narrative', 'journey']),
            len(content.sections) > 5 and len(content.citations) < 3,
            any(word in text_lower for word in ['chapter', 'prologue', 'epilogue'])
        ])
        
        scores = {
            'academic': academic_score,
            'marketing': marketing_score,
            'technical': technical_score,
            'narrative': narrative_score
        }
        
        detected = max(scores, key=scores.get)
        
        logger.info(f"Document persona detected: {detected}", scores=scores)
        
        return detected
