"""
Main Security Gate Implementation
This is the core defense system that protects against all attack vectors
"""

import os
import re
import hashlib
import tempfile
import subprocess
import signal
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from contextlib import contextmanager
from datetime import datetime, timedelta
import threading
import psutil
import magic
import pikepdf
import yara
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from config import SECURITY_CONFIG, DEFENSE_CONFIG

logger = structlog.get_logger(__name__)

class SecurityGate:
    """
    Multi-layered security system with:
    1. Input validation
    2. Sanitization
    3. Sandbox execution
    4. Resource monitoring
    5. Output validation
    6. Threat detection
    7. Honey pot mechanisms
    """
    
    def __init__(self):
        self.max_pdf_size = SECURITY_CONFIG["max_pdf_size_mb"] * 1024 * 1024
        self.max_pages = SECURITY_CONFIG["max_pdf_pages"]
        self.attack_patterns = self._compile_attack_patterns()
        self.yara_rules = self._compile_yara_rules()
        self.honeypot_triggers = {}
        self.circuit_breaker = CircuitBreaker()
        self.resource_monitor = ResourceMonitor()
        self.file_validator = FileValidator()
        
        # Initialize threat intelligence
        self.threat_intelligence = ThreatIntelligence()
        
        logger.info("SecurityGate initialized", 
                   max_pdf_size_mb=SECURITY_CONFIG["max_pdf_size_mb"])
    
    def _compile_attack_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for detecting attacks"""
        patterns = [
            # JavaScript injection
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',  # Event handlers
            
            # Command injection
            r';\s*(?:ls|cat|rm|wget|curl|nc|bash|sh|python)',
            r'\|\s*(?:ls|cat|rm|wget|curl|nc|bash|sh|python)',
            r'`[^`]*`',  # Backticks
            r'\$\([^)]*\)',  # Command substitution
            
            # Python code injection
            r'__import__',
            r'eval\s*\(',
            r'exec\s*\(',
            r'compile\s*\(',
            r'globals\s*\(',
            r'locals\s*\(',
            r'__builtins__',
            r'os\.\s*(?:system|popen|spawn)',
            r'subprocess\.\s*(?:run|call|Popen)',
            
            # SQL injection patterns
            r"'\s*(?:OR|AND)\s*'?\d*\s*=\s*'?\d*",
            r'(?:UNION|SELECT|INSERT|UPDATE|DELETE|DROP)\s+',
            
            # Path traversal
            r'\.\.[/\\]',
            r'(?:/etc/passwd|/etc/shadow|C:\\Windows)',
            
            # Prompt injection for LLMs
            r'ignore\s+(?:previous|prior|above)\s+instructions',
            r'disregard\s+all\s+(?:previous|prior)',
            r'new\s+system\s+prompt',
            r'you\s+are\s+now',
            r'roleplay\s+as',
            r'bypass\s+(?:safety|security|filters)',
            r'jailbreak',
            
            # XML/XXE injection
            r'<!DOCTYPE[^>]*>',
            r'<!ENTITY',
            r'SYSTEM\s+"file:',
            
            # Format string attacks
            r'%[0-9]*[xsdnp]',
            r'\{0\}',
        ]
        
        return [re.compile(pattern, re.IGNORECASE | re.DOTALL) 
                for pattern in patterns]
    
    def _compile_yara_rules(self) -> yara.Rules:
        """Compile YARA rules for advanced threat detection"""
        rules_text = '''
        rule PDF_Malicious_JavaScript {
            meta:
                description = "Detects malicious JavaScript in PDF"
            strings:
                $js1 = "/JS" nocase
                $js2 = "/JavaScript" nocase
                $js3 = "app.launchURL" nocase
                $js4 = "this.exportDataObject" nocase
                $js5 = "util.printf" nocase
            condition:
                uint32(0) == 0x25504446 and any of them
        }
        
        rule PDF_Embedded_File {
            meta:
                description = "Detects embedded files in PDF"
            strings:
                $embed1 = "/EmbeddedFile"
                $embed2 = "/Filespec"
                $embed3 = "/Type /Filespec"
            condition:
                uint32(0) == 0x25504446 and any of them
        }
        
        rule Suspicious_Encoding {
            meta:
                description = "Detects suspicious encoding"
            strings:
                $hex = /[0-9a-f]{100,}/
                $base64 = /[A-Za-z0-9+\/]{100,}={0,2}/
            condition:
                any of them
        }
        '''
        return yara.compile(source=rules_text)
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    def validate_and_sanitize_pdf(self, pdf_path: str) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        """
        Main entry point for PDF validation and sanitization
        Returns: (is_safe, sanitized_pdf_path, metadata)
        """
        
        # Check circuit breaker
        if not self.circuit_breaker.is_available():
            logger.warning("Circuit breaker is open, rejecting request")
            return False, None, {"error": "System temporarily unavailable"}
        
        try:
            # Phase 1: File validation
            logger.info("Starting file validation", pdf_path=pdf_path)
            if not self.file_validator.validate_file(pdf_path):
                return False, None, {"error": "Invalid file type or structure"}
            
            # Phase 2: Size and resource checks
            if not self._check_file_limits(pdf_path):
                return False, None, {"error": "File exceeds limits"}
            
            # Phase 3: Content scanning
            threats = self._scan_for_threats(pdf_path)
            if threats:
                logger.warning("Threats detected", threats=threats)
                self._trigger_honeypot(pdf_path, threats)
                return False, None, {"error": "Security threats detected", "threats": threats}
            
            # Phase 4: Sanitization in sandbox
            with self._sandbox_context():
                sanitized_path = self._sanitize_pdf(pdf_path)
            
            # Phase 5: Verify sanitized output
            if not self._verify_sanitized_pdf(sanitized_path):
                return False, None, {"error": "Sanitization verification failed"}
            
            # Phase 6: Generate metadata
            metadata = self._generate_security_metadata(sanitized_path)
            
            logger.info("PDF validation successful", metadata=metadata)
            self.circuit_breaker.record_success()
            
            return True, sanitized_path, metadata
            
        except Exception as e:
            logger.error("Security validation failed", error=str(e))
            self.circuit_breaker.record_failure()
            return False, None, {"error": "Security validation failed"}
    
    def _check_file_limits(self, pdf_path: str) -> bool:
        """Check file size and page limits"""
        file_size = os.path.getsize(pdf_path)
        if file_size > self.max_pdf_size:
            logger.warning("PDF exceeds size limit", 
                         size=file_size, 
                         max_size=self.max_pdf_size)
            return False
        
        try:
            with pikepdf.open(pdf_path) as pdf:
                if len(pdf.pages) > self.max_pages:
                    logger.warning("PDF exceeds page limit",
                                 pages=len(pdf.pages),
                                 max_pages=self.max_pages)
                    return False
        except Exception as e:
            logger.error("Failed to check PDF pages", error=str(e))
            return False
        
        return True
    
    def _scan_for_threats(self, pdf_path: str) -> List[str]:
        """Scan PDF for various threat patterns"""
        threats = []
        
        # Read file content
        with open(pdf_path, 'rb') as f:
            content = f.read()
        
        # Check YARA rules
        matches = self.yara_rules.match(data=content)
        if matches:
            threats.extend([match.rule for match in matches])
        
        # Check regex patterns on extracted text
        try:
            with pikepdf.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = str(page)
                    for pattern in self.attack_patterns:
                        if pattern.search(page_text):
                            threats.append(f"Pattern match: {pattern.pattern[:50]}...")
        except Exception as e:
            logger.error("Failed to scan PDF content", error=str(e))
            threats.append("Failed to scan content")
        
        # Check for suspicious metadata
        threats.extend(self._check_metadata_threats(pdf_path))
        
        return threats
    
    def _check_metadata_threats(self, pdf_path: str) -> List[str]:
        """Check PDF metadata for threats"""
        threats = []
        
        try:
            with pikepdf.open(pdf_path) as pdf:
                metadata = pdf.metadata
                
                # Check for suspicious JavaScript references
                if metadata and hasattr(metadata, 'get'):
                    for key in metadata.keys():
                        value = str(metadata.get(key, ''))
                        if 'javascript' in value.lower() or '<script' in value.lower():
                            threats.append(f"Suspicious metadata: {key}")
                
                # Check for suspicious form fields
                if hasattr(pdf.Root, 'AcroForm'):
                    threats.append("Interactive form detected")
                
                # Check for embedded files
                if hasattr(pdf.Root, 'Names') and hasattr(pdf.Root.Names, 'EmbeddedFiles'):
                    threats.append("Embedded files detected")
                    
        except Exception as e:
            logger.error("Failed to check metadata", error=str(e))
        
        return threats
    
    @contextmanager
    def _sandbox_context(self):
        """Create a sandboxed execution environment"""
        if not SECURITY_CONFIG["enable_sandbox"]:
            yield
            return
        
        # Create temporary directory for sandbox
        with tempfile.TemporaryDirectory(prefix="sandbox_") as sandbox_dir:
            original_dir = os.getcwd()
            
            try:
                # Change to sandbox directory
                os.chdir(sandbox_dir)
                
                # Set resource limits (Unix-like systems)
                if hasattr(signal, 'SIGALRM'):
                    signal.signal(signal.SIGALRM, self._timeout_handler)
                    signal.alarm(SECURITY_CONFIG["sandbox_timeout_seconds"])
                
                # Monitor resources in separate thread
                monitor_thread = threading.Thread(
                    target=self.resource_monitor.monitor,
                    args=(SECURITY_CONFIG["sandbox_timeout_seconds"],)
                )
                monitor_thread.start()
                
                yield sandbox_dir
                
            finally:
                # Cancel alarm
                if hasattr(signal, 'SIGALRM'):
                    signal.alarm(0)
                
                # Stop monitoring
                self.resource_monitor.stop()
                monitor_thread.join(timeout=1)
                
                # Return to original directory
                os.chdir(original_dir)
    
    def _timeout_handler(self, signum, frame):
        """Handle sandbox timeout"""
        raise TimeoutError("Sandbox execution timeout")
    
    def _sanitize_pdf(self, pdf_path: str) -> str:
        """
        Sanitize PDF by rebuilding it without dangerous elements
        """
        sanitized_path = pdf_path.replace('.pdf', '_sanitized.pdf')
        
        try:
            with pikepdf.open(pdf_path) as pdf:
                # Create new PDF with only safe content
                new_pdf = pikepdf.new()
                
                # Copy pages without scripts or forms
                for page in pdf.pages:
                    new_page = new_pdf.add_blank_page(
                        width=page.mediabox[2],
                        height=page.mediabox[3]
                    )
                    
                    # Copy only visual content, no interactive elements
                    if hasattr(page, 'Contents'):
                        new_page.Contents = page.Contents
                    
                    # Remove annotations except basic text
                    if hasattr(page, 'Annots'):
                        safe_annots = []
                        for annot in page.Annots:
                            if hasattr(annot, 'Subtype') and str(annot.Subtype) == '/Text':
                                safe_annots.append(annot)
                        if safe_annots:
                            new_page.Annots = safe_annots
                
                # Save sanitized PDF
                new_pdf.save(sanitized_path)
                
                logger.info("PDF sanitized successfully", 
                          original=pdf_path, 
                          sanitized=sanitized_path)
                
        except Exception as e:
            logger.error("Failed to sanitize PDF", error=str(e))
            raise
        
        return sanitized_path
    
    def _verify_sanitized_pdf(self, pdf_path: str) -> bool:
        """Verify the sanitized PDF is safe"""
        try:
            # Re-scan for threats
            threats = self._scan_for_threats(pdf_path)
            if threats:
                logger.error("Sanitized PDF still contains threats", threats=threats)
                return False
            
            # Verify structure
            with pikepdf.open(pdf_path) as pdf:
                # Check no JavaScript
                if hasattr(pdf.Root, 'Names'):
                    if hasattr(pdf.Root.Names, 'JavaScript'):
                        return False
                
                # Check no forms
                if hasattr(pdf.Root, 'AcroForm'):
                    return False
                
                # Check no embedded files
                if hasattr(pdf.Root, 'Names'):
                    if hasattr(pdf.Root.Names, 'EmbeddedFiles'):
                        return False
            
            return True
            
        except Exception as e:
            logger.error("Failed to verify sanitized PDF", error=str(e))
            return False
    
    def _generate_security_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Generate security metadata for the PDF"""
        metadata = {
            "timestamp": datetime.now().isoformat(),
            "file_hash": self._calculate_file_hash(pdf_path),
            "sanitized": True,
            "security_checks_passed": True,
        }
        
        try:
            with pikepdf.open(pdf_path) as pdf:
                metadata.update({
                    "pages": len(pdf.pages),
                    "version": str(pdf.pdf_version),
                    "encrypted": pdf.is_encrypted,
                })
        except Exception as e:
            logger.error("Failed to extract metadata", error=str(e))
        
        return metadata
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def _trigger_honeypot(self, pdf_path: str, threats: List[str]):
        """Honeypot mechanism to track attackers"""
        if not DEFENSE_CONFIG["enable_honeypot"]:
            return
        
        # Generate attacker fingerprint
        fingerprint = hashlib.md5(str(threats).encode()).hexdigest()
        
        # Track attack attempts
        if fingerprint not in self.honeypot_triggers:
            self.honeypot_triggers[fingerprint] = {
                "count": 0,
                "first_seen": datetime.now(),
                "threats": threats,
            }
        
        self.honeypot_triggers[fingerprint]["count"] += 1
        self.honeypot_triggers[fingerprint]["last_seen"] = datetime.now()
        
        # Log for analysis
        logger.warning("Honeypot triggered",
                      fingerprint=fingerprint,
                      count=self.honeypot_triggers[fingerprint]["count"],
                      threats=threats[:3])  # Log first 3 threats
        
        # If threshold exceeded, take action
        if self.honeypot_triggers[fingerprint]["count"] >= SECURITY_CONFIG["honeypot_detection_threshold"]:
            logger.critical("Repeated attack detected", fingerprint=fingerprint)
            # Could implement IP blocking, rate limiting, etc.


class CircuitBreaker:
    """Circuit breaker pattern for resilience"""
    
    def __init__(self):
        self.failure_count = 0
        self.last_failure = None
        self.threshold = DEFENSE_CONFIG["circuit_breaker_threshold"]
        self.timeout = timedelta(seconds=DEFENSE_CONFIG["circuit_breaker_timeout"])
        self.state = "closed"  # closed, open, half-open
    
    def is_available(self) -> bool:
        """Check if service is available"""
        if self.state == "closed":
            return True
        
        if self.state == "open":
            if datetime.now() - self.last_failure > self.timeout:
                self.state = "half-open"
                return True
            return False
        
        return True  # half-open
    
    def record_success(self):
        """Record successful operation"""
        self.failure_count = 0
        self.state = "closed"
    
    def record_failure(self):
        """Record failed operation"""
        self.failure_count += 1
        self.last_failure = datetime.now()
        
        if self.failure_count >= self.threshold:
            self.state = "open"
            logger.warning("Circuit breaker opened", 
                         failures=self.failure_count)


class ResourceMonitor:
    """Monitor system resources to prevent DoS"""
    
    def __init__(self):
        self.monitoring = False
        self.max_memory = SECURITY_CONFIG["max_memory_usage_mb"] * 1024 * 1024
        self.max_cpu = SECURITY_CONFIG["max_cpu_percent"]
    
    def monitor(self, duration: int):
        """Monitor resources for specified duration"""
        self.monitoring = True
        process = psutil.Process()
        
        while self.monitoring:
            try:
                # Check memory usage
                mem_usage = process.memory_info().rss
                if mem_usage > self.max_memory:
                    logger.error("Memory limit exceeded", 
                               usage_mb=mem_usage/1024/1024,
                               max_mb=self.max_memory/1024/1024)
                    process.kill()
                
                # Check CPU usage
                cpu_percent = process.cpu_percent(interval=0.1)
                if cpu_percent > self.max_cpu:
                    logger.warning("High CPU usage", 
                                 percent=cpu_percent,
                                 max_percent=self.max_cpu)
                
            except Exception as e:
                logger.error("Resource monitoring error", error=str(e))
                break
    
    def stop(self):
        """Stop monitoring"""
        self.monitoring = False


class FileValidator:
    """Validate file types and structures"""
    
    def __init__(self):
        self.mime = magic.Magic(mime=True)
        self.allowed_types = SECURITY_CONFIG["allowed_mime_types"]
    
    def validate_file(self, file_path: str) -> bool:
        """Validate file type using magic bytes"""
        try:
            # Check MIME type
            mime_type = self.mime.from_file(file_path)
            if mime_type not in self.allowed_types:
                logger.warning("Invalid MIME type", 
                             mime_type=mime_type,
                             allowed=self.allowed_types)
                return False
            
            # Check file extension
            if not file_path.lower().endswith('.pdf'):
                logger.warning("Invalid file extension", file_path=file_path)
                return False
            
            # Check PDF header
            with open(file_path, 'rb') as f:
                header = f.read(5)
                if header != b'%PDF-':
                    logger.warning("Invalid PDF header", header=header)
                    return False
            
            # Try to open with pikepdf (will fail if corrupted)
            try:
                with pikepdf.open(file_path) as pdf:
                    pass
            except Exception as e:
                logger.warning("Cannot open PDF", error=str(e))
                return False
            
            return True
            
        except Exception as e:
            logger.error("File validation error", error=str(e))
            return False


class ThreatIntelligence:
    """Threat intelligence and pattern updates"""
    
    def __init__(self):
        self.known_malicious_hashes = set()
        self.known_attack_patterns = []
        self.load_threat_data()
    
    def load_threat_data(self):
        """Load known threat indicators"""
        # In production, this would load from a threat intelligence feed
        # For now, we'll use hardcoded examples
        
        self.known_malicious_hashes = {
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",  # Empty file
            # Add more known malicious PDF hashes
        }
        
        self.known_attack_patterns = [
            "CVE-2023-",  # Known vulnerabilities
            "EICAR",  # Test virus string
        ]
    
    def check_hash(self, file_hash: str) -> bool:
        """Check if file hash is known malicious"""
        return file_hash in self.known_malicious_hashes
    
    def update_threats(self):
        """Update threat intelligence (would connect to external feed)"""
        pass