"""
Configuration file for PDF to Shorts system
Contains all security limits, paths, and system settings
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent
TEMP_DIR = BASE_DIR / "temp"
CACHE_DIR = BASE_DIR / "cache"
LOG_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
for dir_path in [TEMP_DIR, CACHE_DIR, LOG_DIR]:
    dir_path.mkdir(exist_ok=True)

# Security Configuration
SECURITY_CONFIG = {
    # File limits
    "max_pdf_size_mb": 10,
    "max_pdf_pages": 50,
    "max_text_length": 100000,
    "max_images_per_pdf": 20,
    
    # Processing limits
    "max_processing_time_seconds": 120,
    "max_memory_usage_mb": 512,
    "max_cpu_percent": 80,
    
    # Rate limiting
    "max_requests_per_minute": 10,
    "max_requests_per_ip_per_hour": 50,
    
    # Content filtering
    "min_text_length": 50,
    "max_script_length": 500,
    "max_video_duration_seconds": 60,
    
    # Allowed file types (magic bytes)
    "allowed_mime_types": [
        "application/pdf",
        "application/x-pdf",
    ],
    
    # Sandbox settings
    "enable_sandbox": True,
    "sandbox_timeout_seconds": 30,
    
    # Honey pot settings
    "enable_honeypot": True,
    "honeypot_detection_threshold": 3,
}

# Model Configuration
MODEL_CONFIG = {
    "content_extraction": {
        "model": "microsoft/layoutlmv3-base",
        "max_tokens": 512,
        "chunk_size": 1000,
    },
    "script_generation": {  # Updated for ScriptWriter
        "model": "google/flan-t5-base",
        "max_length": 100,
        "temperature": 0.7,
        "top_p": 0.9,
        "do_sample": True,
        "num_beams": 3
    },
    "summarization": {  # New for ScriptWriter
        "model": "facebook/bart-large-cnn",
        "max_length": 150,
        "min_length": 30,
        "length_penalty": 2.0,
        "num_beams": 4
    },
    "visual_generation": {
        "model": "stabilityai/stable-diffusion-2-1-base",
        "num_inference_steps": 20,
        "guidance_scale": 7.5,
    },
    "tts": {
        "model": "tts_models/en/ljspeech/tacotron2-DDC",
        "speed": 1.3,
    }
}

# Video Configuration
VIDEO_CONFIG = {
    "fps": 30,
    "resolution": (1080, 1920),  # 9:16 for shorts
    "codec": "libx264",
    "audio_codec": "aac",
    "bitrate": "5000k",
    "max_video_duration_seconds": 60,  # Add this for ScriptWriter
}

# Logging Configuration
LOGGING_CONFIG = {
    "level": os.getenv("LOG_LEVEL", "INFO"),
    "format": "json",
    "file_rotation": "daily",
    "max_bytes": 10485760,  # 10MB
    "backup_count": 30,
}

# Cache Configuration
CACHE_CONFIG = {
    "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    "ttl_seconds": 3600,  # 1 hour
    "max_cache_size_mb": 100,
}

# Defense Mechanisms
DEFENSE_CONFIG = {
    "enable_circuit_breaker": True,
    "circuit_breaker_threshold": 5,
    "circuit_breaker_timeout": 60,
    
    "enable_checksum_validation": True,
    "enable_signature_verification": True,
    
    "enable_anomaly_detection": True,
    "anomaly_threshold": 0.95,
    
    "enable_rollback": True,
    "checkpoint_frequency": 5,
}

# ScriptWriter Configuration (new section)
SCRIPT_CONFIG = {
    "target_duration": 60,  # Target video duration in seconds
    "words_per_second": 2.5,  # Average narration speed
    "min_scene_duration": 3.0,  # Minimum seconds per scene
    "max_scene_duration": 15.0,  # Maximum seconds per scene
    "default_style": "educational",  # Default narrative style
    
    # Style-specific settings
    "style_settings": {
        "educational": {
            "formality": 0.7,
            "complexity": 0.5,
            "emphasis_level": 0.6
        },
        "conversational": {
            "formality": 0.3,
            "complexity": 0.4,
            "emphasis_level": 0.5
        },
        "energetic": {
            "formality": 0.4,
            "complexity": 0.3,
            "emphasis_level": 0.9
        },
        "dramatic": {
            "formality": 0.8,
            "complexity": 0.6,
            "emphasis_level": 0.8
        },
        "humorous": {
            "formality": 0.2,
            "complexity": 0.3,
            "emphasis_level": 0.7
        },
        "minimalist": {
            "formality": 0.5,
            "complexity": 0.2,
            "emphasis_level": 0.3
        },
        "storytelling": {
            "formality": 0.5,
            "complexity": 0.5,
            "emphasis_level": 0.6
        }
    },
    
    # Visual mapping configuration
    "visual_mapping": {
        "enable_metaphors": True,
        "max_doodle_complexity": 4,  # Max steps per doodle
        "prefer_simple_visuals": True,
        "animation_speed": "moderate"
    },
    
    # Content limits
    "content_limits": {
        "max_narration_words_per_scene": 30,
        "min_narration_words_per_scene": 5,
        "max_emphasis_words_per_scene": 3,
        "max_scenes": 10,
        "min_scenes": 3
    },
    
    # Security settings for ScriptWriter
    "security": {
        "check_prompt_injection": True,
        "sanitize_output": True,
        "max_recursion_depth": 3,
        "timeout_seconds": 30
    },
    
    # Export settings
    "export": {
        "include_timing": True,
        "include_emphasis": True,
        "include_transitions": True,
        "format": "json"
    }
}

# Doodle Styles Configuration (new)
DOODLE_STYLES = {
    "whiteboard": {
        "background_color": "#FFFFFF",
        "pen_color": "#000000",
        "line_width": 3,
        "texture": "smooth"
    },
    "chalkboard": {
        "background_color": "#2B4C3F",
        "pen_color": "#FFFFFF",
        "line_width": 5,
        "texture": "rough"
    },
    "notebook": {
        "background_color": "#F5F5DC",
        "pen_color": "#000080",
        "line_width": 2,
        "texture": "paper"
    },
    "napkin": {
        "background_color": "#FAF0E6",
        "pen_color": "#2F4F4F",
        "line_width": 2,
        "texture": "textured"
    },
    "digital": {
        "background_color": "gradient",
        "pen_color": "#00FFFF",
        "line_width": 4,
        "texture": "digital"
    }
}

# Transition Types (new)
TRANSITION_CONFIG = {
    "available_transitions": [
        "wipe", "draw", "erase", "morph", "zoom",
        "pan", "fade", "pop", "slide", "spiral"
    ],
    "default_transition": "draw",
    "transition_duration": 0.5  # seconds
}

# Secret Keys (use environment variables in production)
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
API_KEY = os.getenv("API_KEY", "your-api-key-here")
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "your-encryption-key-here")

