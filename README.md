# Medium Web Scraper & Similar Articles API

This project contains a complete solution for scraping Medium articles and finding similar articles via API.

## 📁 Project Structure

```
├── scraper.py             # Web scraper for Medium articles
├── api.py                 # Flask API for similar articles
├── requirements.txt       # Python dependencies
├── medium_urls.txt        # Input: URLs to scrape (one per line)
├── scrapping_results.csv  # Output: Scraped article data
└── README.md               # This file
```

## 🚀 Quick Start

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Prepare URLs

Create a file `medium_urls.txt` with one Medium URL per line:
```
https://medium.com/@author/article-1-abc123
https://towardsdatascience.com/article-2-def456
...
```

### Step 3: Run the Scraper

```bash
# Scrape all URLs
python scraper.py

# Or test with sample URLs first
python scraper.py --test

# Use custom input/output files
python scraper.py --file my_urls.txt --output my_results.csv
```

### Step 4: Run the API

```bash
# Local development
python api.py

# The API will run on http://localhost:5000
```

## 📡 API Endpoints

### Find Similar Articles
```bash
POST /similar_articles
Content-Type: application/json

# Using text query:
{"text": "machine learning tutorial for beginners"}

# Using keywords:
{"keywords": "python, data science, pandas"}

# With custom count (max 50):
{"text": "deep learning", "count": 20}
```

**Response:**
```json
{
  "query": "machine learning tutorial for beginners",
  "count": 10,
  "results": [
    {
      "title": "Complete Guide to Machine Learning",
      "url": "https://medium.com/...",
      "claps": 15000,
      "author": "John Doe",
      "reading_time": "12 min read",
      "similarity_score": 0.85
    }
  ]
}
```

### Other Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API documentation |
| `/stats` | GET | Dataset statistics |
| `/health` | GET | Health check |

## ☁️ Deployment to Render (Free)

1. **Create account** at [render.com](https://render.com)

2. **Create new Web Service** → Connect your GitHub repo

3. **Configure:**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn api:app`

4. **Add environment variable:**
   - `CSV_FILE`: `scrapping_results.csv`

5. **Deploy!**

## 📊 Scraped Data Fields

| Field | Description |
|-------|-------------|
| `url` | Article URL |
| `title` | Article title |
| `subtitle` | Article subtitle |
| `text` | Article content (truncated) |
| `no_of_images` | Number of images |
| `image_urls` | Pipe-separated image URLs |
| `no_of_external_links` | Count of external links |
| `author_name` | Author's name |
| `author_url` | Author's profile URL |
| `claps` | Number of claps |
| `reading_time` | Estimated reading time |
| `keywords` | Article keywords/tags |

## ⚠️ Important Notes

- **Rate Limiting**: The scraper includes 2-second delays between requests
- **Resume Support**: Scraper automatically resumes from last progress
- **Error Handling**: Failed URLs are logged and skipped
- **Memory**: For 58,000 articles, ensure ~4GB RAM available

## 📝 License

Educational purposes only. Respect Medium's Terms of Service.
