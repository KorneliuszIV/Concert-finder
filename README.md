# Concert Finder

Concert Finder is a Streamlit web application that scrapes concert listings for selected cities and cross-references them with your saved Spotify artists to help you find shows you'll love[cite: 1]. The app uses Selenium to scrape events and PyDeck to map the venues[cite: 1].

## Prerequisites & API Keys

Before running the application, you must configure your API keys. The app attempts to retrieve these credentials using Streamlit's `st.secrets` first, falling back to standard environment variables via `os.getenv 

There is already a .env.example created. Inside this file put your api keys

*   `SPOTIPY_CLIENT_ID`: Your Spotify Developer application client ID.
*   `SPOTIPY_CLIENT_SECRET`: Your Spotify Developer application client secret.
*   `SPOTIPY_REDIRECT_URI`: The redirect URI configured in your Spotify Developer dashboard.
*   `MAPBOX_ACCESS_TOKEN`: A Mapbox token required to render the interactive PyDeck map of concert locations.

## Spotify Redirect URL Logic

The application requires authorization to read your Spotify library using the `user-library-read` scope. Getting the redirect logic to work correctly requires a few specific steps:

1. Log into the Spotify Developer Dashboard and select or create your app.
2. In the app settings, add a Redirect URI (e.g., `http://localhost:8501`).
3. Set your `SPOTIPY_REDIRECT_URI` environment variable to match this string exactly.
4. **First-time Authentication:** When you click the "Download Spotify Artists" button in the app UI[cite: 1], Spotipy initializes the OAuth flow with `show_dialog=True`. Because Spotipy typically expects console input during its first run, it will print a Spotify authorization URL to your terminal. 
5. You must open that URL in your browser, agree to the permissions, and then copy the final URL you are redirected to.
6. Paste that redirected URL back into the terminal[cite: 1]. 
7. Upon success, the app caches a `token.txt` file containing your access and refresh tokens so you do not have to authenticate again[cite: 1, 5].

## Installation with Docker

The project provides a `Dockerfile` that builds a Python 3.11 environment and installs necessary system dependencies, including Chromium and ChromeDriver for the Selenium web scraper.

1. **Configure Environment:** Ensure you rename the .env.exmaple to `.env` file containing your API keys and that it's placed in the project root.
2. **Build and Run:** Use Docker Compose to build the `scraper` service. Note that because the process requires terminal interaction for Spotify OAuth, you should run it interactively the first time:
   ```bash
   docker-compose up --build
   ```