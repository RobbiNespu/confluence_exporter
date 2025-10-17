"""
Confluence API client for fetching content
"""
import requests
import time
from typing import List, Dict, Any, Optional, Generator
from bs4 import BeautifulSoup
from auth import ConfluenceAuth
from config import Config

class ConfluenceClient:
    """Client for interacting with Confluence REST API"""
    
    def __init__(self):
        self.auth = ConfluenceAuth()
        self.base_url = Config.CONFLUENCE_BASE_URL
        self.api_base = f"{self.base_url}/rest/api"
        
    def _make_request(self, endpoint: str, params: Dict = None) -> Dict[str, Any]:
        """Make authenticated request to Confluence API"""
        url = f"{self.api_base}/{endpoint}"
        headers = self.auth.get_auth_headers()
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Request failed for {url}: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response status: {e.response.status_code}")
                print(f"Response content: {e.response.text[:500]}...")
            import traceback
            print(f"Full traceback:\n{traceback.format_exc()}")
            raise
    
    def get_spaces(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all spaces from Confluence"""
        spaces = []
        start = 0
        batch_count = 0
        
        while True:
            batch_count += 1
            params = {
                'limit': limit,
                'start': start,
                'expand': 'description,homepage'
            }
            
            response = self._make_request('space', params)
            batch_spaces = response.get('results', [])
            spaces.extend(batch_spaces)
            
            if len(batch_spaces) < limit:
                break
                
            start += limit
            time.sleep(Config.MIGRATION_DELAY_SECONDS)
        
        return spaces
    
    def get_pages_in_space(self, space_key: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all pages in a specific space"""
        pages = []
        start = 0
        
        while True:
            params = {
                'spaceKey': space_key,
                'limit': limit,
                'start': start,
                'expand': 'body.storage,version,ancestors,descendants,space,history'
            }
            
            response = self._make_request('content', params)
            pages.extend(response.get('results', []))
            
            if len(response.get('results', [])) < limit:
                break
                
            start += limit
            time.sleep(Config.MIGRATION_DELAY_SECONDS)
        
        return pages
    
    def get_page_details(self, page_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific page"""
        params = {
            'expand': 'body.storage,version,ancestors,descendants,space,history,metadata.labels'
        }
        
        return self._make_request(f'content/{page_id}', params)
    
    def get_page_attachments(self, page_id: str) -> List[Dict[str, Any]]:
        """Get attachments for a specific page"""
        params = {
            'expand': 'version,container'
        }
        
        response = self._make_request(f'content/{page_id}/child/attachment', params)
        return response.get('results', [])
    
    def get_page_comments(self, page_id: str) -> List[Dict[str, Any]]:
        """Get comments for a specific page"""
        params = {
            'expand': 'body.storage,version,ancestors'
        }
        
        response = self._make_request(f'content/{page_id}/child/comment', params)
        return response.get('results', [])
    
    def download_attachment(self, attachment_url: str, filename: str) -> bytes:
        """Download an attachment file"""
        headers = self.auth.get_auth_headers()
        # Remove Content-Type for file downloads
        headers.pop('Content-Type', None)
        
        response = requests.get(attachment_url, headers=headers, timeout=60)
        response.raise_for_status()
        return response.content
    
    def get_all_content(self) -> Generator[Dict[str, Any], None, None]:
        """Generator that yields all content from all spaces"""
        spaces = self.get_spaces()
        
        for space in spaces:
            space_key = space['key']
            print(f"Processing space: {space['name']} ({space_key})")
            
            pages = self.get_pages_in_space(space_key)
            
            for page in pages:
                # Get full page details
                page_details = self.get_page_details(page['id'])
                
                # Get attachments if enabled
                if Config.PRESERVE_ATTACHMENTS:
                    page_details['attachments'] = self.get_page_attachments(page['id'])
                
                # Get comments if enabled
                if Config.PRESERVE_COMMENTS:
                    page_details['comments'] = self.get_page_comments(page['id'])
                
                yield page_details
                
                time.sleep(Config.MIGRATION_DELAY_SECONDS)
    
    def convert_storage_to_html(self, storage_content: str) -> str:
        """Convert Confluence storage format to HTML"""
        if not storage_content:
            return ""
        
        # Parse the storage format (which is essentially HTML with some Confluence-specific elements)
        soup = BeautifulSoup(storage_content, 'html.parser')
        
        # Convert Confluence-specific elements to standard HTML
        # This is a basic conversion - you may need to extend this based on your content
        
        # Convert Confluence macros to HTML equivalents
        for macro in soup.find_all(['ac:structured-macro', 'ac:macro']):
            macro_name = macro.get('ac:name', '')
            
            if macro_name == 'code':
                # Convert code blocks
                code_block = soup.new_tag('pre')
                code_block.string = macro.get_text()
                macro.replace_with(code_block)
            elif macro_name == 'info':
                # Convert info panels
                info_div = soup.new_tag('div', **{'class': 'info-panel'})
                info_div.string = macro.get_text()
                macro.replace_with(info_div)
            elif macro_name == 'warning':
                # Convert warning panels
                warning_div = soup.new_tag('div', **{'class': 'warning-panel'})
                warning_div.string = macro.get_text()
                macro.replace_with(warning_div)
            else:
                # For unknown macros, just extract the text content
                macro.replace_with(macro.get_text())
        
        # Remove Confluence-specific attributes
        for element in soup.find_all():
            for attr in list(element.attrs.keys()):
                if attr.startswith('ac:'):
                    del element.attrs[attr]
        
        return str(soup)
