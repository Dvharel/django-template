# News-Summarization-Service

The system is a Django + DRF backend that fetches news articles, stores them in PostgreSQL, and provides summarized content via an API.
It’s fully containerized using Docker and includes background scheduling using Celery and Redis.
New articles are automatically fetched every 6 hours, with ChatGPT (OpenAI) endpoint for content summarization (mock)

Features:

- REST API built with Django REST Framework
- PostgreSQL database for persistent article storage
- Redis caching for summaries
- Celery + Celery Beat for scheduled fetching every 6 hours
- ChatGPT (OpenAI) integration for content summarization (mock)
- Dockerred environment for easy setup and deployment

Architecture
web (Django)
│
├── articles/ # DRF app: models, serializers, views
├── ingestion/ # Celery + management command for fetching
├── news_service/ # Core Django project
├── redis # Cache + Celery broker
└── db (PostgreSQL) # Data persistence

git clone https://github.com/Dvharel/news-summarization-service.git
cd news-summarization-service

Create .env:
Paste this template and fill in your values:

DEBUG=1
SECRET_KEY=dev-secret-change-me
DATABASE_URL=postgres://newsuser:newspass@db:5432/newsdb
NEWS_API_URL=https://newsapi.org/v2/everything
NEWS_API_KEY=your-newsapi-key
NEWS_DEFAULT_QUERY=technology (or anything else you wish)
NEWS_DEFAULT_LANGUAGE=en
SUMMARY_CACHE_TTL=86400
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/1
CELERY_TIMEZONE=UTC

Build and start the containers
bash:
docker compose up -d --build

API Endpoints
| Method | Endpoint | Description |
| ------ | ---------------------------- | --------------------------- |
| GET | `/articles/` | List all articles |
| GET | `/articles/{id}/` | Retrieve a single article |
| GET | `/articles/{id}/summary/` | Get (and cache) the summary |
| POST | `/articles/` _(coming soon)_ | Add a new article |

Example request:

curl http://127.0.0.1:8001/articles/

Logs:

docker compose logs -f beat
docker compose logs -f worker

Manual run:

docker compose exec web python manage.py fetch_articles --query technology --max 5 --dry-run

Example Response

{
"id": 4,
"title": "Tech Mergers",
"content": "Startups are merging rapidly to survive in the AI race.",
"summary": "Summary: Startups are merging rapidly to survive in the AI race....",
"cached": true
}

for summarizing

- Looks up the article by `id`

Request
bash:
curl http://127.0.0.1:8001/articles/<id>/summary/
