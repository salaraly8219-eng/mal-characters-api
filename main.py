"""
Web Scraping Assignment - Interactive Script
=============================================
This script:
1. Asks for URLs file to scrape
2. Scrapes data and saves to CSV
3. Asks for keyword and shows top 10 similar results
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

print("\n" + "="*50)
print("   WEB SCRAPING ASSIGNMENT")
print("="*50)

# ============ PART 1: SCRAPING ============

def load_urls(file_path):
    """Load URLs from CSV or TXT file."""
    urls = []
    if file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
        if 'Link' in df.columns:
            urls = df['Link'].dropna().tolist()
        else:
            urls = df.iloc[:, 1].dropna().tolist()
    else:
        with open(file_path, 'r') as f:
            urls = [line.strip() for line in f if line.strip().startswith('http')]
    return urls

def scrape_character(url):
    """Scrape a single MyAnimeList character page."""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0'}
        response = requests.get(url, headers=headers, timeout=30)
        soup = BeautifulSoup(response.text, 'lxml')
        
        # Extract name
        name = ''
        name_elem = soup.select_one('h2.normal_header span')
        if name_elem:
            name = name_elem.get_text(strip=True)
        if not name:
            title = soup.find('title')
            if title:
                name = title.get_text().split('-')[0].strip()
        
        # Extract image
        img = soup.select_one('td.borderClass img')
        image_url = img.get('data-src') or img.get('src') if img else ''
        
        # Extract description
        desc = ''
        for elem in soup.select('td.borderClass'):
            text = elem.get_text(strip=True)
            if len(text) > 100:
                desc = text[:2000]
                break
        
        # Extract anime appearances
        animes = []
        for link in soup.select('a[href*="/anime/"]')[:5]:
            anime = link.get_text(strip=True)
            if anime and len(anime) > 2:
                animes.append(anime)
        
        # Extract favorites
        favorites = 0
        text = soup.get_text()
        match = re.search(r'Member Favorites[:\s]+([0-9,]+)', text)
        if match:
            favorites = int(match.group(1).replace(',', ''))
        
        return {
            'url': url,
            'character_name': name,
            'image_url': image_url,
            'description': desc[:1000],
            'anime_appearances': ', '.join(animes),
            'favorites': favorites
        }
    except Exception as e:
        print(f"   Error: {e}")
        return None

def scrape_urls(urls, output_file='scrapping_results.csv'):
    """Scrape multiple URLs."""
    results = []
    total = len(urls)
    
    for i, url in enumerate(urls):
        print(f"   [{i+1}/{total}] Scraping: {url[:60]}...")
        result = scrape_character(url)
        if result:
            results.append(result)
        time.sleep(1)  # Rate limiting
    
    # Save to CSV
    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False)
    print(f"\n✅ Saved {len(results)} results to {output_file}")
    return df

# ============ PART 2: SIMILARITY SEARCH ============

def find_similar(df, query, top_n=10):
    """Find top N similar characters based on query."""
    # Combine text fields
    df['combined'] = df['character_name'].fillna('') + ' ' + df['description'].fillna('') + ' ' + df['anime_appearances'].fillna('')
    
    # Create TF-IDF
    vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
    tfidf_matrix = vectorizer.fit_transform(df['combined'])
    
    # Calculate similarity
    query_vec = vectorizer.transform([query])
    similarities = cosine_similarity(query_vec, tfidf_matrix).flatten()
    
    # Get top results
    df['similarity'] = similarities
    df['score'] = df['similarity'] * 0.7 + (df['favorites'] / df['favorites'].max()) * 0.3
    
    top_results = df.nlargest(top_n, 'score')
    return top_results[['character_name', 'url', 'favorites', 'similarity']]


# ============ MAIN PROGRAM ============

if __name__ == '__main__':
    
    # STEP 1: Ask for file
    print("\n📁 STEP 1: Enter URLs file to scrape")
    print("   Default: medium_urls.txt.csv")
    file_path = input("   File path (press Enter for default): ").strip()
    if not file_path:
        file_path = 'medium_urls.txt.csv'
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        exit(1)
    
    # Load URLs
    urls = load_urls(file_path)
    print(f"   Found {len(urls)} URLs")
    
    # Ask how many to scrape
    print("\n📊 STEP 2: How many URLs to scrape?")
    limit = input(f"   Enter number (1-{len(urls)}, default=100): ").strip()
    limit = int(limit) if limit.isdigit() else 100
    urls = urls[:limit]
    
    # Scrape
    print(f"\n🔄 Scraping {len(urls)} URLs...")
    df = scrape_urls(urls)
    
    # STEP 3: Search loop
    print("\n" + "="*50)
    print("   SEARCH FOR SIMILAR CHARACTERS")
    print("="*50)
    
    while True:
        print("\n🔍 STEP 3: Enter keyword/text to search")
        query = input("   Your search (or 'quit' to exit): ").strip()
        
        if query.lower() == 'quit':
            print("\n👋 Goodbye!")
            break
        
        if not query:
            continue
        
        # Find similar
        print(f"\n📋 TOP 10 SIMILAR CHARACTERS for '{query}':\n")
        results = find_similar(df, query)
        
        print("-" * 70)
        print(f"{'#':<3} {'Character Name':<30} {'Favorites':<12} {'URL'}")
        print("-" * 70)
        
        for i, (_, row) in enumerate(results.iterrows(), 1):
            name = row['character_name'][:28] if len(row['character_name']) > 28 else row['character_name']
            print(f"{i:<3} {name:<30} {row['favorites']:<12} {row['url']}")
        
        print("-" * 70)
