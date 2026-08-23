import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.chrome.service import Service
import time
import json
from pprint import pprint
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests
import streamlit as st
import numpy as np
import pandas as pd
import pydeck as pdk

FILENAME="bands"



def get_concerts(pages_to_scroll:int, file_name:str, url:str):
    print("GETTING CONCERTS")
    #   UNCOMMENT FOR DOCKER   
    # service = Service(executable_path="/usr/bin/chromedriver")
    # service = Service(executable_path="/home/soup/.cache/selenium/chromedriver/linux64/150.0.7871.124/chromedriver")  
    options = webdriver.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--headless=new") 
    options.add_argument("--remote-debugging-pipe")
    options.add_argument("--window-size=1920,1080")


    # Letting Selenium automatically resolve and launch the correct driver binary
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)
    try:
        # Main part
        driver.get(url)
        time.sleep(1)
        try:
            cookies_button = driver.find_element(By.ID, value="onetrust-reject-all-handler")
            cookies_button.click()
            print("Cookies rejected")
        except NoSuchElementException:
            pass 

        time.sleep(1)

        dates_artists = {}

        for i in range(pages_to_scroll):
            events = driver.find_elements(By.CSS_SELECTOR, value=".event-listings-element")
            
            for event in events:
                date = event.get_attribute('title')
                try:
                    artist = (event.find_element(By.CSS_SELECTOR, value="p.artists")).text
                    location = event.find_element(By.CSS_SELECTOR, value="p.location").text
                    event_details = [date, location]

                    if artist in dates_artists:
                        dates_artists[artist].append(event_details)
                    else:
                        dates_artists[artist] = [event_details]
                    
                except NoSuchElementException:
                    print("Error no such element")

            next_page_button = driver.find_element(By.CSS_SELECTOR, value=".next_page")
            next_page_button.click()
            print("Next page...")
            time.sleep(1)

        d = [{
            'band': key,
            "events": value,
        } for key, value in dates_artists.items()]
        
        # converting to json
        j = json.dumps(d, indent=4)
        with open(file_name+".json", 'w') as file:
            file.write(j)
        print("JSON dumped")
    finally:
        driver.quit()

def get_saved_artists():
    client_id = st.secrets.get("SPOTIPY_CLIENT_ID", os.getenv("SPOTIPY_CLIENT_ID"))
    client_secret = st.secrets.get("SPOTIPY_CLIENT_SECRET", os.getenv("SPOTIPY_CLIENT_SECRET"))
    call_bak_uri = st.secrets.get("SPOTIPY_REDIRECT_URI", os.getenv("SPOTIPY_REDIRECT_URI", "https://example.org"))
    scope = "user-library-read"
    print("-"*20)
    print(client_id)
    print(client_secret)
    sp = spotipy.Spotify(
        auth_manager=SpotifyOAuth(client_id=client_id,
                                            scope=scope,
                                            redirect_uri=call_bak_uri,
                                            client_secret=client_secret,
                                            cache_path="token.txt",
                                            show_dialog=True,
                                            username="Suspicious_soup",))

    # variables
    spotify_artists = set()
    offset = 0
    limit = 50

    # creating the list
    while True: 
        results = sp.current_user_saved_tracks(limit=50, offset=offset)
        if not results["items"]:
            break
        
        for track in results["items"]:
            for artist in track["track"]['album']['artists']:
                spotify_artists.add(artist['name'])
        print(f"next spotify page... offset:{offset}")
        offset += limit

        with open("spotify_artist.txt", "w") as file:
            for artist in spotify_artists:
                file.write(f"{artist}\n")

@st.cache_data(show_spinner=False)
def geocode_place(query):
    """Convert place name to (lat, lon) using OpenStreetMap."""
    if not query:
        return None
        
    # Clean the query (keep your existing logic!)
    parts = [p.strip() for p in query.split(",")]
    if len(parts) > 3:
        query = ", ".join(parts[1:])
        
    # Use Nominatim instead of Mapbox
    url = "https://nominatim.openstreetmap.org/search"
    
    # Nominatim takes the raw query and handles encoding automatically
    params = {
        "q": query,
        "format": "json",
        "limit": 1
    }
    
    # Nominatim requires a User-Agent header so they know who is using the free API
    headers = {
        "User-Agent": "ConcertFinderApp/1.0" 
    }
    
    try:
        response = requests.get(url, params=params, headers=headers).json()
        
        # Nominatim returns a list of dictionaries directly
        if response:
            # OSM returns coordinates as strings, so we must cast them to floats
            lat = float(response[0]["lat"])
            lon = float(response[0]["lon"])
            return lat, lon
            
    except Exception as e:
        print(f"Geocoding error for '{query}': {e}")
        
    return None

def list_the_finds(file_name):
    results = []
    # compiled bands
    with open(file_name+".json", "r") as json_file:
        data_json = json.load(json_file)
    # saved artists
    with open("spotify_artist.txt", "r") as txt_file:
        artist_data = txt_file.readlines()
        
    for show in data_json:
        show_to_compare = show["band"]
        for artist in artist_data:
            if artist.strip() == show_to_compare:
                match = [artist.strip(), show["events"]]
                results.append(match)
                # turn the names into geolocations, add them to the final_results list
                

    # removes the duplicates
    final_results = {
    }
    for result in results:
        final_results[result[0]] = result[1]
    for band, event in final_results.items():
        for n, place in enumerate(event):
            print(f"PLACE: {place[1]}")
            # coors as a tuple of lon, lat    
            coors = geocode_place(place[1])
            final_results[band][n].append(coors)
    pprint(final_results)
    return final_results
                

user_city = None
city_link = None
st.title("Concerts finder")
st.write("Choose between following cities")
data_cities_json = None

with open("band-links.json") as jsonfile:
    data_cities_json = json.load(jsonfile)
    user_city = st.selectbox("City", options=data_cities_json)
    print(user_city)
    if user_city:
        city_link = data_cities_json[user_city]
        print(city_link)
num_pages= st.number_input("Insert a number of pages to scrape")

if os.path.isfile("spotify_artist.txt"):
    artist_num = sum(1 for _ in open("spotify_artist.txt"))
    st.write(f"{artist_num} Spotify artists data downloaded")
    spotify_button = st.button("Redownload Spotify Artists", type="secondary")
else:
    spotify_button = st.button("Download Spotify Artists", type="secondary")

if spotify_button:
    with st.spinner("Downloading liked songs from Spotify..."):
        get_saved_artists()
        st.success("Spotify artists downloaded successfully")

scrape_button = st.button("Search concerts", type="primary")

if scrape_button:
    if city_link:
        with st.spinner(f"Scraping concerts in {user_city} and cross-referencing artists..."):
            get_concerts(int(num_pages), FILENAME, city_link) 
            results = list_the_finds(FILENAME)
        # write results
        if len(results) >0:
            st.success(str(len(results))+ " concerts foound!")
            flattened_data = []

            # Exctrarting the data from the dictionary to df
            for band, events in results.items():
                for event in events:
                    if len(event) == 3 and event[2] is not None:
                        date = event[0]
                        location = event[1]
                        coords = event[2]
                        
                        flattened_data.append({
                            "Band": band,
                            "Date": date,
                            "Location": location,
                            "lat": coords[0], 
                            "lon": coords[1]  
                        })

            
            df = pd.DataFrame(flattened_data)            
            # Plotting the data
            if not df.empty:
                st.write("### Concert Locations")
                
                # 1. Define the scatterplot layer
                layer = pdk.Layer(
                    "ScatterplotLayer",
                    data=df,
                    get_position=["lon", "lat"],
                    get_radius=200, # Radius of the dot in meters
                    get_fill_color=[255, 75, 75, 200], # RGB color with alpha (transparency)
                    get_line_color=[0, 0, 0, 255],
                    pickable=True, 
                    auto_highlight=True # Makes the dot glow when hovered
                )

                # 2. Set the initial camera view 
                # (We calculate the mean lat/lon to automatically center the map on your data)
                view_state = pdk.ViewState(
                    latitude=df["lat"].mean(),
                    longitude=df["lon"].mean(),
                    zoom=10,
                    pitch=0,
                )
                
                # 3. Create the deck and define the custom tooltip using HTML
                deck = pdk.Deck(
                    layers=[layer],
                    initial_view_state=view_state,
                    map_style="mapbox://styles/mapbox/light-v9",
                    api_keys={"mapbox": st.secrets.get("MAPBOX_ACCESS_TOKEN")},
                    tooltip={
                        "html": "<b>Band:</b> {Band} <br/> <b>Date:</b> {Date} <br/> <b>Venue:</b> {Location}",
                        "style": {
                            "backgroundColor": "black",
                            "color": "white",
                            "padding": "10px",
                            "borderRadius": "5px"
                        }
                    }
                )
                
                # 4. Render it in Streamlit
                st.pydeck_chart(deck)
            else:
                st.warning("No coordinates found to map.")
    else:
        st.warning("Please select a valid city from the menu before searching!")




