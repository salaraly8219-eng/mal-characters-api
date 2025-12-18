"""
MyAnimeList Similar Characters API
==================================
Flask API that returns top 10 similar characters based on text/keywords.

Usage:
    # Local development
    python api.py
    
    # Production
    gunicorn api:app
    
Endpoints:
    POST /similar_characters
    Body: {"text": "naruto ninja"} or {"keywords": "anime, shounen"}
    Returns: Top 10 similar characters sorted by favorites
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Global variables
df = None
vectorizer = None
tfidf_matrix = None

CSV_FILE = os.environ.get('CSV_FILE', 'scrapping_results.csv')


def load_data():
    """Load scraped data and build TF-IDF matrix."""
    global df, vectorizer, tfidf_matrix
    
    try:
        if not os.path.exists(CSV_FILE):
            logger.warning(f"CSV file not found: {CSV_FILE}")
            return False
        
        logger.info(f"Loading data from {CSV_FILE}...")
        df = pd.read_csv(CSV_FILE)
        
        # Fill missing values
        df['description'] = df['description'].fillna('')
        df['character_name'] = df['character_name'].fillna('')
        df['keywords'] = df['keywords'].fillna('')
        df['anime_appearances'] = df['anime_appearances'].fillna('')
        df['favorites'] = df['favorites'].fillna(0).astype(int)
        df['url'] = df['url'].fillna('')
        
        # Combine text fields for matching
        df['combined_text'] = (
            df['character_name'] + ' ' + 
            df['description'] + ' ' + 
            df['anime_appearances'] + ' ' + 
            df['keywords']
        )
        
        # Create TF-IDF vectorizer
        logger.info("Building TF-IDF matrix...")
        vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        tfidf_matrix = vectorizer.fit_transform(df['combined_text'])
        
        logger.info(f"Loaded {len(df)} characters")
        return True
        
    except Exception as e:
        logger.error(f"Error loading data: {e}")
        return False


def find_similar_characters(query_text, top_n=10):
    """Find similar characters based on query text."""
    global df, vectorizer, tfidf_matrix
    
    if df is None or vectorizer is None:
        return []
    
    try:
        query_vector = vectorizer.transform([query_text])
        similarities = cosine_similarity(query_vector, tfidf_matrix).flatten()
        
        df_temp = df.copy()
        df_temp['similarity'] = similarities
        
        # Filter by similarity threshold
        df_similar = df_temp[df_temp['similarity'] > 0.01].copy()
        
        if df_similar.empty:
            df_similar = df_temp.nlargest(top_n, 'favorites')
        else:
            # Weight: 70% similarity, 30% favorites
            max_fav = df_similar['favorites'].max() if df_similar['favorites'].max() > 0 else 1
            df_similar['score'] = (
                0.7 * df_similar['similarity'] + 
                0.3 * (df_similar['favorites'] / max_fav)
            )
            df_similar = df_similar.nlargest(top_n, 'score')
        
        results = []
        for _, row in df_similar.iterrows():
            results.append({
                'character_name': row['character_name'],
                'url': row['url'],
                'favorites': int(row['favorites']),
                'anime_appearances': row.get('anime_appearances', ''),
                'image_url': row.get('image_url', ''),
                'similarity_score': round(row.get('similarity', 0), 4)
            })
        
        return results
        
    except Exception as e:
        logger.error(f"Error finding similar characters: {e}")
        return []


@app.route('/')
def home():
    """Home endpoint with API documentation."""
    character_count = len(df) if df is not None else 0
    return jsonify({
        'message': 'MyAnimeList Similar Characters API',
        'endpoints': {
            '/similar_characters': 'POST - Find similar characters',
            '/stats': 'GET - Get dataset statistics',
            '/health': 'GET - Health check'
        },
        'usage': {
            'method': 'POST',
            'url': '/similar_characters',
            'body': '{"text": "your search query"} or {"keywords": "keyword1, keyword2"}',
            'response': 'Top 10 similar characters sorted by relevance and favorites'
        },
        'characters_loaded': character_count
    })


@app.route('/similar_characters', methods=['POST'])
def similar_characters():
    """Find similar characters based on text or keywords."""
    if df is None:
        return jsonify({
            'error': 'No data loaded. Please run the scraper first.',
            'results': []
        }), 503
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'error': 'Please provide JSON body',
                'results': []
            }), 400
        
        query = data.get('text', '') or data.get('keywords', '')
        
        if not query:
            return jsonify({
                'error': 'Please provide "text" or "keywords"',
                'results': []
            }), 400
        
        top_n = min(int(data.get('count', 10)), 50)
        
        logger.info(f"Searching for: {query[:50]}...")
        results = find_similar_characters(query, top_n)
        
        return jsonify({
            'query': query,
            'count': len(results),
            'results': results
        })
        
    except Exception as e:
        logger.error(f"Error: {e}")
        return jsonify({'error': str(e), 'results': []}), 500


@app.route('/stats', methods=['GET'])
def stats():
    """Get dataset statistics."""
    if df is None:
        return jsonify({'error': 'No data loaded'}), 503
    
    return jsonify({
        'total_characters': len(df),
        'total_favorites': int(df['favorites'].sum()),
        'avg_favorites': round(df['favorites'].mean(), 2),
        'max_favorites': int(df['favorites'].max()),
    })


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'data_loaded': df is not None
    })


load_data()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
