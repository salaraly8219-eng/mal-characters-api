// ===== Configuration =====
// UPDATE THIS URL after deploying your API on Render!
const API_URL = 'https://mal-characters-api.onrender.com/similar_characters';

// ===== DOM Elements =====
const searchInput = document.getElementById('searchInput');
const searchBtn = document.getElementById('searchBtn');
const resultsGrid = document.getElementById('resultsGrid');
const loader = document.getElementById('loader');
const errorDiv = document.getElementById('error');
const hintTags = document.querySelectorAll('.hint-tag');

// ===== Search Function =====
async function searchCharacters(query) {
    if (!query.trim()) return;

    // Show loader, hide results and error
    loader.classList.remove('hidden');
    resultsGrid.innerHTML = '';
    errorDiv.classList.add('hidden');

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text: query }),
        });

        if (!response.ok) {
            throw new Error(`API Error: ${response.status}`);
        }

        const data = await response.json();
        displayResults(data.results);
    } catch (error) {
        console.error('Search failed:', error);
        showError('Failed to connect to the API. Make sure the API is deployed and running on Render.');
    } finally {
        loader.classList.add('hidden');
    }
}

// ===== Display Results =====
function displayResults(results) {
    if (!results || results.length === 0) {
        showError('No characters found. Try a different search term.');
        return;
    }

    resultsGrid.innerHTML = results.map((char, index) => `
        <div class="character-card" style="animation-delay: ${index * 0.1}s">
            <div class="card-rank">${index + 1}</div>
            <h3 class="card-name">${escapeHtml(char.character_name)}</h3>
            <div class="card-favorites">
                <span>❤️</span>
                <span>${formatNumber(char.favorites)} favorites</span>
            </div>
            <a href="${char.url}" target="_blank" rel="noopener" class="card-link">
                View on MAL →
            </a>
        </div>
    `).join('');
}

// ===== Show Error =====
function showError(message) {
    errorDiv.textContent = message;
    errorDiv.classList.remove('hidden');
}

// ===== Utility Functions =====
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatNumber(num) {
    if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'k';
    }
    return num.toString();
}

// ===== Event Listeners =====
searchBtn.addEventListener('click', () => {
    searchCharacters(searchInput.value);
});

searchInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        searchCharacters(searchInput.value);
    }
});

hintTags.forEach(tag => {
    tag.addEventListener('click', () => {
        const query = tag.dataset.query;
        searchInput.value = query;
        searchCharacters(query);
    });
});

// ===== Initial Focus =====
searchInput.focus();
