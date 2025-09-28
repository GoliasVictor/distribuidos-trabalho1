import os
import sys
import json
import time
import uuid
import random
import argparse
import threading
from datetime import datetime, timezone
import simpy
import requests
import yaml
import numpy as np

# Load configuration
with open('config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Global variables
# Check if running in Docker (environment variable or hostname check)
balancer_host = os.environ.get('BALANCER_HOST', config['balancer']['host'])
BALANCER_URL = f"http://{balancer_host}:{config['balancer']['port']}/"
LOG_DIR_INPUT = config['logging']['directories']['client_input']
LOG_DIR_OUTPUT = config['logging']['directories']['client_output']

# Create log directories
os.makedirs(LOG_DIR_INPUT, exist_ok=True)
os.makedirs(LOG_DIR_OUTPUT, exist_ok=True)



class RequestGenerator:
    def __init__(self, env, arrival_rate, duration, load_level='medium'):
        self.env = env
        self.arrival_rate = arrival_rate
        self.duration = duration
        self.load_level = load_level
        self.request_count = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.total_latency = 0
        self.lock = threading.Lock()
        
        # Adjust arrival rate based on load level
        if load_level == 'low':
            self.arrival_rate *= 0.5
        elif load_level == 'high':
            self.arrival_rate *= 2.0
        
        # Request type probabilities
        self.request_types = []
        self.request_probs = []
        for req_type, params in config['traffic']['request_types'].items():
            self.request_types.append(req_type)
            self.request_probs.append(params['probability'])
    
    def select_request_type(self):
        """Select request type based on configured probabilities"""
        return np.random.choice(self.request_types, p=self.request_probs)
    
    def write_log(self, log_dir, event_data):
        """Write JSON log to file"""
        log_file = os.path.join(log_dir, f"client.jsonl")
        
        with open(log_file, 'a') as f:
            json.dump(event_data, f)
            f.write('\n')
            if config['logging']['flush_immediately']:
                f.flush()
    
    def send_request(self, request_id, request_type):
        """Send a single request to the balancer"""
        try:
            # Prepare request data
            req_data = {
                "request_id": request_id,
                "message": f"Request {request_id}",
                "request_type": request_type,
                "client_timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            # Log request sent
            log_data = {
                "request_id": request_id,
                "request_type": request_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "request_sent",
                "destination": "balancer"
            }
            self.write_log(LOG_DIR_INPUT, log_data)
            
            # Send request
            start_time = time.time()
            response = requests.post(BALANCER_URL, json=req_data, timeout=30)
            end_time = time.time()
            latency = end_time - start_time
            
            if response.status_code == 200:
                resp_data = response.json()
                
                # Log successful response
                log_data = {
                    "request_id": request_id,
                    "request_type": request_type,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "event": "response_received",
                    "status_code": response.status_code,
                    "server_id": resp_data.get('server_id'),
                    "latency": latency,
                    "lb_request_time": resp_data.get('lb_request_time'),
                    "lb_response_time": resp_data.get('lb_response_time'),
                    "server_request_time": resp_data.get('server_request_time'),
                    "server_response_time": resp_data.get('server_response_time')
                }
                self.write_log(LOG_DIR_OUTPUT, log_data)
                
                with self.lock:
                    self.successful_requests += 1
                    self.total_latency += latency
                    
            else:
                # Log failed response
                log_data = {
                    "request_id": request_id,
                    "request_type": request_type,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "event": "response_failed",
                    "status_code": response.status_code,
                    "latency": latency,
                    "error": response.text
                }
                self.write_log(LOG_DIR_OUTPUT, log_data)
                
                with self.lock:
                    self.failed_requests += 1
                    
        except requests.exceptions.RequestException as e:
            # Log request error
            log_data = {
                "request_id": request_id,
                "request_type": request_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "request_error",
                "error": str(e)
            }
            self.write_log(LOG_DIR_OUTPUT, log_data)
            
            with self.lock:
                self.failed_requests += 1
    
    def generate_requests(self):
        """Generate requests following Poisson distribution with occasional bursts"""
        while self.env.now < self.duration:
            # Determine if this is a burst
            if random.random() < config['traffic']['burst_probability']:
                # Generate burst
                burst_size = config['traffic']['burst_size']
                print(f"[{self.env.now:.2f}] Generating burst of {burst_size} requests")
                
                threads = []
                for _ in range(burst_size):
                    self.request_count += 1
                    request_id = str(uuid.uuid4())
                    request_type = self.select_request_type()
                    
                    # Send request in thread for parallelism
                    thread = threading.Thread(
                        target=self.send_request,
                        args=(request_id, request_type)
                    )
                    thread.start()
                    threads.append(thread)
                
                # Wait for burst to complete
                for thread in threads:
                    thread.join()
                    
            else:
                # Generate single request
                self.request_count += 1
                request_id = str(uuid.uuid4())
                request_type = self.select_request_type()
                
                # Send request in thread
                thread = threading.Thread(
                    target=self.send_request,
                    args=(request_id, request_type)
                )
                thread.start()
            
            # Wait for next request (exponential distribution for Poisson process)
            inter_arrival_time = random.expovariate(self.arrival_rate)
            yield self.env.timeout(inter_arrival_time)
    
    def print_statistics(self):
        """Print final statistics"""
        print("\n" + "="*50)
        print("SIMULATION STATISTICS")
        print("="*50)
        print(f"Total Requests: {self.request_count}")
        print(f"Successful: {self.successful_requests}")
        print(f"Failed: {self.failed_requests}")
        if self.successful_requests > 0:
            avg_latency = self.total_latency / self.successful_requests
            print(f"Average Latency: {avg_latency:.3f} seconds")
            throughput = self.successful_requests / self.duration
            print(f"Throughput: {throughput:.2f} requests/second")
        print(f"Success Rate: {(self.successful_requests/max(1, self.request_count))*100:.1f}%")
        print("="*50)

def run_simulation(arrival_rate, duration, load_level, seed=None):
    """Run the simulation"""
    if seed:
        random.seed(seed)
        np.random.seed(seed)
    
    print(f"Starting simulation:")
    print(f"  - Load Level: {load_level}")
    print(f"  - Arrival Rate: {arrival_rate} req/s")
    print(f"  - Duration: {duration} seconds")
    print(f"  - Balancer URL: {BALANCER_URL}")
    print()
    
    # Create SimPy environment
    env = simpy.Environment()
    
    # Create request generator
    generator = RequestGenerator(env, arrival_rate, duration, load_level)
    
    # Start the generator process
    env.process(generator.generate_requests())
    
    # Run the simulation
    env.run(until=duration)
    
    # Wait a bit for final requests to complete
    time.sleep(2)
    
    # Print statistics
    generator.print_statistics()
    
    return generator

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Client load generator')
    parser.add_argument('--load', choices=['low', 'medium', 'high'], 
                       default='medium', help='Load level')
    parser.add_argument('--duration', type=int, 
                       default=config['simulation']['duration'], 
                       help='Simulation duration in seconds')
    parser.add_argument('--rate', type=float, 
                       default=config['traffic']['arrival_rate'],
                       help='Base arrival rate (requests per second)')
    parser.add_argument('--seed', type=int, 
                       default=config['simulation']['seed'],
                       help='Random seed for reproducibility')
    
    args = parser.parse_args()
    
    # Add a check before running the simulation
    if wait_for_balancer(BALANCER_URL):
        run_simulation(
            arrival_rate=args.rate,
            duration=args.duration,
            load_level=args.load,
            seed=args.seed
        )
    else:
        print("Could not connect to the balancer. Exiting.")
        sys.exit(1)