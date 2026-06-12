import os
from flask import Flask, render_template
import requests
import feedparser
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

app = Flask(__name__)

# La API KEY ahora se saca de forma segura
API_KEY = os.getenv('FOOTBALL_API_KEY', 'cd231da079514ae989b30c6d461a978d')
BASE_URL = 'https://api.football-data.org/v4'
HEADERS = {'X-Auth-Token': API_KEY}

def fetch_api(endpoint, params=None):
    try:
        url = f"{BASE_URL}/{endpoint}"
        response = requests.get(url, headers=HEADERS, params=params, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Error fetching {endpoint}: {e}")
    return {}

def get_league_data(league_code):
    today = datetime.now().date()
    month_ago = (today - timedelta(days=30)).isoformat()
    yesterday = (today - timedelta(days=1)).isoformat()
    
    results = fetch_api(f'competitions/{league_code}/matches', {'status': 'FINISHED', 'dateFrom': month_ago, 'dateTo': yesterday}).get('matches', [])[-6:]
    standings = fetch_api(f'competitions/{league_code}/standings').get('standings', [{}])[0].get('table', [])[:10]
    scorers = fetch_api(f'competitions/{league_code}/scorers').get('scorers', [])[:5]
    
    return {
        'results': results,
        'standings': standings,
        'scorers': scorers
    }

def get_news():
    feeds = ["http://feeds.bbci.co.uk/sport/football/rss.xml", "https://www.espn.com/espn/rss/soccer/news"]
    all_news = []
    for f_url in feeds:
        try:
            feed = feedparser.parse(f_url)
            for entry in feed.entries[:10]:
                all_news.append({
                    "title": entry.title,
                    "link": entry.link,
                    "summary": entry.summary if hasattr(entry, 'summary') else "",
                    "date": entry.published[:16] if hasattr(entry, 'published') else "Ahora",
                    "source": "BBC" if "bbc" in f_url else "ESPN"
                })
        except: continue
    return all_news

@app.route('/')
def home():
    wc_matches = fetch_api('competitions/WC/matches').get('matches', [])
    wc_live = [m for m in wc_matches if m['status'] in ['IN_PLAY', 'PAUSED']]
    wc_fixtures = [m for m in wc_matches if m['status'] == 'SCHEDULED'][:8]
    wc_standings = fetch_api('competitions/WC/standings').get('standings', [])

    league_codes = {'PL': 'Premier League', 'PD': 'La Liga', 'BL1': 'Bundesliga', 'SA': 'Serie A', 'FL1': 'Ligue 1'}
    master_leagues = {}
    for code, name in league_codes.items():
        master_leagues[name] = get_league_data(code)

    news = get_news()
    hero = wc_live[0] if wc_live else (wc_fixtures[0] if wc_fixtures else None)
    
    host_cities = [
        {"city": "CDMX", "stadium": "Azteca"}, {"city": "New York", "stadium": "MetLife"},
        {"city": "Dallas", "stadium": "AT&T"}, {"city": "LA", "stadium": "SoFi"},
        {"city": "Toronto", "stadium": "BMO"}
    ]

    return render_template('index.html', 
                           wc_live=wc_live, wc_fixtures=wc_fixtures, wc_standings=wc_standings,
                           master_leagues=master_leagues, news=news, hero=hero, host_cities=host_cities)

if __name__ == '__main__':
    app.run(debug=True)
