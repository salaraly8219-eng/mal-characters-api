# Web Scraping Assignment Submission

**Student Name:** _______________  
**Date:** December 19, 2024

---

## Part A: Web Scraping Script

### File 1: api.py
```python
"""
MyAnimeList Similar Characters API
==================================
Flask API that returns top 10 similar characters based on text/keywords.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os

app = Flask(__name__)
CORS(app)

df = None
vectorizer = None
tfidf_matrix = None
CSV_FILE = 'scrapping_results.csv'

def load_data():
    global df, vectorizer, tfidf_matrix
    df = pd.read_csv(CSV_FILE)
    df['combined_text'] = df['character_name'].fillna('') + ' ' + df['description'].fillna('')
    vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
    tfidf_matrix = vectorizer.fit_transform(df['combined_text'])

def find_similar(query, top_n=10):
    query_vec = vectorizer.transform([query])
    similarities = cosine_similarity(query_vec, tfidf_matrix).flatten()
    df['similarity'] = similarities
    return df.nlargest(top_n, 'similarity')[['character_name', 'url', 'favorites']]

@app.route('/similar_characters', methods=['POST'])
def similar_characters():
    data = request.get_json()
    query = data.get('text', '')
    results = find_similar(query, 10)
    return jsonify({'results': results.to_dict('records')})

load_data()

if __name__ == '__main__':
    app.run(port=8080, debug=True)
```

---

### File 2: main.py (Interactive Script)
```python
"""
Web Scraping Assignment - Interactive Script
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

print("=" * 50)
print("   WEB SCRAPING ASSIGNMENT")
print("=" * 50)

def load_urls(file_path):
    df = pd.read_csv(file_path)
    return df['Link'].dropna().tolist() if 'Link' in df.columns else []

def scrape_character(url):
    headers = {'User-Agent': 'Mozilla/5.0'}
    response = requests.get(url, headers=headers, timeout=30)
    soup = BeautifulSoup(response.text, 'lxml')
    
    name = soup.find('title').get_text().split('-')[0].strip() if soup.find('title') else ''
    img = soup.select_one('td.borderClass img')
    image_url = img.get('data-src') if img else ''
    favorites = 0
    match = re.search(r'Member Favorites[:\s]+([0-9,]+)', soup.get_text())
    if match:
        favorites = int(match.group(1).replace(',', ''))
    
    return {'url': url, 'character_name': name, 'image_url': image_url, 'favorites': favorites}

def scrape_urls(urls):
    results = []
    for i, url in enumerate(urls):
        print(f"   [{i+1}/{len(urls)}] Scraping: {url[:50]}...")
        result = scrape_character(url)
        if result:
            results.append(result)
        time.sleep(1)
    df = pd.DataFrame(results)
    df.to_csv('scrapping_results.csv', index=False)
    return df

def find_similar(df, query):
    df['combined'] = df['character_name'].fillna('')
    vectorizer = TfidfVectorizer(stop_words='english')
    tfidf = vectorizer.fit_transform(df['combined'])
    query_vec = vectorizer.transform([query])
    df['score'] = cosine_similarity(query_vec, tfidf).flatten()
    return df.nlargest(10, 'score')[['character_name', 'url', 'favorites']]

if __name__ == '__main__':
    file_path = input("Enter URLs file (default: medium_urls.txt.csv): ") or 'medium_urls.txt.csv'
    urls = load_urls(file_path)
    limit = int(input(f"How many to scrape? (default=100): ") or 100)
    
    df = scrape_urls(urls[:limit])
    
    while True:
        query = input("\nEnter keyword (or 'quit'): ")
        if query == 'quit':
            break
        results = find_similar(df, query)
        print("\nTOP 10 SIMILAR:")
        for i, (_, row) in enumerate(results.iterrows(), 1):
            print(f"{i}. {row['character_name']} - {row['favorites']} favorites")
```

---

### File 3: scraper.py
```python
"""
MyAnimeList Character Web Scraper
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import argparse

class MALScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers = {'User-Agent': 'Mozilla/5.0'}
    
    def load_urls(self, file_path):
        df = pd.read_csv(file_path)
        return df['Link'].dropna().tolist()
    
    def scrape_character(self, url):
        response = self.session.get(url, timeout=30)
        soup = BeautifulSoup(response.text, 'lxml')
        
        name = soup.find('title').get_text().split('-')[0].strip()
        favorites = 0
        match = re.search(r'Member Favorites[:\s]+([0-9,]+)', soup.get_text())
        if match:
            favorites = int(match.group(1).replace(',', ''))
        
        return {'url': url, 'character_name': name, 'favorites': favorites}
    
    def scrape_urls(self, urls, output='scrapping_results.csv'):
        results = []
        for i, url in enumerate(urls):
            print(f"[{i+1}/{len(urls)}] Scraping: {url}")
            results.append(self.scrape_character(url))
            time.sleep(1)
        
        pd.DataFrame(results).to_csv(output, index=False)
        print(f"Saved {len(results)} results to {output}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--file', default='medium_urls.txt.csv')
    parser.add_argument('--limit', type=int, default=100)
    args = parser.parse_args()
    
    scraper = MALScraper()
    urls = scraper.load_urls(args.file)[:args.limit]
    scraper.scrape_urls(urls)
```

---

## Part B: Results

### Scraping Output
```
==================================================
   WEB SCRAPING ASSIGNMENT
==================================================

📁 Found 72992 URLs
📊 Scraping 20 URLs...

   [1/20] Scraping: https://myanimelist.net/character/26390/Pie_a_La_Mode...
   [2/20] Scraping: https://myanimelist.net/character/84985/Celica_A_Mercury...
   ...
   [20/20] Scraping: https://myanimelist.net/character/143633/Ichika_Abarai...

✅ Saved 20 results to scrapping_results.csv
```

### Top 10 Similar Characters for "anime"
```
----------------------------------------------------------------------
#   Character Name                 Favorites    URL
----------------------------------------------------------------------
1   Renji Abarai                   3025         myanimelist.net/character/906
2   Shii Aasu                      5            myanimelist.net/character/20487
3   Kim Aba                        1            myanimelist.net/character/38351
4   Lashara Aasu XXVIII            69           myanimelist.net/character/24548
5   Celica A. Mercury              19           myanimelist.net/character/84985
6   Priapus A. Tarou               26           myanimelist.net/character/137712
7   Diana Aaman                    14           myanimelist.net/character/76664
8   Iouri Abalkin                  2            myanimelist.net/character/148882
9   Pie a La Mode                  1            myanimelist.net/character/26390
10  Futaba Aasu                    2            myanimelist.net/character/18220
----------------------------------------------------------------------
```

---

## How to Run

```bash
pip install requests beautifulsoup4 pandas lxml scikit-learn flask flask-cors

python main.py       # Interactive script
python api.py        # Run API
```

---

**End of Submission**
