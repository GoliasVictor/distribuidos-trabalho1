import os
import sys
import json
import time
import random
import threading
import queue
import argparse
from datetime import datetime, timezone
from flask import Flask, request, jsonify
import yaml
import simpy

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cpu_monitor import CPUMonitor

app = Flask(__name__)

# Load configuration
with open('config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Global variables
SERVER_ID = int(os.environ.get('SERVER_ID', 1))
CPU_THRESHOLD = int(os.environ.get('CPU_THRESHOLD', config['servers']['cpu_threshold']))
PORT = config['servers']['base_port'] + SERVER_ID - 1
MAX_QUEUE_SIZE = config['servers']['queue_max_size']

# Initialize components
cpu_monitor = CPUMonitor(threshold=CPU_THRESHOLD, 
                         monitoring_interval=config['servers']['monitoring_interval'])
request_queue = queue.Queue(maxsize=MAX_QUEUE_SIZE)
queue_length = 0
queue_lock = threading.Lock()

# Log directories
LOG_DIR_INPUT = config['logging']['directories']['server_input']
LOG_DIR_OUTPUT = config['logging']['directories']['server_output']
os.makedirs(LOG_DIR_INPUT, exist_ok=True)
os.makedirs(LOG_DIR_OUTPUT, exist_ok=True)

def write_log(log_dir, event_data):
    """Write JSON log to file"""
    timestamp = datetime.now(timezone.utc).isoformat()
    log_file = os.path.join(log_dir, f"server_{SERVER_ID}.jsonl")
    
    with open(log_file, 'a') as f:
        json.dump(event_data, f)
        f.write('\n')
        if config['logging']['flush_immediately']:
            f.flush()

def simulate_processing(request_type, request_id):
    """Simulate processing based on request type"""
    req_config = config['traffic']['request_types'].get(request_type, config['traffic']['request_types']['mixed'])
    
    # Get processing time range
    min_time, max_time = req_config['processing_time']
    processing_time = random.uniform(min_time, max_time)
    
    # Simulate CPU usage (this is just for logging, actual CPU usage is real)
    simulated_cpu = random.uniform(req_config['cpu_usage'][0], req_config['cpu_usage'][1])
    
    # Simulate processing with sleep
    time.sleep(processing_time)
    
    return processing_time, simulated_cpu

def process_request_worker():
    """Worker thread to process requests from queue"""
    while True:
        try:
            req_data = request_queue.get(timeout=1)
            if req_data is None:
                break
                
            request_id = req_data.get('request_id')
            request_type = req_data.get('request_type', 'mixed')
            
            # Log request processing start
            with queue_lock:
                current_queue_length = request_queue.qsize()
            
            # Simulate processing
            start_time = time.time()
            processing_time, simulated_cpu = simulate_processing(request_type, request_id)
            
            # Log request completion
            log_data = {
                "request_id": request_id,
                "server_id": SERVER_ID,
                "request_type": request_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "completed",
                "cpu_usage": cpu_monitor.get_cpu_usage(),
                "simulated_cpu": simulated_cpu,
                "queue_length": current_queue_length,
                "processing_time": processing_time
            }
            write_log(LOG_DIR_OUTPUT, log_data)
            
            # Update response timestamps
            req_data['server_response_time'] = datetime.now(timezone.utc).isoformat()
            
        except queue.Empty:
            continue
        except Exception as e:
            print(f"Error processing request: {e}")

@app.route('/', methods=['POST'])
def handle_request():
    """Main endpoint to receive requests"""
    try:
        req_data = request.get_json()
        request_id = req_data.get('request_id', 'unknown')
        request_type = req_data.get('request_type', 'mixed')
        
        # Add server request time
        req_data['server_request_time'] = datetime.now(timezone.utc).isoformat()
        
        # Check CPU threshold
        if not cpu_monitor.can_accept_request():
            # Log rejection
            log_data = {
                "request_id": request_id,
                "server_id": SERVER_ID,
                "request_type": request_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "rejected",
                "cpu_usage": cpu_monitor.get_cpu_usage(),
                "queue_length": request_queue.qsize(),
                "reason": "cpu_overload"
            }
            write_log(LOG_DIR_INPUT, log_data)
            
            return jsonify({
                "error": "Server overloaded",
                "server_id": SERVER_ID,
                "cpu_usage": cpu_monitor.get_cpu_usage()
            }), 503
        
        # Check queue capacity
        try:
            with queue_lock:
                current_queue_length = request_queue.qsize()
                
            if current_queue_length >= MAX_QUEUE_SIZE:
                # Log rejection due to full queue
                log_data = {
                    "request_id": request_id,
                    "server_id": SERVER_ID,
                    "request_type": request_type,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "event": "rejected",
                    "cpu_usage": cpu_monitor.get_cpu_usage(),
                    "queue_length": current_queue_length,
                    "reason": "queue_full"
                }
                write_log(LOG_DIR_INPUT, log_data)
                
                return jsonify({
                    "error": "Queue full",
                    "server_id": SERVER_ID,
                    "queue_length": current_queue_length
                }), 503
            
            # Accept request
            request_queue.put_nowait(req_data)
            
            # Log acceptance
            log_data = {
                "request_id": request_id,
                "server_id": SERVER_ID,
                "request_type": request_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "received",
                "cpu_usage": cpu_monitor.get_cpu_usage(),
                "queue_length": current_queue_length + 1
            }
            write_log(LOG_DIR_INPUT, log_data)
            
            # Process synchronously for simplicity (in production would be async)
            processing_time, simulated_cpu = simulate_processing(request_type, request_id)
            
            # Log completion
            log_data = {
                "request_id": request_id,
                "server_id": SERVER_ID,
                "request_type": request_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "completed",
                "cpu_usage": cpu_monitor.get_cpu_usage(),
                "simulated_cpu": simulated_cpu,
                "queue_length": request_queue.qsize(),
                "processing_time": processing_time
            }
            write_log(LOG_DIR_OUTPUT, log_data)
            
            # Return response with all timestamps
            req_data['server_response_time'] = datetime.now(timezone.utc).isoformat()
            req_data['server_id'] = SERVER_ID
            req_data['processing_time'] = processing_time
            
            return jsonify(req_data), 200
            
        except queue.Full:
            # Log rejection due to full queue
            log_data = {
                "request_id": request_id,
                "server_id": SERVER_ID,
                "request_type": request_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "rejected",
                "cpu_usage": cpu_monitor.get_cpu_usage(),
                "queue_length": MAX_QUEUE_SIZE,
                "reason": "queue_full"
            }
            write_log(LOG_DIR_INPUT, log_data)
            
            return jsonify({
                "error": "Queue full",
                "server_id": SERVER_ID,
                "queue_length": MAX_QUEUE_SIZE
            }), 503
            
    except Exception as e:
        print(f"Error handling request: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy" if cpu_monitor.can_accept_request() else "overloaded",
        "server_id": SERVER_ID,
        "cpu_usage": cpu_monitor.get_cpu_usage(),
        "queue_length": request_queue.qsize(),
        "cpu_threshold": CPU_THRESHOLD
    })

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Server with CPU monitoring')
    parser.add_argument('--port', type=int, default=PORT, help='Port to run server on')
    parser.add_argument('--server-id', type=int, default=SERVER_ID, help='Server ID')
    args = parser.parse_args()
    
    SERVER_ID = args.server_id
    PORT = args.port
    
    print(f"Starting Server {SERVER_ID} on port {PORT}")
    print(f"CPU Threshold: {CPU_THRESHOLD}%")
    print(f"Max Queue Size: {MAX_QUEUE_SIZE}")
    
    # Start worker thread (optional for async processing)
    # worker = threading.Thread(target=process_request_worker, daemon=True)
    # worker.start()
    
    app.run(host='0.0.0.0', port=PORT, debug=False)