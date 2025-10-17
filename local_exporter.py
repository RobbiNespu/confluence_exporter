"""
Local file exporter for Confluence content
"""
import os
import json
import time
from pathlib import Path
from typing import Dict, Any, List
from bs4 import BeautifulSoup
import markdown
from config import Config

class LocalExporter:
    """Export Confluence content to local files"""
    
    def __init__(self):
        self.export_folder = Path(Config.EXPORT_FOLDER)
        self.export_format = Config.EXPORT_FORMAT
        self.preserve_attachments = Config.PRESERVE_ATTACHMENTS
        self.preserve_comments = Config.PRESERVE_COMMENTS
        self.export_metadata = Config.EXPORT_METADATA
        self.create_index_files = Config.CREATE_INDEX_FILES
        
        # Create export folder structure
        self._setup_export_folder()
    
    def _setup_export_folder(self):
        """Create the export folder structure"""
        self.export_folder.mkdir(parents=True, exist_ok=True)
        
        # Create subfolders
        (self.export_folder / 'pages').mkdir(exist_ok=True)
        (self.export_folder / 'spaces').mkdir(exist_ok=True)
        (self.export_folder / 'attachments').mkdir(exist_ok=True)
        (self.export_folder / 'metadata').mkdir(exist_ok=True)
    
    def export_page(self, confluence_page: Dict[str, Any]) -> Dict[str, Any]:
        """Export a single Confluence page to local files"""
        try:
            # Extract page information
            page_id = confluence_page.get('id', 'unknown')
            title = self._sanitize_filename(confluence_page.get('title', 'Untitled'))
            space_key = confluence_page.get('space', {}).get('key', 'default')
            
            print(f"Exporting page: {title} (ID: {page_id}) to space: {space_key}")
            
            # Create space folder
            space_folder = self.export_folder / 'spaces' / space_key
            space_folder.mkdir(parents=True, exist_ok=True)
            print(f"Created/verified space folder: {space_folder}")
            
            # Create page folder
            page_folder = space_folder / f"{page_id}_{title}"
            page_folder.mkdir(exist_ok=True)
            print(f"Created page folder: {page_folder}")
            
            # Export content
            print(f"Exporting content for page: {title}")
            content_result = self._export_content(confluence_page, page_folder)
            print(f"Content exported: {list(content_result.keys())}")
            
            # Export attachments
            attachments_result = []
            if self.preserve_attachments and 'attachments' in confluence_page:
                print(f"Exporting {len(confluence_page['attachments'])} attachments for page: {title}")
                attachments_result = self._export_attachments(confluence_page['attachments'], page_folder)
                print(f"Attachments exported: {len(attachments_result)}")
            
            # Export comments
            comments_result = []
            if self.preserve_comments and 'comments' in confluence_page:
                print(f"Exporting {len(confluence_page['comments'])} comments for page: {title}")
                comments_result = self._export_comments(confluence_page['comments'], page_folder)
                print(f"Comments exported: {len(comments_result)}")
            
            # Export metadata
            metadata_result = {}
            if self.export_metadata:
                print(f"Exporting metadata for page: {title}")
                metadata_result = self._export_metadata(confluence_page, page_folder)
                print("Metadata exported")
            
            # Create index file for the page
            if self.create_index_files:
                print(f"Creating index file for page: {title}")
                self._create_page_index(page_folder, title, content_result, attachments_result, comments_result, metadata_result)
                print("Index file created")
            
            print(f"Successfully exported page: {title}")
            
            return {
                'page_id': page_id,
                'title': title,
                'space': space_key,
                'export_path': str(page_folder),
                'content_files': content_result,
                'attachments': attachments_result,
                'comments': comments_result,
                'metadata': metadata_result
            }
            
        except Exception as e:
            print(f"Failed to export page '{title}': {e}")
            raise
    
    def _export_content(self, confluence_page: Dict[str, Any], page_folder: Path) -> Dict[str, str]:
        """Export page content in specified format(s)"""
        storage_content = confluence_page.get('body', {}).get('storage', {}).get('value', '')
        if not storage_content:
            storage_content = "<p>No content available</p>"
        
        # Convert to clean HTML
        html_content = self._convert_to_html(storage_content)
        
        result = {}
        
        if self.export_format in ['html', 'both']:
            html_file = page_folder / 'content.html'
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(self._create_html_document(html_content, confluence_page))
            result['html'] = str(html_file)
        
        if self.export_format in ['markdown', 'both']:
            markdown_content = self._html_to_markdown(html_content)
            md_file = page_folder / 'content.md'
            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            result['markdown'] = str(md_file)
        
        return result
    
    def _export_attachments(self, attachments: List[Dict[str, Any]], page_folder: Path) -> List[Dict[str, Any]]:
        """Export page attachments"""
        attachments_folder = page_folder / 'attachments'
        attachments_folder.mkdir(exist_ok=True)
        
        exported_attachments = []
        
        for attachment in attachments:
            try:
                filename = attachment.get('title', 'unknown')
                download_url = attachment.get('_links', {}).get('download', '')
                
                if download_url:
                    # Note: In a real implementation, you'd download the file here
                    # For now, we'll just create a placeholder
                    attachment_file = attachments_folder / filename
                    
                    # Create a placeholder file with attachment info
                    with open(attachment_file, 'w', encoding='utf-8') as f:
                        f.write(f"Attachment: {filename}\n")
                        f.write(f"Original URL: {download_url}\n")
                        f.write(f"Size: {attachment.get('extensions', {}).get('fileSize', 'Unknown')}\n")
                        f.write(f"Content Type: {attachment.get('extensions', {}).get('mediaType', 'Unknown')}\n")
                    
                    exported_attachments.append({
                        'filename': filename,
                        'local_path': str(attachment_file),
                        'original_url': download_url,
                        'size': attachment.get('extensions', {}).get('fileSize', 0),
                        'content_type': attachment.get('extensions', {}).get('mediaType', '')
                    })
                
            except Exception as e:
                print(f"Failed to export attachment {filename}: {e}")
        
        return exported_attachments
    
    def _export_comments(self, comments: List[Dict[str, Any]], page_folder: Path) -> List[Dict[str, Any]]:
        """Export page comments"""
        comments_folder = page_folder / 'comments'
        comments_folder.mkdir(exist_ok=True)
        
        exported_comments = []
        
        for i, comment in enumerate(comments):
            try:
                comment_content = comment.get('body', {}).get('storage', {}).get('value', '')
                author = comment.get('version', {}).get('by', {}).get('displayName', 'Unknown')
                created = comment.get('created', '')
                
                comment_file = comments_folder / f"comment_{i+1}.html"
                
                with open(comment_file, 'w', encoding='utf-8') as f:
                    f.write(f"<div class='comment'>\n")
                    f.write(f"<div class='comment-header'>\n")
                    f.write(f"<strong>Author:</strong> {author}<br>\n")
                    f.write(f"<strong>Date:</strong> {created}\n")
                    f.write(f"</div>\n")
                    f.write(f"<div class='comment-content'>\n")
                    f.write(self._convert_to_html(comment_content))
                    f.write(f"</div>\n")
                    f.write(f"</div>\n")
                
                exported_comments.append({
                    'file': str(comment_file),
                    'author': author,
                    'created': created,
                    'content': comment_content
                })
                
            except Exception as e:
                print(f"Failed to export comment {i+1}: {e}")
        
        return exported_comments
    
    def _export_metadata(self, confluence_page: Dict[str, Any], page_folder: Path) -> Dict[str, Any]:
        """Export page metadata"""
        metadata = {
            'id': confluence_page.get('id'),
            'title': confluence_page.get('title'),
            'space': confluence_page.get('space', {}).get('key'),
            'version': confluence_page.get('version', {}).get('number'),
            'created': confluence_page.get('created'),
            'modified': confluence_page.get('version', {}).get('when'),
            'author': confluence_page.get('version', {}).get('by', {}).get('displayName'),
            'labels': [label.get('name', '') for label in confluence_page.get('metadata', {}).get('labels', {}).get('results', [])],
            'ancestors': [ancestor.get('title', '') for ancestor in confluence_page.get('ancestors', [])],
            'descendants': [descendant.get('title', '') for descendant in confluence_page.get('descendants', [])]
        }
        
        metadata_file = page_folder / 'metadata.json'
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        return metadata
    
    def _create_page_index(self, page_folder: Path, title: str, content_files: Dict, attachments: List, comments: List, metadata: Dict):
        """Create an index file for the page"""
        index_file = page_folder / 'index.html'
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>{title}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 10px; border-radius: 5px; }}
        .section {{ margin: 20px 0; }}
        .file-list {{ background-color: #f9f9f9; padding: 10px; border-radius: 5px; }}
        a {{ color: #0066cc; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{title}</h1>
        <p>Exported from Confluence</p>
    </div>
    
    <div class="section">
        <h2>Content Files</h2>
        <div class="file-list">
"""
        
        for format_type, file_path in content_files.items():
            html_content += f'            <p><a href="{Path(file_path).name}">View {format_type.upper()} content</a></p>\n'
        
        html_content += """
        </div>
    </div>
"""
        
        if attachments:
            html_content += """
    <div class="section">
        <h2>Attachments</h2>
        <div class="file-list">
"""
            for attachment in attachments:
                html_content += f'            <p><a href="attachments/{Path(attachment["local_path"]).name}">{attachment["filename"]}</a></p>\n'
            html_content += """
        </div>
    </div>
"""
        
        if comments:
            html_content += """
    <div class="section">
        <h2>Comments</h2>
        <div class="file-list">
"""
            for comment in comments:
                html_content += f'            <p><a href="comments/{Path(comment["file"]).name}">Comment by {comment["author"]}</a></p>\n'
            html_content += """
        </div>
    </div>
"""
        
        if metadata:
            html_content += """
    <div class="section">
        <h2>Metadata</h2>
        <div class="file-list">
            <p><a href="metadata.json">View metadata (JSON)</a></p>
        </div>
    </div>
"""
        
        html_content += """
</body>
</html>
"""
        
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    def _convert_to_html(self, storage_content: str) -> str:
        """Convert Confluence storage format to clean HTML"""
        if not storage_content:
            return "<p>No content available</p>"
        
        soup = BeautifulSoup(storage_content, 'html.parser')
        
        # Remove Confluence-specific attributes
        for element in soup.find_all():
            for attr in list(element.attrs.keys()):
                if attr.startswith('ac:'):
                    del element.attrs[attr]
        
        # Convert macros to HTML
        for macro in soup.find_all(['ac:structured-macro', 'ac:macro']):
            macro_name = macro.get('ac:name', '')
            
            if macro_name == 'code':
                pre_tag = soup.new_tag('pre')
                code_tag = soup.new_tag('code')
                code_tag.string = macro.get_text()
                pre_tag.append(code_tag)
                macro.replace_with(pre_tag)
            else:
                # For other macros, just extract text
                macro.replace_with(macro.get_text())
        
        return str(soup)
    
    def _html_to_markdown(self, html_content: str) -> str:
        """Convert HTML to Markdown"""
        # This is a basic conversion - you might want to use a more sophisticated library
        md = markdown.Markdown()
        return md.convert(html_content)
    
    def _create_html_document(self, content: str, confluence_page: Dict[str, Any]) -> str:
        """Create a complete HTML document"""
        title = confluence_page.get('title', 'Untitled')
        author = confluence_page.get('version', {}).get('by', {}).get('displayName', 'Unknown')
        created = confluence_page.get('created', '')
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
        .metadata {{ color: #666; font-size: 0.9em; }}
        pre {{ background-color: #f4f4f4; padding: 10px; border-radius: 4px; overflow-x: auto; }}
        code {{ background-color: #f4f4f4; padding: 2px 4px; border-radius: 2px; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{title}</h1>
        <div class="metadata">
            <p><strong>Author:</strong> {author}</p>
            <p><strong>Created:</strong> {created}</p>
            <p><strong>Source:</strong> Confluence</p>
        </div>
    </div>
    
    <div class="content">
        {content}
    </div>
</body>
</html>
"""
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for filesystem compatibility"""
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Limit length
        if len(filename) > 100:
            filename = filename[:97] + "..."
        
        return filename.strip()
    
    def create_space_index(self, space_key: str, pages: List[Dict[str, Any]]):
        """Create an index file for a space"""
        space_folder = self.export_folder / 'spaces' / space_key
        index_file = space_folder / 'index.html'
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Space: {space_key}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 10px; border-radius: 5px; }}
        .page-list {{ margin: 20px 0; }}
        .page-item {{ background-color: #f9f9f9; padding: 10px; margin: 5px 0; border-radius: 5px; }}
        a {{ color: #0066cc; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Space: {space_key}</h1>
        <p>Pages exported from Confluence</p>
    </div>
    
    <div class="page-list">
        <h2>Pages ({len(pages)})</h2>
"""
        
        for page in pages:
            page_path = Path(page['export_path']).name
            html_content += f"""
        <div class="page-item">
            <h3><a href="{page_path}/index.html">{page['title']}</a></h3>
            <p>ID: {page['page_id']}</p>
        </div>
"""
        
        html_content += """
    </div>
</body>
</html>
"""
        
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    def create_master_index(self, all_pages: List[Dict[str, Any]]):
        """Create a master index file for all exported content"""
        index_file = self.export_folder / 'index.html'
        
        # Group pages by space
        spaces = {}
        for page in all_pages:
            space = page['space']
            if space not in spaces:
                spaces[space] = []
            spaces[space].append(page)
        
        html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>Confluence Export</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; margin-bottom: 20px; }
        .space-section { margin: 20px 0; }
        .space-header { background-color: #e0e0e0; padding: 10px; border-radius: 5px; }
        .page-list { margin: 10px 0; }
        .page-item { background-color: #f9f9f9; padding: 8px; margin: 3px 0; border-radius: 3px; }
        a { color: #0066cc; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Confluence Export</h1>
        <p>All content exported from Confluence</p>
        <p>Total pages: {}</p>
        <p>Total spaces: {}</p>
    </div>
""".format(len(all_pages), len(spaces))
        
        for space_key, pages in spaces.items():
            html_content += f"""
    <div class="space-section">
        <div class="space-header">
            <h2>Space: {space_key} ({len(pages)} pages)</h2>
            <p><a href="spaces/{space_key}/index.html">View space index</a></p>
        </div>
        <div class="page-list">
"""
            
            for page in pages:
                page_path = f"spaces/{space_key}/{Path(page['export_path']).name}"
                html_content += f"""
            <div class="page-item">
                <a href="{page_path}/index.html">{page['title']}</a>
                <span style="color: #666; font-size: 0.9em;">(ID: {page['page_id']})</span>
            </div>
"""
            
            html_content += """
        </div>
    </div>
"""
        
        html_content += """
</body>
</html>
"""
        
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
