import json
import requests
import threading

lock = threading.Lock()
count = {}
lock2 = threading.Lock()
last_id = -1
results = []
def make_request_in_thread(url):
    global last_id
    try:
        with lock2:
            last_id += 1
            id = last_id

        response = requests.post(url, json={
            "request_id": str(id),
            "message": "Hello, World!"
        })
        response.raise_for_status()
        res_dict = response.json() 
        server_id = res_dict.get("server_id", "unknown")  
        results.append(response.json())
        with lock:
            count[server_id] = count.setdefault(server_id, 0) + 1
    except requests.exceptions.RequestException as e:
        print(f"Error in threaded request to {url}: {e}")

threads = []
for i in range(1000):
    thread = threading.Thread(target=make_request_in_thread, args=('http://localhost:8080/',))
    thread.start()
    threads.append(thread)

for t in threads:
    t.join()
#print(json.dumps(results, indent=4))
print(count)