"""
MyAnimeList Character Web Scraper
=================================
This script scrapes MyAnimeList character pages and extracts:
- Character Name
- Character Image URL
- Description/About
- Anime Appearances
- Voice Actors (Japanese & English)
- Favorites count
- Member count

Usage:
    python scraper.py                        # Scrape from medium_urls.txt.csv
    python scraper.py --file urls.csv        # Scrape from custom file
    python scraper.py --test                 # Test with sample URLs
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import random
import argparse
import os
from urllib.parse import urlparse
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}

REQUEST_DELAY_MIN = 1  # Minimum seconds between requests
REQUEST_DELAY_MAX = 3  # Maximum seconds between requests
MAX_RETRIES = 3
TIMEOUT = 30


class MALScraper:
    """Scraper class for MyAnimeList character pages."""
    
    def __init__(self, output_file='scrapping_results.csv'):
        self.output_file = output_file
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        self.scraped_count = 0
        self.error_count = 0
    
    def load_urls_from_csv(self, file_path='medium_urls.txt.csv'):
        """Load URLs from a CSV file with 'Link' column."""
        urls = []
        try:
            df = pd.read_csv(file_path)
            if 'Link' in df.columns:
                urls = df['Link'].dropna().tolist()
            elif 'url' in df.columns:
                urls = df['url'].dropna().tolist()
            else:
                # Try first column
                urls = df.iloc[:, 0].dropna().tolist() if len(df.columns) > 0 else []
            
            # Filter valid URLs
            urls = [u for u in urls if isinstance(u, str) and u.startswith('http')]
            logger.info(f"Loaded {len(urls)} URLs from {file_path}")
        except Exception as e:
            logger.error(f"Error loading CSV: {e}")
        return urls
    
    def load_urls_from_txt(self, file_path):
        """Load URLs from a text file (one per line)."""
        urls = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    url = line.strip()
                    if url and url.startswith('http'):
                        urls.append(url)
            logger.info(f"Loaded {len(urls)} URLs from {file_path}")
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
        return urls
    
    def load_urls(self, file_path):
        """Load URLs from file (auto-detect format)."""
        if file_path.endswith('.csv'):
            return self.load_urls_from_csv(file_path)
        else:
            return self.load_urls_from_txt(file_path)
    
    def fetch_page(self, url):
        """Fetch a page with retry logic."""
        for attempt in range(MAX_RETRIES):
            try:
                response = self.session.get(url, timeout=TIMEOUT)
                response.raise_for_status()
                return response.text
            except requests.RequestException as e:
                logger.warning(f"Attempt {attempt + 1}/{MAX_RETRIES} failed for {url}: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(REQUEST_DELAY_MIN * (attempt + 1))
        return None
    
    def extract_character_name(self, soup):
        """Extract character name."""
        # Try the main header
        name_elem = soup.select_one('h2.normal_header span[itemprop="name"]')
        if name_elem:
            return name_elem.get_text(strip=True)
        
        # Fallback to h1 or title
        h1 = soup.select_one('h1.title-name, h1.h1')
        if h1:
            return h1.get_text(strip=True)
        
        # Try page title
        title = soup.find('title')
        if title:
            text = title.get_text(strip=True)
            if ' - ' in text:
                return text.split(' - ')[0].strip()
        
        return ''
    
    def extract_image_url(self, soup):
        """Extract character image URL."""
        # Main character image
        img = soup.select_one('td.borderClass img[alt], div.portrait-container img')
        if img:
            return img.get('data-src') or img.get('src') or ''
        
        # Try other image selectors
        img = soup.select_one('img[itemprop="image"]')
        if img:
            return img.get('src') or ''
        
        return ''
    
    def extract_description(self, soup):
        """Extract character description/about."""
        # Look for the description section
        desc_elem = soup.select_one('td.borderClass div[style*="text-align"]')
        if desc_elem:
            text = desc_elem.get_text(separator=' ', strip=True)
            # Clean up the text
            text = re.sub(r'\s+', ' ', text)
            return text[:3000]  # Limit length
        
        # Alternative: look for content after specific headers
        for elem in soup.select('td.borderClass'):
            text = elem.get_text(separator=' ', strip=True)
            if len(text) > 100:
                return text[:3000]
        
        return ''
    
    def extract_anime_appearances(self, soup):
        """Extract anime the character appears in."""
        animes = []
        
        # Look for anime section
        anime_section = soup.select('table.js-anime-list-table a[href*="/anime/"]')
        for link in anime_section[:10]:  # Limit to 10 animes
            anime_name = link.get_text(strip=True)
            if anime_name and len(anime_name) > 1:
                animes.append(anime_name)
        
        # Alternative selector
        if not animes:
            for link in soup.select('a[href*="/anime/"]'):
                text = link.get_text(strip=True)
                if text and len(text) > 2 and 'anime' not in text.lower():
                    animes.append(text)
                    if len(animes) >= 10:
                        break
        
        return ', '.join(list(set(animes))[:10])
    
    def extract_voice_actors(self, soup):
        """Extract voice actors."""
        vas = []
        
        # Look for voice actor links
        va_links = soup.select('a[href*="/people/"]')
        for link in va_links[:10]:
            name = link.get_text(strip=True)
            if name and len(name) > 2:
                vas.append(name)
        
        return ', '.join(list(set(vas))[:5])
    
    def extract_favorites(self, soup):
        """Extract favorites count."""
        # Look for favorites
        for elem in soup.select('td.borderClass'):
            text = elem.get_text()
            match = re.search(r'Member Favorites[:\s]+([0-9,]+)', text)
            if match:
                return int(match.group(1).replace(',', ''))
        
        # Alternative pattern
        fav_match = re.search(r'Favorites[:\s]+([0-9,]+)', soup.get_text())
        if fav_match:
            return int(fav_match.group(1).replace(',', ''))
        
        return 0
    
    def extract_members(self, soup):
        """Extract member count (people who have this character in favorites)."""
        text = soup.get_text()
        match = re.search(r'Members[:\s]+([0-9,]+)', text)
        if match:
            return int(match.group(1).replace(',', ''))
        return 0
    
    def extract_keywords(self, soup, description):
        """Extract keywords from character tags or generate from description."""
        keywords = []
        
        # Look for tags
        for tag in soup.select('span.tag, a[href*="/tag/"]'):
            kw = tag.get_text(strip=True)
            if kw and len(kw) > 1:
                keywords.append(kw)
        
        # Generate from description if no tags
        if not keywords and description:
            stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                         'of', 'with', 'by', 'from', 'is', 'was', 'are', 'were', 'has', 'have',
                         'this', 'that', 'who', 'which', 'their', 'they', 'she', 'he', 'her', 'his'}
            words = re.findall(r'\b[a-zA-Z]{4,}\b', description.lower())
            from collections import Counter
            word_counts = Counter(w for w in words if w not in stop_words)
            keywords = [word for word, _ in word_counts.most_common(5)]
        
        return ', '.join(keywords[:10])
    
    def scrape_character(self, url):
        """Scrape a single character page."""
        logger.info(f"Scraping: {url}")
        
        html = self.fetch_page(url)
        if not html:
            self.error_count += 1
            return None
        
        soup = BeautifulSoup(html, 'lxml')
        
        # Extract all data
        name = self.extract_character_name(soup)
        image_url = self.extract_image_url(soup)
        description = self.extract_description(soup)
        animes = self.extract_anime_appearances(soup)
        voice_actors = self.extract_voice_actors(soup)
        favorites = self.extract_favorites(soup)
        members = self.extract_members(soup)
        keywords = self.extract_keywords(soup, description)
        
        self.scraped_count += 1
        
        return {
            'url': url,
            'character_name': name,
            'image_url': image_url,
            'description': description,
            'anime_appearances': animes,
            'voice_actors': voice_actors,
            'favorites': favorites,
            'members': members,
            'keywords': keywords
        }
    
    def scrape_urls(self, urls, resume=True):
        """Scrape multiple URLs and save to CSV."""
        results = []
        
        # Resume from existing file if present
        if resume and os.path.exists(self.output_file):
            try:
                existing_df = pd.read_csv(self.output_file)
                scraped_urls = set(existing_df['url'].tolist())
                urls = [u for u in urls if u not in scraped_urls]
                logger.info(f"Resuming: {len(scraped_urls)} already scraped, {len(urls)} remaining")
            except:
                pass
        
        total = len(urls)
        for i, url in enumerate(urls):
            try:
                result = self.scrape_character(url)
                if result:
                    results.append(result)
                    
                    # Save progress every 50 characters
                    if len(results) % 50 == 0:
                        self.save_results(results, append=True)
                        results = []
                        logger.info(f"Progress: {i+1}/{total} ({(i+1)/total*100:.1f}%)")
                
                # Random delay between requests
                delay = random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
                time.sleep(delay)
                
            except Exception as e:
                logger.error(f"Error scraping {url}: {e}")
                self.error_count += 1
        
        # Save remaining results
        if results:
            self.save_results(results, append=True)
        
        logger.info(f"Completed! Scraped: {self.scraped_count}, Errors: {self.error_count}")
    
    def save_results(self, results, append=False):
        """Save results to CSV file."""
        df = pd.DataFrame(results)
        
        if append and os.path.exists(self.output_file):
            df.to_csv(self.output_file, mode='a', header=False, index=False)
        else:
            df.to_csv(self.output_file, index=False)
        
        logger.info(f"Saved {len(results)} results to {self.output_file}")


def get_sample_urls():
    """Return sample MAL character URLs for testing."""
    return [
        'https://myanimelist.net/character/906/Renji_Abarai',
        'https://myanimelist.net/character/17/Naruto_Uzumaki',
        'https://myanimelist.net/character/417/Lelouch_Lamperouge',
    ]


def main():
    parser = argparse.ArgumentParser(description='MyAnimeList Character Scraper')
    parser.add_argument('--file', type=str, default='medium_urls.txt.csv',
                       help='File containing URLs to scrape')
    parser.add_argument('--output', type=str, default='scrapping_results.csv',
                       help='Output CSV file name')
    parser.add_argument('--test', action='store_true',
                       help='Run with sample URLs for testing')
    parser.add_argument('--no-resume', action='store_true',
                       help='Start fresh instead of resuming')
    parser.add_argument('--limit', type=int, default=0,
                       help='Limit number of URLs to scrape (0 = no limit)')
    
    args = parser.parse_args()
    
    scraper = MALScraper(output_file=args.output)
    
    if args.test:
        logger.info("Running in TEST mode with sample URLs")
        urls = get_sample_urls()
    else:
        urls = scraper.load_urls(args.file)
    
    if args.limit > 0:
        urls = urls[:args.limit]
        logger.info(f"Limited to {args.limit} URLs")
    
    if urls:
        scraper.scrape_urls(urls, resume=not args.no_resume)
    else:
        logger.error("No URLs to scrape. Please provide a URLs file or use --test flag.")


if __name__ == '__main__':
    main()
