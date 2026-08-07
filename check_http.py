import urllib.request

resp = urllib.request.urlopen('http://127.0.0.1:8000/')
print(resp.status)
print(resp.read(200).decode('utf-8', errors='ignore'))
