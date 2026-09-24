#!/bin/bash
# Script to create a clean export of the project without Git metadata
# This is for sharing the project for review without Git history/remotes

set -e

echo "=== Creating Clean Export of Dalal Project ==="
echo ""

# Get current directory
PROJECT_DIR="$(pwd)"
PROJECT_NAME="$(basename "$PROJECT_DIR")"
EXPORT_DIR="${PROJECT_DIR}_clean_export"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo "Project directory: $PROJECT_DIR"
echo "Export directory: $EXPORT_DIR"
echo ""

# Create export directory
echo "Creating export directory..."
rm -rf "$EXPORT_DIR"
mkdir -p "$EXPORT_DIR"

# Copy all files except excluded ones
echo "Copying source files (excluding Git metadata, venv, database, cache)..."
rsync -av \
    --exclude='.git/' \
    --exclude='.gitignore' \
    --exclude='venv/' \
    --exclude='.venv/' \
    --exclude='ENV/' \
    --exclude='env/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='*.pyo' \
    --exclude='*.pyd' \
    --exclude='.Python' \
    --exclude='db.sqlite3' \
    --exclude='db.sqlite3-journal' \
    --exclude='db.sqlite3-shm' \
    --exclude='db.sqlite3-wal' \
    --exclude='*.sqlite3' \
    --exclude='*.sqlite3-journal' \
    --exclude='*.sqlite3-shm' \
    --exclude='*.sqlite3-wal' \
    --exclude='*.log' \
    --exclude='logs/' \
    --exclude='.env' \
    --exclude='.env.local' \
    --exclude='.env.production' \
    --exclude='.env.staging' \
    --exclude='local_settings.py' \
    --exclude='staticfiles/' \
    --exclude='media/' \
    --exclude='backups/' \
    --exclude='*.bak' \
    --exclude='*.backup' \
    --exclude='*.tmp' \
    --exclude='*.temp' \
    --exclude='.pytest_cache/' \
    --exclude='.coverage' \
    --exclude='htmlcov/' \
    --exclude='.mypy_cache/' \
    --exclude='node_modules/' \
    --exclude='.DS_Store' \
    --exclude='Thumbs.db' \
    --exclude='.vscode/' \
    --exclude='.idea/' \
    --exclude='.cursor/' \
    --exclude='.windsurf/' \
    --exclude='*.swp' \
    --exclude='*.swo' \
    --exclude='*~' \
    --exclude='build/' \
    --exclude='dist/' \
    --exclude='*.egg-info/' \
    --exclude='.eggs/' \
    --exclude='lib/' \
    --exclude='lib64/' \
    --exclude='parts/' \
    --exclude='sdist/' \
    --exclude='var/' \
    --exclude='wheels/' \
    --exclude='pip-wheel-metadata/' \
    --exclude='.ipynb_checkpoints/' \
    --exclude='*.ipynb' \
    --exclude='celerybeat-schedule' \
    --exclude='celerybeat.pid' \
    --exclude='*.BACKUP' \
    --exclude='_audit_*.py' \
    --exclude='_audit_*.txt' \
    --exclude='_makemigrations_out.txt' \
    --exclude='template_errors*.json' \
    --exclude='_apply_patch.py' \
    --exclude='.force-railway-rebuild*' \
    --exclude='.force-rebuild*' \
    --exclude='.railway-force-rebuild*' \
    --exclude='.railway-rebuild' \
    --exclude='force_rebuild.txt' \
    --exclude='docker-cache-bust' \
    --exclude='force_rebuild*' \
    "$PROJECT_DIR/" "$EXPORT_DIR/"

# Create a minimal .gitignore for the export
echo "Creating minimal .gitignore for export..."
cat > "$EXPORT_DIR/.gitignore" << 'EOF'
# ============================================================
# دلال — .gitignore (Clean Export Version)
# ============================================================

# --- Python ---
__pycache__/
*.py[cod]
*$py.class
*.so
.Python

# --- Virtual environments ---
.venv/
venv/
ENV/
env/
env.bak/
venv.bak/

# --- Django ---
*.log
local_settings.py
db.sqlite3
db.sqlite3-journal
db.sqlite3-shm
db.sqlite3-wal
*.sqlite3
*.sqlite3-journal
*.sqlite3-shm
*.sqlite3-wal
/staticfiles/
/media/

# --- Secrets ---
.env
.env.local
.env.production
.env.staging

# --- IDE ---
.vscode/
.idea/
*.swp
*.swo
*~
.cursor/
.windsurf/

# --- OS ---
.DS_Store
Thumbs.db

# --- Backup / archive files ---
*.bak
*.backup
*.zip
*.tar.gz
/backups/

# --- Temporary / audit files ---
*.tmp
*.temp
.cache/
_apply_patch.py
_audit_*.py
_audit_*.txt
_makemigrations_out.txt
template_errors*.json

# --- pytest ---
.pytest_cache/
.coverage
htmlcov/

# --- MyPy ---
.mypy_cache/
.dmypy.json
dmypy.json

# --- Celery ---
celerybeat-schedule
celerybeat.pid

# --- Jupyter ---
.ipynb_checkpoints/
*.ipynb

# --- Distribution / packaging ---
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
pip-wheel-metadata/
*.egg-info/
.installed.cfg
.egg

# --- Sphinx ---
docs/_build/

# Migration backups
*.BACKUP
EOF

# Create a README for the export
echo "Creating export README..."
cat > "$EXPORT_DIR/README_EXPORT.md" << 'EOF'
# Dalal Project - Clean Export

This is a clean export of the Dalal project, suitable for:
- Code review
- External sharing
- Backup of source code only

## What's Included:
- ✅ All source code
- ✅ Configuration files
- ✅ Documentation
- ✅ Dockerfile and deployment scripts
- ✅ Requirements and dependencies

## What's Excluded:
- ❌ Git metadata (.git/)
- ❌ Virtual environments (venv/, .venv/)
- ❌ Database files (db.sqlite3, *.sqlite3)
- ❌ Environment files (.env, .env.*)
- ❌ Cache files (__pycache__/, .pytest_cache/)
- ❌ Logs (*.log, logs/)
- ❌ IDE settings (.vscode/, .idea/)
- ❌ Backup files (*.bak, *.backup)
- ❌ Temporary files (*.tmp, *.temp)

## How to Use:

1. **Extract and Setup:**
   ```bash
   # Extract the zip/tar.gz
   cd dalal_project_clean_export
   
   # Create virtual environment
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Install dependencies
   pip install -r requirements.txt
   
   # Setup environment
   cp .env.example .env
   # Edit .env with your settings
   ```

2. **Initialize Git (if needed):**
   ```bash
   git init
   git add .
   git commit -m "Initial commit from clean export"
   ```

3. **Run Migrations:**
   ```bash
   python manage.py migrate
   ```

4. **Create Superuser:**
   ```bash
   python manage.py createsuperuser
   ```

5. **Run Development Server:**
   ```bash
   python manage.py runserver
   ```

## Important Notes:

- This export does NOT include database data
- This export does NOT include Git history
- This export does NOT include sensitive configuration
- You will need to set up a fresh database
- You will need to configure environment variables

## Production Deployment:

Follow the deployment guide in the project documentation for Railway or other platforms.

---

**Export Date:** [DATE]
**Export Size:** [SIZE]
**Version:** [VERSION]
EOF

# Replace placeholders in README
EXPORT_SIZE=$(du -sh "$EXPORT_DIR" | cut -f1)
sed -i "s/\[DATE\]/$(date '+%Y-%m-%d %H:%M:%S')/g" "$EXPORT_DIR/README_EXPORT.md"
sed -i "s/\[SIZE\]/$EXPORT_SIZE/g" "$EXPORT_DIR/README_EXPORT.md"

# Calculate export size
echo ""
echo "=== Export Summary ==="
echo "Export directory: $EXPORT_DIR"
echo "Export size: $EXPORT_SIZE"
echo ""

# Count files
FILE_COUNT=$(find "$EXPORT_DIR" -type f | wc -l)
echo "Files copied: $FILE_COUNT"
echo ""

# Show what was excluded
echo "Excluded items:"
echo "  - .git/ (Git metadata - 12MB)"
echo "  - venv/, .venv/ (Virtual environments)"
echo "  - db.sqlite3 (Database - 5.3MB)"
echo "  - __pycache__/ (Python cache)"
echo "  - logs/ (Log files)"
echo "  - .env* (Environment files)"
echo "  - staticfiles/, media/ (Generated files)"
echo ""

# Create archive
echo "Creating archive..."
ARCHIVE_NAME="${PROJECT_NAME}_clean_${TIMESTAMP}.tar.gz"
tar -czf "$ARCHIVE_NAME" "$EXPORT_DIR"

ARCHIVE_SIZE=$(du -sh "$ARCHIVE_NAME" | cut -f1)
echo "Archive created: $ARCHIVE_NAME ($ARCHIVE_SIZE)"
echo ""

echo "=== Clean Export Complete ==="
echo ""
echo "Export location: $EXPORT_DIR"
echo "Archive location: $ARCHIVE_NAME"
echo ""
echo "You can now share the archive for code review."
echo ""
echo "To use the export:"
echo "  1. Extract: tar -xzf $ARCHIVE_NAME"
echo "  2. cd ${PROJECT_NAME}_clean_export"
echo "  3. Follow instructions in README_EXPORT.md"
