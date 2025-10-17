#!/usr/bin/env python3
"""
Confluence to Local Folder Migration Script

This script exports all content from a Confluence instance to local files.
"""

import os
import sys
import time
import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timedelta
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

def save_migration_summary(summary: Dict[str, Any], cache_file: Path) -> None:
    """Save migration summary to cache file"""
    cache_data = {
        'timestamp': datetime.now().isoformat(),
        'summary': summary
    }
    with open(cache_file, 'w', encoding='utf-8') as f:
        json.dump(cache_data, f, indent=2, ensure_ascii=False)

def load_migration_summary(cache_file: Path) -> Dict[str, Any]:
    """Load migration summary from cache file"""
    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
        return cache_data['summary']
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        return None

def is_cache_valid(cache_file: Path, max_age_hours: int = 24) -> bool:
    """Check if cache file is still valid"""
    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
        
        cache_time = datetime.fromisoformat(cache_data['timestamp'])
        max_age = timedelta(hours=max_age_hours)
        
        return datetime.now() - cache_time < max_age
    except (FileNotFoundError, json.JSONDecodeError, KeyError, ValueError):
        return False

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

def prompt_for_cached_summary(cache_file: Path) -> bool:
    """Prompt user whether to use cached summary or regenerate"""
    logger = logging.getLogger(__name__)
    
    if not cache_file.exists():
        return False
    
    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
        
        cache_time = datetime.fromisoformat(cache_data['timestamp'])
        time_diff = datetime.now() - cache_time
        
        print("\n" + "=" * 60)
        print("CACHED MIGRATION SUMMARY FOUND")
        print("=" * 60)
        print(f"Cache created: {cache_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Age: {time_diff}")
        print()
        print("Options:")
        print("  - Enter 'y' or 'yes' to use cached summary (faster)")
        print("  - Enter 'n' or 'no' to regenerate summary (slower)")
        print("  - Enter 'r' or 'refresh' to regenerate summary")
        print()
        
        while True:
            try:
                response = input("Use cached summary? (y/n/r): ").strip().lower()
                
                if response in ['y', 'yes']:
                    logger.info("Using cached migration summary")
                    return True
                elif response in ['n', 'no', 'r', 'refresh']:
                    logger.info("Regenerating migration summary")
                    return False
                else:
                    print("Please enter 'y' for yes, 'n' for no, or 'r' for refresh")
                    continue
                    
            except KeyboardInterrupt:
                logger.info("\nMigration cancelled by user")
                sys.exit(0)
            except Exception as e:
                print(f"Error processing input: {e}")
                continue
                
    except Exception as e:
        logger.warning(f"Error reading cache file: {e}")
        return False

def select_spaces_to_migrate(space_summary: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Allow user to select which spaces to migrate"""
    logger = logging.getLogger(__name__)
    
    print("\n" + "=" * 60)
    print("SPACE SELECTION")
    print("=" * 60)
    print("Available spaces:")
    print()
    
    for i, space in enumerate(space_summary, 1):
        print(f"{i:2d}. {space['name']} ({space['key']})")
        print(f"    Pages: {space['pages']}, Attachments: {space['attachments']}")
        print()
    
    print("Options:")
    print("  - Enter space numbers separated by commas (e.g., 1,3,5)")
    print("  - Enter 'all' to migrate all spaces")
    print("  - Enter 'none' to cancel migration")
    print()
    
    while True:
        try:
            selection = input("Select spaces to migrate: ").strip().lower()
            
            if selection == 'none':
                logger.info("Migration cancelled by user")
                return []
            
            if selection == 'all':
                logger.info("Selected all spaces for migration")
                return space_summary
            
            # Parse comma-separated numbers
            selected_indices = []
            for num_str in selection.split(','):
                num_str = num_str.strip()
                if num_str.isdigit():
                    index = int(num_str) - 1  # Convert to 0-based index
                    if 0 <= index < len(space_summary):
                        selected_indices.append(index)
                    else:
                        print(f"Invalid space number: {num_str}. Please enter numbers between 1 and {len(space_summary)}")
                        break
                else:
                    print(f"Invalid input: '{num_str}'. Please enter numbers separated by commas.")
                    break
            else:
                # All numbers were valid
                if selected_indices:
                    selected_spaces = [space_summary[i] for i in selected_indices]
                    logger.info(f"Selected {len(selected_spaces)} spaces for migration")
                    return selected_spaces
                else:
                    print("No valid spaces selected. Please try again.")
                    continue
                    
        except KeyboardInterrupt:
            logger.info("\nMigration cancelled by user")
            return []
        except Exception as e:
            print(f"Error processing selection: {e}")
            continue

def migrate_content(confluence_client: ConfluenceClient, exporter: LocalExporter, selected_spaces: List[Dict[str, Any]], logger) -> List[Dict[str, Any]]:
    """Migrate selected spaces from Confluence to local files"""
    logger.info("Starting content migration...")
    
    migrated_pages = []
    logger.info(f"Migrating {len(selected_spaces)} selected spaces")
    
    # Create progress bar
    logger.debug("Calculating total pages for progress tracking...")
    total_pages = sum(space['pages'] for space in selected_spaces)
    logger.info(f"Total pages to migrate: {total_pages}")
    progress_bar = tqdm(total=total_pages, desc="Migrating pages", unit="page")
    
    try:
        for space_idx, space in enumerate(selected_spaces, 1):
            space_key = space['key']
            space_name = space['name']
            logger.info(f"Processing space {space_idx}/{len(selected_spaces)}: {space_name} ({space_key})")
            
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
                    logger.error(f"Exception type: {type(e).__name__}")
                    import traceback
                    logger.error(f"Full traceback:\n{traceback.format_exc()}")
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
        
        # Check for cached migration summary
        cache_file = Path("migration_summary_cache.json")
        use_cached = False
        
        if cache_file.exists() and is_cache_valid(cache_file):
            use_cached = prompt_for_cached_summary(cache_file)
        
        if use_cached:
            logger.info("Loading cached migration summary...")
            summary = load_migration_summary(cache_file)
            if summary is None:
                logger.warning("Failed to load cached summary, regenerating...")
                summary = get_migration_summary(confluence_client)
                save_migration_summary(summary, cache_file)
        else:
            # Get migration summary
            logger.info("Analyzing Confluence content for migration...")
            summary = get_migration_summary(confluence_client)
            save_migration_summary(summary, cache_file)
        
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
        
        # Select spaces to migrate
        selected_spaces = select_spaces_to_migrate(summary['spaces'])
        if not selected_spaces:
            logger.info("No spaces selected. Migration cancelled.")
            sys.exit(0)
        
        # Show selected spaces summary
        selected_pages = sum(space['pages'] for space in selected_spaces)
        selected_attachments = sum(space['attachments'] for space in selected_spaces)
        
        logger.info("=" * 50)
        logger.info("SELECTED SPACES SUMMARY")
        logger.info("=" * 50)
        logger.info(f"Selected Spaces: {len(selected_spaces)}")
        logger.info(f"Selected Pages: {selected_pages}")
        logger.info(f"Selected Attachments: {selected_attachments}")
        logger.info("")
        
        for space in selected_spaces:
            logger.info(f"  - {space['name']} ({space['key']}): {space['pages']} pages, {space['attachments']} attachments")
        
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
        
        migrated_pages = migrate_content(confluence_client, exporter, selected_spaces, logger)
        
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
        logger.error(f"Exception type: {type(e).__name__}")
        import traceback
        logger.error(f"Full traceback:\n{traceback.format_exc()}")
        sys.exit(1)

if __name__ == "__main__":
    main()
