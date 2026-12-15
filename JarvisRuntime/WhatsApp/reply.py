"""Ask the running assistant for a private, read-only WhatsApp preview."""
import http.client
import json
from pathlib import Path

import inbox


def answer(text):
    if not text:
        return 'Hello, Sir. Jarvis is ready.'
    path = Path.home()/'.openjarvis'/'interface.dpapi'
    endpoint = json.loads(inbox.protect(path.read_bytes(), True))
    port = endpoint['port']
    connection = http.client.HTTPConnection('127.0.0.1',port,timeout=160)
    try:
        connection.request('POST','/api',json.dumps(dict(action='selfchat',text=text)),{
            'Origin':'http://127.0.0.1:'+str(port), 'Content-Type':'application/json',
            'Authorization':'Bearer '+endpoint['token']})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError('Jarvis unavailable')
        result = json.loads(response.read())['text'].strip()
        if not result:
            raise ValueError('No reply')
        return result[:1500]
    finally:
        connection.close()
