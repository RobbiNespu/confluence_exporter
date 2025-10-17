"""
Content mapping logic to convert Confluence format to SharePoint format
"""
import re
from typing import Dict, Any, List
from bs4 import BeautifulSoup

class ContentMapper:
    """Maps Confluence content to SharePoint format"""
    
    def __init__(self):
        self.conversion_rules = {
            'macros': self._convert_macros,
            'attachments': self._convert_attachments,
            'links': self._convert_links,
            'tables': self._convert_tables,
            'code_blocks': self._convert_code_blocks
        }
    
    def map_page(self, confluence_page: Dict[str, Any]) -> Dict[str, Any]:
        """Map a Confluence page to SharePoint format"""
        mapped_page = {
            'title': self._clean_title(confluence_page.get('title', 'Untitled')),
            'content': self._convert_content(confluence_page.get('body', {}).get('storage', {}).get('value', '')),
            'metadata': self._extract_metadata(confluence_page),
            'attachments': self._map_attachments(confluence_page.get('attachments', [])),
            'comments': self._map_comments(confluence_page.get('comments', [])),
            'space': confluence_page.get('space', {}).get('key', 'default')
        }
        
        return mapped_page
    
    def _clean_title(self, title: str) -> str:
        """Clean and sanitize page title"""
        if not title:
            return "Untitled"
        
        # Remove HTML tags
        title = re.sub(r'<[^>]+>', '', title)
        
        # Replace invalid characters for SharePoint
        title = re.sub(r'[<>:"/\\|?*]', '_', title)
        
        # Limit length
        if len(title) > 100:
            title = title[:97] + "..."
        
        return title.strip()
    
    def _convert_content(self, storage_content: str) -> str:
        """Convert Confluence storage format to SharePoint-compatible HTML"""
        if not storage_content:
            return "<p>No content available</p>"
        
        # Parse the content
        soup = BeautifulSoup(storage_content, 'html.parser')
        
        # Apply conversion rules
        for rule_name, rule_func in self.conversion_rules.items():
            soup = rule_func(soup)
        
        # Clean up any remaining Confluence-specific elements
        soup = self._clean_confluence_elements(soup)
        
        return str(soup)
    
    def _convert_macros(self, soup: BeautifulSoup) -> BeautifulSoup:
        """Convert Confluence macros to HTML equivalents"""
        # Code blocks
        for code_macro in soup.find_all('ac:structured-macro', {'ac:name': 'code'}):
            pre_tag = soup.new_tag('pre')
            code_tag = soup.new_tag('code')
            
            # Get the code content
            code_body = code_macro.find('ac:plain-text-body')
            if code_body:
                code_tag.string = code_body.get_text()
            else:
                code_tag.string = code_macro.get_text()
            
            pre_tag.append(code_tag)
            code_macro.replace_with(pre_tag)
        
        # Info panels
        for info_macro in soup.find_all('ac:structured-macro', {'ac:name': 'info'}):
            div_tag = soup.new_tag('div', **{'class': 'info-panel', 'style': 'background-color: #e7f3ff; border-left: 4px solid #2196F3; padding: 10px; margin: 10px 0;'})
            div_tag.string = info_macro.get_text()
            info_macro.replace_with(div_tag)
        
        # Warning panels
        for warning_macro in soup.find_all('ac:structured-macro', {'ac:name': 'warning'}):
            div_tag = soup.new_tag('div', **{'class': 'warning-panel', 'style': 'background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 10px; margin: 10px 0;'})
            div_tag.string = warning_macro.get_text()
            warning_macro.replace_with(div_tag)
        
        # Note panels
        for note_macro in soup.find_all('ac:structured-macro', {'ac:name': 'note'}):
            div_tag = soup.new_tag('div', **{'class': 'note-panel', 'style': 'background-color: #f8f9fa; border-left: 4px solid #6c757d; padding: 10px; margin: 10px 0;'})
            div_tag.string = note_macro.get_text()
            note_macro.replace_with(div_tag)
        
        return soup
    
    def _convert_attachments(self, soup: BeautifulSoup) -> BeautifulSoup:
        """Convert Confluence attachment references to SharePoint links"""
        for attachment in soup.find_all('ac:link', {'ac:attachment': True}):
            filename = attachment.get('ac:filename', '')
            if filename:
                # Create a link to the attachment
                link_tag = soup.new_tag('a', href=f"#attachment-{filename}")
                link_tag.string = filename
                attachment.replace_with(link_tag)
        
        return soup
    
    def _convert_links(self, soup: BeautifulSoup) -> BeautifulSoup:
        """Convert Confluence links to SharePoint-compatible links"""
        for link in soup.find_all('ac:link'):
            href = link.get('ac:href', '')
            if href:
                # Convert Confluence page links
                if '/pages/' in href:
                    page_id = href.split('/pages/')[-1]
                    link_tag = soup.new_tag('a', href=f"#page-{page_id}")
                    link_tag.string = link.get_text()
                    link.replace_with(link_tag)
                else:
                    # External links
                    link_tag = soup.new_tag('a', href=href)
                    link_tag.string = link.get_text()
                    link.replace_with(link_tag)
        
        return soup
    
    def _convert_tables(self, soup: BeautifulSoup) -> BeautifulSoup:
        """Convert Confluence tables to standard HTML tables"""
        for table in soup.find_all('table'):
            # Add basic styling for SharePoint compatibility
            table['style'] = 'border-collapse: collapse; width: 100%;'
            
            for cell in table.find_all(['td', 'th']):
                cell['style'] = 'border: 1px solid #ddd; padding: 8px; text-align: left;'
        
        return soup
    
    def _convert_code_blocks(self, soup: BeautifulSoup) -> BeautifulSoup:
        """Convert code blocks to proper HTML format"""
        for code_block in soup.find_all('ac:structured-macro', {'ac:name': 'code'}):
            pre_tag = soup.new_tag('pre', **{'style': 'background-color: #f4f4f4; padding: 10px; border-radius: 4px; overflow-x: auto;'})
            code_tag = soup.new_tag('code')
            
            # Get language if specified
            language = code_block.get('ac:parameter', {}).get('ac:name', '')
            if language:
                code_tag['class'] = f'language-{language}'
            
            code_body = code_block.find('ac:plain-text-body')
            if code_body:
                code_tag.string = code_body.get_text()
            else:
                code_tag.string = code_block.get_text()
            
            pre_tag.append(code_tag)
            code_block.replace_with(pre_tag)
        
        return soup
    
    def _clean_confluence_elements(self, soup: BeautifulSoup) -> BeautifulSoup:
        """Remove any remaining Confluence-specific elements"""
        # Remove all ac: attributes
        for element in soup.find_all():
            for attr in list(element.attrs.keys()):
                if attr.startswith('ac:'):
                    del element.attrs[attr]
        
        # Remove empty elements
        for element in soup.find_all():
            if not element.get_text().strip() and not element.find_all():
                element.decompose()
        
        return soup
    
    def _extract_metadata(self, confluence_page: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metadata from Confluence page"""
        metadata = {
            'original_id': confluence_page.get('id'),
            'version': confluence_page.get('version', {}).get('number', 1),
            'created': confluence_page.get('created'),
            'modified': confluence_page.get('version', {}).get('when'),
            'author': confluence_page.get('version', {}).get('by', {}).get('displayName', 'Unknown'),
            'space': confluence_page.get('space', {}).get('key', 'default'),
            'labels': [label.get('name', '') for label in confluence_page.get('metadata', {}).get('labels', {}).get('results', [])]
        }
        
        return metadata
    
    def _map_attachments(self, attachments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Map Confluence attachments to SharePoint format"""
        mapped_attachments = []
        
        for attachment in attachments:
            mapped_attachment = {
                'filename': attachment.get('title', ''),
                'size': attachment.get('extensions', {}).get('fileSize', 0),
                'content_type': attachment.get('extensions', {}).get('mediaType', ''),
                'download_url': attachment.get('_links', {}).get('download', ''),
                'created': attachment.get('created'),
                'author': attachment.get('version', {}).get('by', {}).get('displayName', 'Unknown')
            }
            mapped_attachments.append(mapped_attachment)
        
        return mapped_attachments
    
    def _map_comments(self, comments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Map Confluence comments to SharePoint format"""
        mapped_comments = []
        
        for comment in comments:
            mapped_comment = {
                'content': self._convert_content(comment.get('body', {}).get('storage', {}).get('value', '')),
                'author': comment.get('version', {}).get('by', {}).get('displayName', 'Unknown'),
                'created': comment.get('created'),
                'modified': comment.get('version', {}).get('when')
            }
            mapped_comments.append(mapped_comment)
        
        return mapped_comments
