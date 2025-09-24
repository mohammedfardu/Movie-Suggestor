import os
from dotenv import load_dotenv
import openai
from flask import Flask, jsonify, request
from flask_cors import CORS
import random
import re
import requests
from dotenv import load_dotenv
import os
import datetime

app = Flask(__name__)
CORS(app)

load_dotenv()
TMDB_API_KEY = os.getenv('TMDB_API_KEY')

# BookMyShow link generator
def bookmyshow_link(movie_title):
    name = re.sub(r'\s*\([^)]*\)', '', movie_title).strip()
    url_name = re.sub(r'[^a-zA-Z0-9 ]', '', name).replace(' ', '-').lower()
    return f"https://in.bookmyshow.com/explore/movies-{url_name}"

greetings = [
    "Hi! 👋 How can I help you with movies today?",
    "Hello! Need a movie recommendation?",
    "Hey there! Ask me for Indian, Kannada, or English movie suggestions!",
    "Hi! I can suggest great movies. Just ask!"
]

# TMDb language codes
LANG_CODES = {
    'hindi': 'hi',
    'english': 'en',
    'kannada': 'kn',
    'tamil': 'ta',
    'telugu': 'te',
    'malayalam': 'ml',
}

# Local fallback for Kannada movies
kannada_fallback = [
    "Sapta Sagaradaache Ello (Kannada, 2023)",
    "Kantara (Kannada, 2022)",
    "777 Charlie (Kannada, 2022)",
    "Vikrant Rona (Kannada, 2022)",
    "Head Bush (Kannada, 2022)",
    "Raymo (Kannada, 2022)",
    "Kabzaa (Kannada, 2023)",
    "Hostel Hudugaru Bekagiddare (Kannada, 2023)",
    "Love Mocktail 2 (Kannada, 2022)",
    "Gaalipata 2 (Kannada, 2022)",
    "Monsoon Raaga (Kannada, 2022)",
    "Dharani Mandala Madhyadolage (Kannada, 2022)"
]

# Local fallback for Hindi movies
hindi_fallback = [
    "Jawan (Hindi, 2023)",
    "Pathaan (Hindi, 2023)",
    "Rocky Aur Rani Kii Prem Kahaani (Hindi, 2023)",
    "Gadar 2 (Hindi, 2023)",
    "Bholaa (Hindi, 2023)",
    "Tu Jhoothi Main Makkaar (Hindi, 2023)",
    "Satyaprem Ki Katha (Hindi, 2023)",
    "Shehzada (Hindi, 2023)",
    "Mrs. Chatterjee vs Norway (Hindi, 2023)",
    "Zara Hatke Zara Bachke (Hindi, 2023)",
    "Mission Raniganj (Hindi, 2023)",
    "OMG 2 (Hindi, 2023)"
]

def fetch_tmdb_movies(language_code, count=1):
    import datetime
    url = f"https://api.themoviedb.org/3/discover/movie"
    current_year = datetime.datetime.now().year
    all_filtered = []
    for page in range(1, 4):  # Try first 3 pages
        params = {
            'api_key': TMDB_API_KEY,
            'language': 'en-US',
            'with_original_language': language_code,
            'sort_by': 'release_date.desc',
            'page': page,
            'region': 'IN',
        }
        r = requests.get(url, params=params)
        if r.status_code == 200:
            results = r.json().get('results', [])
            filtered = [m for m in results if m.get('release_date') and m['release_date'][:4].isdigit() and int(m['release_date'][:4]) <= current_year]
            all_filtered.extend(filtered)
        if len(all_filtered) >= count:
            break
    if not all_filtered and language_code != 'en':
        # Fallback to English if nothing found
        return fetch_tmdb_movies('en', count)
    random.shuffle(all_filtered)
    return all_filtered[:count]

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json()
    user_message = data.get('message', '').lower()
    # Detect language
    lang = None
    for key in LANG_CODES:
        if key in user_message:
            lang = LANG_CODES[key]
            break
    # Suggest 10 movies (any language) if user asks for 10 and no language specified
    if ("10" in user_message or "ten" in user_message) and not lang:
        # Try Hindi by default, or you can mix languages
        movies = fetch_tmdb_movies('hi', 10)
        if not movies:
            return jsonify({'response': "Sorry, I couldn't find new movies right now."})
        links = [f"{m['title']} ({m.get('release_date','')[:4]})" for m in movies]
        return jsonify({'response': "Here are 10 new movies you might like:<br>" + "<br>".join(links)})
    # Suggest 10 movies in a language
    if ("10" in user_message or "ten" in user_message) and lang:
        movies = fetch_tmdb_movies(lang, 10)
        # Fallback for Kannada
        if not movies and lang == 'kn':
            selected = random.sample(kannada_fallback, min(10, len(kannada_fallback)))
            links = [f"<a href='{bookmyshow_link(m)}' target='_blank'>{m}</a>" for m in selected] if 'watch' in user_message else selected
            return jsonify({'response': "Here are 10 Kannada movies you might like:<br>" + "<br>".join(links)})
        if not movies:
            return jsonify({'response': f"Sorry, I couldn't find new {key.capitalize()} movies right now."})
        links = [f"<a href='{bookmyshow_link(m['title'])}' target='_blank'>{m['title']} ({m.get('release_date','')[:4]})</a>" if 'watch' in user_message else f"{m['title']} ({m.get('release_date','')[:4]})" for m in movies]
        return jsonify({'response': f"Here are 10 new {key.capitalize()} movies you might like:<br>" + "<br>".join(links)})
    # Suggest 1 movie in a language
    if lang and any(word in user_message for word in ["recommend", "suggest", "movie", "film", "watch"]):
        if lang == 'kn':
            movie = random.choice(kannada_fallback)
            if 'watch' in user_message:
                link = bookmyshow_link(movie)
                return jsonify({'response': f"I recommend you watch: <a href='{link}' target='_blank'>{movie}</a><br>Book tickets on BookMyShow!"})
            else:
                return jsonify({'response': f"I recommend you: {movie}"})
        elif lang == 'hi':
            movies = fetch_tmdb_movies(lang, 1)
            # If TMDb returns no valid Hindi movies, use fallback
            if not movies or not movies[0].get('original_language', '') == 'hi':
                movie = random.choice(hindi_fallback)
                if 'watch' in user_message:
                    link = bookmyshow_link(movie)
                    return jsonify({'response': f"I recommend you watch: <a href='{link}' target='_blank'>{movie}</a><br>Book tickets on BookMyShow!"})
                else:
                    return jsonify({'response': f"I recommend you: {movie}"})
            m = movies[0]
            if 'watch' in user_message:
                link = bookmyshow_link(m['title'])
                return jsonify({'response': f"I recommend you watch: <a href='{link}' target='_blank'>{m['title']} ({m.get('release_date','')[:4]})</a><br>Book tickets on BookMyShow!"})
            else:
                return jsonify({'response': f"I recommend you: {m['title']} ({m.get('release_date','')[:4]})"})
        else:
            movies = fetch_tmdb_movies(lang, 1)
            if not movies:
                return jsonify({'response': f"Sorry, I couldn't find a new {key.capitalize()} movie right now."})
            m = movies[0]
            if 'watch' in user_message:
                link = bookmyshow_link(m['title'])
                return jsonify({'response': f"I recommend you watch: <a href='{link}' target='_blank'>{m['title']} ({m.get('release_date','')[:4]})</a><br>Book tickets on BookMyShow!"})
            else:
                return jsonify({'response': f"I recommend you: {m['title']} ({m.get('release_date','')[:4]})"})
    # General movie recommendation (random language)
    if any(word in user_message for word in ["recommend", "suggest", "movie", "film", "watch"]):
        # Default to Hindi if no language specified
        movies = fetch_tmdb_movies('hi', 1)
        if not movies:
            return jsonify({'response': "Sorry, I couldn't find a new movie right now."})
        m = movies[0]
        if 'watch' in user_message:
            link = bookmyshow_link(m['title'])
            return jsonify({'response': f"I recommend you watch: <a href='{link}' target='_blank'>{m['title']} ({m.get('release_date','')[:4]})</a><br>Book tickets on BookMyShow!"})
        else:
            return jsonify({'response': f"I recommend you: {m['title']} ({m.get('release_date','')[:4]})"})
    # Greetings and small talk
    if any(word in user_message for word in ["hi", "hello", "hey", "hii", "hiii", "how are you", "how r u"]):
        return jsonify({'response': random.choice(greetings)})
    # Fallback: Use OpenAI for general chat
    try:
        openai.api_key = os.getenv('OPENAI_API_KEY')
        if openai.api_key:
            completion = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": "You are a helpful movie chatbot assistant."},
                          {"role": "user", "content": data.get('message', '')}]
            )
            reply = completion.choices[0].message.content
            return jsonify({'response': reply})
        else:
            return jsonify({'response': "I can recommend new Indian, Kannada, and English movies! Just ask for a suggestion or say hi."})
    except Exception as e:
        return jsonify({'response': f"Sorry, I couldn't process your request. {str(e)}"})

if __name__ == '__main__':
    app.run(debug=True)
