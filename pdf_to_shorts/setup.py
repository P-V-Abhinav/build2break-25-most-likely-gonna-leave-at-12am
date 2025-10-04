#!/usr/bin/env python3
"""
Setup script for PDF to Shorts system
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def check_python_version():
    """Ensure Python 3.8+"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required")
        sys.exit(1)
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def create_virtual_environment():
    """Create virtual environment"""
    venv_name = "shorts_env"
    
    if not Path(venv_name).exists():
        print("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", venv_name], check=True)
        print(f"✓ Virtual environment '{venv_name}' created")
    
    # Get pip path based on OS
    if platform.system() == "Windows":
        pip_path = f"{venv_name}\\Scripts\\pip"
    else:
        pip_path = f"{venv_name}/bin/pip"
    
    return pip_path

def install_dependencies(pip_path):
    """Install dependencies"""
    print("\nInstalling dependencies...")
    subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
    print("✓ Dependencies installed")

if __name__ == "__main__":
    print("\n🚀 Setting up PDF to Shorts System...")
    check_python_version()
    pip_path = create_virtual_environment()
    install_dependencies(pip_path)
    print("\n✅ Setup complete! Activate with: source shorts_env/bin/activate")