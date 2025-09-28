import psutil
import threading
import time

class CPUMonitor:
    def __init__(self, threshold=85, monitoring_interval=1):
        self.threshold = threshold
        self.monitoring_interval = monitoring_interval
        self.current_usage = 0
        self.is_overloaded = False
        self.monitoring = True
        self._start_monitoring()
    
    def _start_monitoring(self):
        def monitor():
            while self.monitoring:
                self.current_usage = psutil.cpu_percent(interval=self.monitoring_interval)
                self.is_overloaded = self.current_usage >= self.threshold
                if self.is_overloaded:
                    print(f"WARNING: CPU usage at {self.current_usage:.1f}% - Server overloaded!")
        
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
    
    def can_accept_request(self):
        return not self.is_overloaded
    
    def get_cpu_usage(self):
        return self.current_usage
    
    def stop_monitoring(self):
        self.monitoring = False