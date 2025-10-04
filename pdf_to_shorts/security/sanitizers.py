"""
Advanced sanitizers for different content types
Handles text, images, metadata, and embedded content
"""

import re
import base64
import html
import urllib.parse
from typing import Any, Dict, List, Optional
import bleach
from PIL import Image
import io
import numpy as np
import cv2
import structlog

logger = structlog.get_logger(__name__)

class TextSanitizer:
    """Sanitize text content from PDFs"""
    
    def __init__(self):
        self.max_length = 100000
        
        # Allowed HTML tags for rich text (if any)
        self.allowed_tags = ['p', 'br', 'strong', 'em', 'u']
        self.allowed_attributes = {}
        
        # Unicode categories to filter
        self.suspicious_unicode_ranges = [
            (0x0000, 0x001F),  # Control characters
            (0x007F, 0x009F),  # Control characters
            (0x200B, 0x200F),  # Zero-width characters
            (0x202A, 0x202E),  # Directional formatting
            (0xFFF0, 0xFFFF),  # Specials
        ]
        
        # Homograph detection for IDN attacks
        self.homograph_map = {
            'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p',  # Cyrillic lookalikes
            'ᴀ': 'a', 'ʙ': 'b', 'ᴄ': 'c', 'ᴅ': 'd',  # Small caps
            '０': '0', '１': '1', '２': '2', '３': '3',  # Fullwidth
        }
    
    def sanitize(self, text: str) -> str:
        """Main sanitization method"""
        if not text:
            return ""
        
        # Length check
        if len(text) > self.max_length:
            logger.warning("Text exceeds max length, truncating",
                         length=len(text), max_length=self.max_length)
            text = text[:self.max_length]
        
        # Remove null bytes
        text = text.replace('\x00', '')
        
        # Filter suspicious Unicode
        text = self._filter_unicode(text)
        
        # Normalize homographs
        text = self._normalize_homographs(text)
        
        # Remove control characters
        text = self._remove_control_characters(text)
        
        # Escape HTML entities
        text = html.escape(text)
        
        # Remove excessive whitespace
        text = self._normalize_whitespace(text)
        
        # Remove URLs if suspicious
        text = self._sanitize_urls(text)
        
        # Clean with bleach for extra safety
        text = bleach.clean(text, 
                           tags=self.allowed_tags,
                           attributes=self.allowed_attributes,
                           strip=True)
        
        return text
    
    def _filter_unicode(self, text: str) -> str:
        """Filter suspicious Unicode characters"""
        filtered = []
        for char in text:
            code_point = ord(char)
            is_suspicious = False
            
            for start, end in self.suspicious_unicode_ranges:
                if start <= code_point <= end:
                    is_suspicious = True
                    break
            
            if not is_suspicious:
                filtered.append(char)
        
        return ''.join(filtered)
    
    def _normalize_homographs(self, text: str) -> str:
        """Replace homograph characters with ASCII equivalents"""
        for homograph, ascii_char in self.homograph_map.items():
            text = text.replace(homograph, ascii_char)
        return text
    
    def _remove_control_characters(self, text: str) -> str:
        """Remove all control characters except newlines and tabs"""
        # Keep only printable characters, newlines, and tabs
        return ''.join(char for char in text 
                      if char.isprintable() or char in '\n\t')
    
    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace without removing structure"""
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        
        # Replace multiple newlines with double newline
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove trailing whitespace
        lines = text.split('\n')
        lines = [line.rstrip() for line in lines]
        text = '\n'.join(lines)
        
        return text.strip()
    
    def _sanitize_urls(self, text: str) -> str:
        """Sanitize or remove suspicious URLs"""
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        
        def check_url(match):
            url = match.group(0)
            
            # Parse URL
            try:
                parsed = urllib.parse.urlparse(url)
                
                # Check for suspicious patterns
                suspicious_patterns = [
                    'javascript:', 'data:', 'vbscript:',
                    'file://', 'about:', 'chrome:',
                ]
                
                if any(pattern in url.lower() for pattern in suspicious_patterns):
                    return '[URL REMOVED]'
                
                # Check for IP addresses (potential phishing)
                if re.match(r'\d+\.\d+\.\d+\.\d+', parsed.netloc):
                    return '[URL REMOVED]'
                
                # Check for suspicious TLDs
                suspicious_tlds = ['.tk', '.ml', '.ga', '.cf']
                if any(url.endswith(tld) for tld in suspicious_tlds):
                    return '[URL REMOVED]'
                
                return url
                
            except Exception:
                return '[URL REMOVED]'
        
        return re.sub(url_pattern, check_url, text)


class ImageSanitizer:
    """Sanitize images extracted from PDFs"""
    
    def __init__(self):
        self.max_width = 3000
        self.max_height = 3000
        self.max_file_size = 5 * 1024 * 1024  # 5MB
        self.allowed_formats = ['JPEG', 'PNG', 'GIF']
    
    def sanitize(self, image_data: bytes) -> Optional[bytes]:
        """Sanitize image data"""
        try:
            # Load image
            img = Image.open(io.BytesIO(image_data))
            
            # Check format
            if img.format not in self.allowed_formats:
                logger.warning("Unsupported image format", format=img.format)
                return None
            
            # Check dimensions
            if img.width > self.max_width or img.height > self.max_height:
                logger.warning("Image too large, resizing",
                             width=img.width, height=img.height)
                img.thumbnail((self.max_width, self.max_height), Image.LANCZOS)
            
            # Remove metadata
            img = self._remove_metadata(img)
            
            # Check for steganography
            if self._detect_steganography(img):
                logger.warning("Potential steganography detected")
                return None
            
            # Convert to safe format
            output = io.BytesIO()
            img.save(output, format='PNG', optimize=True)
            sanitized_data = output.getvalue()
            
            # Check file size
            if len(sanitized_data) > self.max_file_size:
                logger.warning("Sanitized image too large", 
                             size=len(sanitized_data))
                return None
            
            return sanitized_data
            
        except Exception as e:
            logger.error("Failed to sanitize image", error=str(e))
            return None
    
    def _remove_metadata(self, img: Image.Image) -> Image.Image:
        """Remove EXIF and other metadata"""
        # Create new image without metadata
        data = list(img.getdata())
        img_without_metadata = Image.new(img.mode, img.size)
        img_without_metadata.putdata(data)
        return img_without_metadata
    
    def _detect_steganography(self, img: Image.Image) -> bool:
        """Basic steganography detection"""
        try:
            # Convert to numpy array
            img_array = np.array(img)
            
            # Check LSB (Least Significant Bit) patterns
            if len(img_array.shape) == 3:  # Color image
                lsb_plane = img_array[:, :, 0] & 1
            else:  # Grayscale
                lsb_plane = img_array & 1
            
            # Statistical analysis of LSB
            # If LSB is too random or too uniform, might be steganography
            unique_ratio = np.unique(lsb_plane).size / lsb_plane.size
            
            if unique_ratio < 0.45 or unique_ratio > 0.55:
                return True
            
            # Check for hidden patterns in frequency domain
            dft = cv2.dft(np.float32(lsb_plane), flags=cv2.DFT_COMPLEX_OUTPUT)
            magnitude = cv2.magnitude(dft[:, :, 0], dft[:, :, 1])
            
            # Look for unusual frequency patterns
            mean_mag = np.mean(magnitude)
            std_mag = np.std(magnitude)
            
            if std_mag > mean_mag * 2:
                return True
            
            return False
            
        except Exception as e:
            logger.error("Steganography detection failed", error=str(e))
            return True  # Fail safe


class MetadataSanitizer:
    """Sanitize PDF metadata"""
    
    def __init__(self):
        self.allowed_keys = [
            'Title', 'Author', 'Subject', 'Creator',
            'Producer', 'CreationDate', 'ModDate'
        ]
        self.max_value_length = 500
    
    def sanitize(self, metadata: Dict[str, Any]) -> Dict[str, str]:
        """Sanitize metadata dictionary"""
        if not metadata:
            return {}
        
        sanitized = {}
        
        for key, value in metadata.items():
            # Only allow whitelisted keys
            if key not in self.allowed_keys:
                logger.debug("Skipping metadata key", key=key)
                continue
            
            # Convert to string
            value_str = str(value)
            
            # Length check
            if len(value_str) > self.max_value_length:
                value_str = value_str[:self.max_value_length]
            
            # Sanitize value
            value_str = self._sanitize_value(value_str)
            
            sanitized[key] = value_str
        
        return sanitized
    
    def _sanitize_value(self, value: str) -> str:
        """Sanitize individual metadata value"""
        # Remove control characters
        value = ''.join(char for char in value if char.isprintable() or char == ' ')
        
        # Remove potential script tags
        value = re.sub(r'<script[^>]*>.*?</script>', '', value, flags=re.IGNORECASE)
        
        # Remove potential SQL
        sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'DROP', 'UNION']
        for keyword in sql_keywords:
            value = re.sub(r'\b' + keyword + r'\b', '', value, flags=re.IGNORECASE)
        
        return value.strip()


class EmbeddedContentSanitizer:
    """Handle embedded content in PDFs"""
    
    def __init__(self):
        self.block_all_embeds = True  # Safest option
        self.max_embed_size = 1024 * 1024  # 1MB
    
    def sanitize(self, embedded_data: bytes, content_type: str) -> Optional[bytes]:
        """Sanitize embedded content"""
        if self.block_all_embeds:
            logger.info("Blocking embedded content", content_type=content_type)
            return None
        
        # Check size
        if len(embedded_data) > self.max_embed_size:
            logger.warning("Embedded content too large", 
                         size=len(embedded_data))
            return None
        
        # Check content type
        safe_types = ['text/plain', 'image/jpeg', 'image/png']
        if content_type not in safe_types:
            logger.warning("Unsafe embedded content type", 
                         content_type=content_type)
            return None
        
        # Additional sanitization based on type
        if content_type == 'text/plain':
            text_sanitizer = TextSanitizer()
            text = embedded_data.decode('utf-8', errors='ignore')
            sanitized_text = text_sanitizer.sanitize(text)
            return sanitized_text.encode('utf-8')
        
        elif content_type.startswith('image/'):
            image_sanitizer = ImageSanitizer()
            return image_sanitizer.sanitize(embedded_data)
        
        return None


class OutputSanitizer:
    """Sanitize final output before sending to user"""
    
    def __init__(self):
        self.max_response_size = 10 * 1024 * 1024  # 10MB
        self.rate_limiter = RateLimiter()
    
    def sanitize_response(self, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize API response"""
        # Check rate limits
        if not self.rate_limiter.check_rate():
            raise Exception("Rate limit exceeded")
        
        # Remove sensitive fields
        sensitive_fields = ['internal_id', 'debug_info', 'stack_trace']
        for field in sensitive_fields:
            response_data.pop(field, None)
        
        # Sanitize strings in response
        text_sanitizer = TextSanitizer()
        sanitized = {}
        
        for key, value in response_data.items():
            if isinstance(value, str):
                sanitized[key] = text_sanitizer.sanitize(value)
            elif isinstance(value, dict):
                sanitized[key] = self.sanitize_response(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    text_sanitizer.sanitize(item) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized


class RateLimiter:
    """Rate limiting for API requests"""
    
    def __init__(self):
        self.requests = []
        self.max_requests_per_minute = 10
        self.max_requests_per_hour = 50
    
    def check_rate(self) -> bool:
        """Check if request is within rate limits"""
        from datetime import datetime, timedelta
        
        now = datetime.now()
        
        # Clean old requests
        self.requests = [req for req in self.requests 
                        if now - req < timedelta(hours=1)]
        
        # Check per-minute limit
        recent_requests = [req for req in self.requests 
                          if now - req < timedelta(minutes=1)]
        if len(recent_requests) >= self.max_requests_per_minute:
            return False
        
        # Check per-hour limit
        if len(self.requests) >= self.max_requests_per_hour:
            return False
        
        # Record request
        self.requests.append(now)
        return True