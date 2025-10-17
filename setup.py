#!/usr/bin/env python3
"""
Setup script for Confluence to Local Folder Migration Tool
"""

import os
import sys
from pathlib import Path

def create_env_file():
    """Create .env file from template if it doesn't exist"""
    env_file = Path('.env')
    env_example = Path('env.example')
    
    if env_file.exists():
        print("[OK] .env file already exists")
        return
    
    if not env_example.exists():
        print("[ERROR] env.example file not found")
        return
    
    # Copy example to .env
    with open(env_example, 'r') as src, open(env_file, 'w') as dst:
        dst.write(src.read())
    
    print("[OK] Created .env file from template")
    print("  Please edit .env with your Confluence credentials")

def check_dependencies():
    """Check if required dependencies are installed"""
    try:
        import requests
        import dotenv
        import bs4
        import tqdm
        import markdown
        print("[OK] All required dependencies are installed")
        return True
    except ImportError as e:
        print(f"[ERROR] Missing dependency: {e}")
        print("  Run: pip install -r requirements.txt")
        return False

def main():
    """Main setup function"""
    print("Confluence to Local Folder Migration Tool Setup")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Create .env file
    create_env_file()
    
    print("\nSetup complete!")
    print("\nNext steps:")
    print("1. Edit .env file with your Confluence credentials")
    print("2. Run: python migrate.py")
    print("\nFor help, see README.md")

if __name__ == "__main__":
    main()
