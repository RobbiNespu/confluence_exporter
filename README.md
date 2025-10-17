# Confluence to Local Folder Migration Tool

This tool exports all content from a self-hosted Confluence instance to local files, preserving the structure and content in HTML and/or Markdown format.

## Features

- **Complete Content Export**: Exports pages, attachments, comments, and metadata
- **Multiple Formats**: Supports HTML and Markdown export formats
- **Organized Structure**: Creates a well-organized folder structure by spaces
- **Index Files**: Generates index files for easy navigation
- **Progress Tracking**: Shows progress during migration
- **Dry Run Mode**: Test the migration without creating files
- **Configurable**: Highly configurable via environment variables

## Prerequisites

- Python 3.13 or higher
- Access to a self-hosted Confluence instance
- Confluence user credentials (username/password or API token)

## Installation

1. Clone or download this repository
2. Create virtual enviroment
   ```bash
   python -m venv .venv
   .venv/Scripts/activate
   ```
3. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

1. Copy the example environment file:
   ```bash
   cp env.example .env
   ```

2. Edit `.env` with your Confluence settings:
   ```bash
   # Confluence Configuration
   CONFLUENCE_BASE_URL=http://confluence.yourdomain.local:8090
   CONFLUENCE_USERNAME=your_username
   CONFLUENCE_PASSWORD=your_password
   # OR use API token instead of username/password
   # CONFLUENCE_API_TOKEN=your_api_token

   # Local Export Configuration
   EXPORT_FOLDER=./confluence_export
   EXPORT_FORMAT=html  # html, markdown, or both

   # Migration Settings
   MIGRATION_BATCH_SIZE=10
   MIGRATION_DELAY_SECONDS=1
   DRY_RUN=false

   # Content Settings
   PRESERVE_ATTACHMENTS=true
   PRESERVE_COMMENTS=true
   EXPORT_METADATA=true
   CREATE_INDEX_FILES=true

   # Output Settings
   LOG_LEVEL=INFO
   LOG_FILE=migration.log
   ```

### Configuration Options

#### Confluence Authentication
- `CONFLUENCE_BASE_URL`: Your Confluence instance URL
- `CONFLUENCE_USERNAME` / `CONFLUENCE_PASSWORD`: Basic authentication
- `CONFLUENCE_API_TOKEN`: Alternative to username/password (recommended)

#### Export Settings
- `EXPORT_FOLDER`: Local folder where content will be exported
- `EXPORT_FORMAT`: Export format - `html`, `markdown`, or `both`

#### Migration Settings
- `MIGRATION_BATCH_SIZE`: Number of pages to process in each batch
- `MIGRATION_DELAY_SECONDS`: Delay between API requests (to avoid rate limiting)
- `DRY_RUN`: Set to `true` to test without creating files

#### Content Settings
- `PRESERVE_ATTACHMENTS`: Export page attachments
- `PRESERVE_COMMENTS`: Export page comments
- `EXPORT_METADATA`: Export page metadata as JSON
- `CREATE_INDEX_FILES`: Create HTML index files for navigation

## Usage

### Basic Migration

1. Configure your `.env` file with Confluence credentials
2. Run the migration:
   ```bash
   python migrate.py
   ```

### Dry Run

Test the migration without creating files:
```bash
# Set DRY_RUN=true in .env file, then run:
python migrate.py
```

### Viewing Exported Content

After migration, open `{EXPORT_FOLDER}/index.html` in your web browser to navigate the exported content.

## Export Structure

The tool creates the following folder structure:

```
confluence_export/
├── index.html                    # Master index
├── spaces/                       # Content organized by spaces
│   ├── SPACE1/
│   │   ├── index.html           # Space index
│   │   ├── PAGE1_ID_Title/
│   │   │   ├── index.html       # Page index
│   │   │   ├── content.html     # Page content (HTML)
│   │   │   ├── content.md       # Page content (Markdown)
│   │   │   ├── metadata.json    # Page metadata
│   │   │   ├── attachments/     # Page attachments
│   │   │   └── comments/        # Page comments
│   │   └── PAGE2_ID_Title/
│   │       └── ...
│   └── SPACE2/
│       └── ...
└── migration.log                 # Migration log file
```

## Content Conversion

The tool converts Confluence-specific content to standard formats:

- **Macros**: Confluence macros are converted to HTML equivalents
- **Code Blocks**: Preserved with syntax highlighting
- **Tables**: Converted to standard HTML tables
- **Links**: Confluence page links are preserved
- **Attachments**: Downloaded and organized in folders
- **Comments**: Exported as separate HTML files

## Troubleshooting

### Connection Issues
- Verify your Confluence URL is accessible
- Check your credentials (username/password or API token)
- Ensure your user has read access to all spaces

### Rate Limiting
- Increase `MIGRATION_DELAY_SECONDS` if you encounter rate limiting
- Reduce `MIGRATION_BATCH_SIZE` for slower processing

### Large Exports
- For large Confluence instances, consider running during off-peak hours
- Monitor disk space as attachments can be large
- Use dry run mode first to estimate export size

### Permission Issues
- Ensure the export folder is writable
- Check that you have sufficient disk space

## Logging

The tool creates detailed logs in `migration.log`. Log levels:
- `DEBUG`: Detailed debugging information
- `INFO`: General information (default)
- `WARNING`: Warning messages
- `ERROR`: Error messages

## API Rate Limits

Confluence has API rate limits. The tool includes delays between requests to respect these limits. If you encounter rate limiting:

1. Increase `MIGRATION_DELAY_SECONDS`
2. Reduce `MIGRATION_BATCH_SIZE`
3. Run during off-peak hours

## Security Notes

- Store your `.env` file securely and never commit it to version control
- Use API tokens instead of passwords when possible
- Ensure your Confluence instance is properly secured

## Support

For issues or questions:
1. Check the migration log for error details
2. Verify your configuration settings
3. Test with a small subset of content first using dry run mode

## References
- https://docs.atlassian.com/atlassian-confluence/REST/6.5.2/
- https://developer.atlassian.com/cloud/confluence/rest/v2/intro/

## License

This tool is provided as-is for educational and migration purposes.

K THX BYE. 73
Robbi Nespu <robbi.nespu@markono.com>

> I built this tool… well, let’s just say I’d rather not get into the backstory. It was a frustrating experience.
> I’m releasing it publicly in case someone else is searching for the same kind of solution. 
> When I looked around, I couldn’t find anything available—only paid software, and let’s be honest, most people aren’t keen on shelling out money for something like this.