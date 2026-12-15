from datetime import datetime, timedelta
from collections import Counter
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

NIGHT = re.compile(r"\b(?:tonight|overnight|(?:(?:today|tomorrow)(?:['’]s)?\s+)?night(?:time)?)\b", re.I)

def night_forecast(q, lat, lon, place):
    tomorrow = bool(re.search(r"\btomorrow\b", q, re.I))
    data = fetch('https://api.open-meteo.com/v1/forecast',
                 latitude=round(lat,2), longitude=round(lon,2), timezone='auto',
                 forecast_days=3 if tomorrow else 2, current='temperature_2m',
                 hourly='temperature_2m,weather_code,precipitation_probability')
    now = datetime.fromisoformat(data['current']['time'])
    start = now.replace(hour=18, minute=0, second=0, microsecond=0) + timedelta(days=int(tomorrow))
    end = start + timedelta(hours=12)
    hourly = data['hourly']
    rows = [i for i, stamp in enumerate(hourly['time'])
            if max(start,now.replace(minute=0,second=0,microsecond=0)) <= datetime.fromisoformat(stamp) < end]
    temps = [hourly['temperature_2m'][i] for i in rows if hourly['temperature_2m'][i] is not None]
    probs = [hourly['precipitation_probability'][i] for i in rows if hourly['precipitation_probability'][i] is not None]
    if not temps:
        return 'The overnight temperature forecast is unavailable.'
    conditions = Counter(condition_name(hourly['weather_code'][i]) for i in rows)
    conditions.pop('',None)
    period = 'Tomorrow night' if tomorrow else 'Tonight'
    first = '6 PM' if now < start else 'now'
    description = ('mostly '+conditions.most_common(1)[0][0]+', ') if conditions else ''
    answer = f'{period} at {place}, from {first} to 6 AM, expect {description}{round(min(temps))} to {round(max(temps))} degrees Celsius.'
    if probs:
        answer += f' The highest hourly chance of precipitation is {max(probs)} percent.'
    return answer

def coordinates(q):
    if NIGHT.search(q):
        q = re.sub(r"\b(?:at|for|in|during)?\s*(?:the )?(?:(?:today|tomorrow)(?:['’]s)?\s+)?(?:tonight|overnight|night(?:time)?)\b", ' ', q, flags=re.I).strip()
    city = re.search(r'\b(?:in|for)\s+(.+?)(?:\s+(?:today|tomorrow|right now))?[?.!]*$', q, re.I)
    if city and city[1].lower().strip() not in {'my area','my city','my location','today','tomorrow','here','me','my current location'}:
        places = fetch('https://geocoding-api.open-meteo.com/v1/search', name=city[1], count=1).get('results',[])
        if not places:
            raise ValueError('I could not find that city. Please include the city and country.')
        place=places[0]
        return place['latitude'],place['longitude'],place['name']+', '+place.get('country_code','')
    consent=Path.home()/'.openjarvis'/'weather-location-consent.txt'
    if not consent.exists() or consent.read_text().strip()!='open-meteo-ipinfo-v1':
        raise ValueError('To use your location, say Enable local weather. You can also ask for the weather in a named city.')
    try:
        p=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(Path(__file__).with_name('LocateWeather.ps1'))],capture_output=True,timeout=12,check=True)
        pos=json.loads(p.stdout)
        return pos['latitude'],pos['longitude'],'your Windows location'
    except (subprocess.SubprocessError,ValueError,KeyError):
        try:
            place=fetch('https://ipinfo.io/json')
            lat,lon=map(float,place['loc'].split(','))
            return lat,lon,place['city']+' (approximate network location)'
        except (requests.RequestException,KeyError,ValueError):
            raise ValueError('I could not locate this PC. Ask for weather in your city by name.')
def fetch(url,**params):
    res=requests.get(url,params=params,timeout=10)
    res.raise_for_status()
    return res.json()
def condition_name(code):
    return next((label for values,label in [([0],'clear'),([1,2],'partly cloudy'),([3],'overcast'),([45,48],'foggy'),([51,53,55,56,57],'drizzling'),([61,63,65,66,67,80,81,82],'rainy'),([71,73,75,77,85,86],'snowy'),([95,96,99],'stormy')] if code in values),'')

def weather(q):
    lat,lon,place=coordinates(q)
    if not (-90<=lat<=90 and -180<=lon<=180):raise ValueError('Location unavailable.')
    if NIGHT.search(q):return night_forecast(q,lat,lon,place)
    data=fetch('https://api.open-meteo.com/v1/forecast',latitude=round(lat,2),longitude=round(lon,2),timezone='auto',forecast_days=2,current='temperature_2m,weather_code',daily='temperature_2m_max,temperature_2m_min,precipitation_probability_max')
    tomorrow='tomorrow' in q.lower()
    i=int(tomorrow)
    day=data['daily']
    code=data['current']['weather_code']
    condition=condition_name(code)
    first=('Tomorrow in '+place if tomorrow else 'For '+place+', it is currently '+str(round(data['current']['temperature_2m']))+' degrees Celsius'+(' and '+condition if condition else ''))
    return first+'. The forecast high is '+str(round(day['temperature_2m_max'][i]))+' and the low is '+str(round(day['temperature_2m_min'][i]))+' degrees Celsius. Chance of precipitation: '+str(day['precipitation_probability_max'][i])+' percent.'
if __name__=='__main__':
    try:answer=weather(sys.stdin.readline().strip())
    except requests.RequestException:answer='The weather service is unavailable. Please try again shortly.'
    except (KeyError,IndexError,TypeError):answer='The weather service returned an incomplete forecast.'
    except ValueError as error:answer=str(error)
    print(json.dumps({'answer':answer}))
