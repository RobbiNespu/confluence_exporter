"""
Configuration settings for Confluence to SharePoint migration
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # Confluence Configuration
    CONFLUENCE_BASE_URL = os.getenv('CONFLUENCE_BASE_URL', 'http://confluence.yourdomain.local:8090')
    CONFLUENCE_USERNAME = os.getenv('CONFLUENCE_USERNAME')
    CONFLUENCE_PASSWORD = os.getenv('CONFLUENCE_PASSWORD')
    CONFLUENCE_API_TOKEN = os.getenv('CONFLUENCE_API_TOKEN')  # Alternative to username/password
    
    # Local Export Configuration
    EXPORT_FOLDER = os.getenv('EXPORT_FOLDER', './confluence_export')
    EXPORT_FORMAT = os.getenv('EXPORT_FORMAT', 'html')  # html, markdown, or both
    
    # Migration Settings
    MIGRATION_BATCH_SIZE = int(os.getenv('MIGRATION_BATCH_SIZE', '10'))
    MIGRATION_DELAY_SECONDS = int(os.getenv('MIGRATION_DELAY_SECONDS', '1'))
    DRY_RUN = os.getenv('DRY_RUN', 'false').lower() == 'true'
    
    # Content Settings
    PRESERVE_ATTACHMENTS = os.getenv('PRESERVE_ATTACHMENTS', 'true').lower() == 'true'
    PRESERVE_COMMENTS = os.getenv('PRESERVE_COMMENTS', 'true').lower() == 'true'
    EXPORT_METADATA = os.getenv('EXPORT_METADATA', 'true').lower() == 'true'
    CREATE_INDEX_FILES = os.getenv('CREATE_INDEX_FILES', 'true').lower() == 'true'
    
    # Output Settings
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'migration.log')
    
    @classmethod
    def validate(cls):
        """Validate that required configuration is present"""
        errors = []
        
        # Check Confluence authentication
        if not cls.CONFLUENCE_API_TOKEN and not (cls.CONFLUENCE_USERNAME and cls.CONFLUENCE_PASSWORD):
            errors.append("Either CONFLUENCE_API_TOKEN or CONFLUENCE_USERNAME/PASSWORD must be set")
        
        # Check export folder
        if not cls.EXPORT_FOLDER:
            errors.append("EXPORT_FOLDER must be set")
        
        if errors:
            raise ValueError("Configuration validation failed:\n" + "\n".join(f"- {error}" for error in errors))
        
        return True
