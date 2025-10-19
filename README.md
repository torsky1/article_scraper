# Article Scraper

A Django-based article scraper and REST API that supports both traditional and JavaScript-rendered web pages.

## System Requirements

- Python 3.10+
- PostgreSQL (via Docker or local installation)
- Google Chrome (for JavaScript-rendered pages)
- Internet connection (for ChromeDriver download)

## Installation

1. **Set up PostgreSQL** (choose one option):

   Using Docker:
   ```bash
   docker compose up -d
   # Wait for container to be healthy (about 5-10 seconds)
   docker compose ps
   ```

   Using local PostgreSQL:
   - Ensure PostgreSQL is running on port 5432
   - Create `.env` file in project root with:
     ```
     DB_NAME=articles_db
     DB_USER=postgres
     DB_PASSWORD=postgres
     DB_HOST=localhost
     DB_PORT=5432
     ```

2. **Install Python dependencies**:
   ```bash
   python -m venv .venv
   .\.venv\Scripts\activate  # On Windows
   source .venv/bin/activate  # On Unix
   pip install -r requirements.txt
   ```

## Running the Project

1. **Apply database migrations**:
   ```bash
   python src/manage.py migrate
   ```

2. **Start the development server**:
   ```bash
   python src/manage.py runserver
   ```
   The API will be available at http://127.0.0.1:8000/

## Running the Scraper

To scrape articles from predefined URLs:
```bash
python src/manage.py scrape_articles
```

This command will:
- Fetch articles from configured sources
- Extract content using intelligent content detection
- Save articles to the database
- Skip already existing articles

## API Endpoints

1. **List all articles**
   ```
   GET /articles/
   ```
   Example: http://127.0.0.1:8000/articles/

2. **Get single article**
   ```
   GET /articles/<id>/
   ```
   Example: http://127.0.0.1:8000/articles/1/

3. **Filter articles by domain**
   ```
   GET /articles/?source=<domain>
   ```
   Example: http://127.0.0.1:8000/articles/?source=take-group.github.io

Response format:
- Dates are formatted as `dd.mm.yyyy HH:MM:SS`
- All timestamps are in UTC
- HTML content is preserved in `html_content` field
- Plain text is available in `text_content` field