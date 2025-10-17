#!/usr/bin/env python3
"""
Confluence to Local Folder Migration Script

This script exports all content from a Confluence instance to local files.
"""

import os
import sys
import time
import logging
from pathlib import Path
from typing import List, Dict, Any
from tqdm import tqdm

from config import Config
from auth import ConfluenceAuth
from confluence_client import ConfluenceClient
from local_exporter import LocalExporter

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, Config.LOG_LEVEL),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(Config.LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

def test_connections(logger):
    """Test connections to Confluence"""
    logger.info("Testing Confluence connection...")
    
    auth = ConfluenceAuth()
    if not auth.test_connection():
        logger.error("Failed to connect to Confluence. Please check your credentials and URL.")
        return False
    
    logger.info("[OK] Confluence connection successful")
    return True

def get_migration_summary(confluence_client: ConfluenceClient) -> Dict[str, Any]:
    """Get summary of content to be migrated"""
    logger = logging.getLogger(__name__)
    logger.info("Analyzing Confluence content...")
    
    logger.debug("Fetching all spaces from Confluence...")
    spaces = confluence_client.get_spaces()
    logger.info(f"Found {len(spaces)} spaces to analyze")
    
    total_pages = 0
    total_attachments = 0
    
    space_summary = []
    for i, space in enumerate(spaces, 1):
        space_key = space['key']
        space_name = space['name']
        logger.debug(f"Analyzing space {i}/{len(spaces)}: {space_name} ({space_key})")
        
        pages = confluence_client.get_pages_in_space(space_key)
        page_count = len(pages)
        total_pages += page_count
        logger.debug(f"Found {page_count} pages in space {space_key}")
        
        # Count attachments
        attachment_count = 0
        for j, page in enumerate(pages, 1):
            logger.debug(f"Checking attachments for page {j}/{page_count}: {page.get('title', 'Untitled')}")
            attachments = confluence_client.get_page_attachments(page['id'])
            attachment_count += len(attachments)
            if attachments:
                logger.debug(f"Found {len(attachments)} attachments for page: {page.get('title', 'Untitled')}")
        
        total_attachments += attachment_count
        logger.info(f"Space {space_name}: {page_count} pages, {attachment_count} attachments")
        
        space_summary.append({
            'key': space_key,
            'name': space['name'],
            'pages': page_count,
            'attachments': attachment_count
        })
    
    logger.info(f"Analysis complete: {len(spaces)} spaces, {total_pages} pages, {total_attachments} attachments")
    
    return {
        'spaces': space_summary,
        'total_spaces': len(spaces),
        'total_pages': total_pages,
        'total_attachments': total_attachments
    }

def migrate_content(confluence_client: ConfluenceClient, exporter: LocalExporter, logger) -> List[Dict[str, Any]]:
    """Migrate all content from Confluence to local files"""
    logger.info("Starting content migration...")
    
    migrated_pages = []
    logger.debug("Fetching spaces for migration...")
    spaces = confluence_client.get_spaces()
    logger.info(f"Found {len(spaces)} spaces to migrate")
    
    # Create progress bar
    logger.debug("Calculating total pages for progress tracking...")
    total_pages = sum(len(confluence_client.get_pages_in_space(space['key'])) for space in spaces)
    logger.info(f"Total pages to migrate: {total_pages}")
    progress_bar = tqdm(total=total_pages, desc="Migrating pages", unit="page")
    
    try:
        for space_idx, space in enumerate(spaces, 1):
            space_key = space['key']
            space_name = space['name']
            logger.info(f"Processing space {space_idx}/{len(spaces)}: {space_name} ({space_key})")
            
            logger.debug(f"Fetching pages for space {space_key}...")
            pages = confluence_client.get_pages_in_space(space_key)
            logger.info(f"Found {len(pages)} pages in space {space_name}")
            space_pages = []
            
            for page_idx, page in enumerate(pages, 1):
                page_title = page.get('title', 'Untitled')
                page_id = page.get('id', 'unknown')
                logger.debug(f"Processing page {page_idx}/{len(pages)}: {page_title} (ID: {page_id})")
                
                try:
                    # Get full page details
                    logger.debug(f"Fetching detailed information for page: {page_title}")
                    page_details = confluence_client.get_page_details(page['id'])
                    
                    # Get attachments if enabled
                    if Config.PRESERVE_ATTACHMENTS:
                        logger.debug(f"Fetching attachments for page: {page_title}")
                        attachments = confluence_client.get_page_attachments(page['id'])
                        page_details['attachments'] = attachments
                        if attachments:
                            logger.debug(f"Found {len(attachments)} attachments for page: {page_title}")
                    
                    # Get comments if enabled
                    if Config.PRESERVE_COMMENTS:
                        logger.debug(f"Fetching comments for page: {page_title}")
                        comments = confluence_client.get_page_comments(page['id'])
                        page_details['comments'] = comments
                        if comments:
                            logger.debug(f"Found {len(comments)} comments for page: {page_title}")
                    
                    # Export the page
                    if not Config.DRY_RUN:
                        logger.debug(f"Exporting page to local files: {page_title}")
                        exported_page = exporter.export_page(page_details)
                        migrated_pages.append(exported_page)
                        space_pages.append(exported_page)
                        logger.debug(f"Successfully exported page: {page_title}")
                    else:
                        logger.info(f"DRY RUN: Would export page '{page_title}'")
                        # Create a mock exported page for dry run
                        mock_page = {
                            'page_id': page_details.get('id'),
                            'title': page_details.get('title', 'Untitled'),
                            'space': space_key,
                            'export_path': f"DRY_RUN/{space_key}/{page_details.get('id')}"
                        }
                        migrated_pages.append(mock_page)
                        space_pages.append(mock_page)
                    
                    progress_bar.update(1)
                    
                    # Add delay between requests
                    if Config.MIGRATION_DELAY_SECONDS > 0:
                        logger.debug(f"Waiting {Config.MIGRATION_DELAY_SECONDS} seconds before next request...")
                        time.sleep(Config.MIGRATION_DELAY_SECONDS)
                
                except Exception as e:
                    logger.error(f"Failed to migrate page '{page_title}' (ID: {page_id}): {e}")
                    logger.debug(f"Exception details: {type(e).__name__}: {str(e)}")
                    progress_bar.update(1)
                    continue
            
            # Create space index
            if not Config.DRY_RUN and space_pages:
                logger.debug(f"Creating index file for space: {space_name}")
                exporter.create_space_index(space_key, space_pages)
                logger.info(f"Created index for space: {space_name}")
            elif Config.DRY_RUN:
                logger.debug(f"DRY RUN: Would create index for space: {space_name}")
    
    finally:
        progress_bar.close()
        logger.info(f"Migration progress completed. Total pages processed: {len(migrated_pages)}")
    
    return migrated_pages

def main():
    """Main migration function"""
    logger = setup_logging()
    
    try:
        # Validate configuration
        logger.info("Validating configuration...")
        Config.validate()
        logger.info("[OK] Configuration valid")
        
        # Test connections
        if not test_connections(logger):
            sys.exit(1)
        
        # Initialize clients
        logger.info("Initializing clients...")
        logger.debug("Creating Confluence client...")
        confluence_client = ConfluenceClient()
        logger.debug("Creating local exporter...")
        exporter = LocalExporter()
        logger.info("[OK] Clients initialized successfully")
        
        # Get migration summary
        logger.info("Analyzing Confluence content for migration...")
        summary = get_migration_summary(confluence_client)
        
        logger.info("=" * 50)
        logger.info("MIGRATION SUMMARY")
        logger.info("=" * 50)
        logger.info(f"Total Spaces: {summary['total_spaces']}")
        logger.info(f"Total Pages: {summary['total_pages']}")
        logger.info(f"Total Attachments: {summary['total_attachments']}")
        logger.info("")
        
        logger.info("Space Details:")
        for space in summary['spaces']:
            logger.info(f"  - Space '{space['name']}' ({space['key']}): {space['pages']} pages, {space['attachments']} attachments")
        
        logger.info("")
        logger.info(f"Export Configuration:")
        logger.info(f"  - Export Folder: {Config.EXPORT_FOLDER}")
        logger.info(f"  - Export Format: {Config.EXPORT_FORMAT}")
        logger.info(f"  - Preserve Attachments: {Config.PRESERVE_ATTACHMENTS}")
        logger.info(f"  - Preserve Comments: {Config.PRESERVE_COMMENTS}")
        logger.info(f"  - Export Metadata: {Config.EXPORT_METADATA}")
        logger.info(f"  - Create Index Files: {Config.CREATE_INDEX_FILES}")
        logger.info(f"  - Migration Delay: {Config.MIGRATION_DELAY_SECONDS} seconds")
        logger.info("")
        
        if Config.DRY_RUN:
            logger.info("DRY RUN MODE - No files will be created")
        else:
            logger.info(f"Export folder: {Config.EXPORT_FOLDER}")
            logger.info(f"Export format: {Config.EXPORT_FORMAT}")
        
        # Confirm migration
        if not Config.DRY_RUN:
            response = input("\nProceed with migration? (y/N): ").strip().lower()
            if response != 'y':
                logger.info("Migration cancelled by user")
                sys.exit(0)
        
        # Start migration
        logger.info("=" * 50)
        logger.info("STARTING MIGRATION")
        logger.info("=" * 50)
        start_time = time.time()
        logger.debug(f"Migration started at: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_time))}")
        
        migrated_pages = migrate_content(confluence_client, exporter, logger)
        
        # Create master index
        if not Config.DRY_RUN and migrated_pages:
            logger.info("Creating master index file...")
            logger.debug(f"Creating index for {len(migrated_pages)} migrated pages...")
            exporter.create_master_index(migrated_pages)
            logger.info("[OK] Master index created successfully")
        elif Config.DRY_RUN:
            logger.info("DRY RUN: Would create master index file")
        
        # Migration complete
        end_time = time.time()
        duration = end_time - start_time
        
        logger.info("")
        logger.info("=" * 50)
        logger.info("MIGRATION COMPLETE")
        logger.info("=" * 50)
        logger.info(f"Total pages migrated: {len(migrated_pages)}")
        logger.info(f"Migration duration: {duration:.2f} seconds")
        logger.info(f"Average time per page: {duration/len(migrated_pages):.2f} seconds" if migrated_pages else "No pages migrated")
        logger.info(f"Migration completed at: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(end_time))}")
        
        if not Config.DRY_RUN:
            logger.info("")
            logger.info("Export Details:")
            logger.info(f"  - Export location: {Config.EXPORT_FOLDER}")
            logger.info(f"  - Master index: {Config.EXPORT_FOLDER}/index.html")
            logger.info(f"  - Log file: {Config.LOG_FILE}")
            logger.info("")
            logger.info("To view exported content:")
            logger.info(f"  Open {Config.EXPORT_FOLDER}/index.html in your web browser")
        else:
            logger.info("")
            logger.info("DRY RUN COMPLETE - No files were created")
            logger.info("Set DRY_RUN=false in .env to perform actual migration")
        
        logger.info("")
        logger.info("Migration completed successfully!")
        
    except KeyboardInterrupt:
        logger.info("\nMigration interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
