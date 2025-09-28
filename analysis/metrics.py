import os
import json
import argparse
import pandas as pd
import numpy as np
from datetime import datetime
import matplotlib.pyplot as plt
import seaborn as sns

def load_jsonl(filepath):
    """Load JSON Lines file into list of dicts"""
    data = []
    if os.path.exists(filepath):
        with open(filepath, 'r') as f:
            for line in f:
                try:
                    data.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return data

def parse_timestamp(ts_str):
    """Parse ISO format timestamp"""
    if ts_str:
        return datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
    return None

def analyze_client_logs(log_dir):
    """Analyze client logs for request/response metrics"""
    # Load client logs
    client_input = load_jsonl(os.path.join(log_dir, 'client_input', 'client.jsonl'))
    client_output = load_jsonl(os.path.join(log_dir, 'client_output', 'client.jsonl'))
    
    # Convert to DataFrames
    df_sent = pd.DataFrame(client_input)
    df_received = pd.DataFrame(client_output)
    
    # Calculate metrics
    total_sent = len(df_sent)
    successful = len(df_received[df_received['event'] == 'response_received']) if 'event' in df_received.columns else 0
    failed = len(df_received[df_received['event'].isin(['response_failed', 'request_error'])]) if 'event' in df_received.columns else 0
    
    # Calculate latencies for successful requests
    latencies = []
    if 'latency' in df_received.columns:
        successful_responses = df_received[df_received['event'] == 'response_received']
        latencies = successful_responses['latency'].dropna().tolist()
    
    # Request type distribution
    request_types = {}
    if 'request_type' in df_sent.columns:
        request_types = df_sent['request_type'].value_counts().to_dict()
    
    return {
        'total_sent': total_sent,
        'successful': successful,
        'failed': failed,
        'success_rate': (successful / max(1, total_sent)) * 100,
        'latencies': latencies,
        'avg_latency': np.mean(latencies) if latencies else 0,
        'p50_latency': np.percentile(latencies, 50) if latencies else 0,
        'p95_latency': np.percentile(latencies, 95) if latencies else 0,
        'p99_latency': np.percentile(latencies, 99) if latencies else 0,
        'request_types': request_types
    }

def analyze_server_logs(log_dir):
    """Analyze server logs for processing metrics"""
    server_metrics = {}
    
    for server_id in [1, 2, 3]:
        input_file = os.path.join(log_dir, 'server_input', f'server_{server_id}.jsonl')
        output_file = os.path.join(log_dir, 'server_output', f'server_{server_id}.jsonl')
        
        input_logs = load_jsonl(input_file)
        output_logs = load_jsonl(output_file)
        
        df_input = pd.DataFrame(input_logs)
        df_output = pd.DataFrame(output_logs)
        
        # Calculate metrics
        received = len(df_input[df_input['event'] == 'received']) if 'event' in df_input.columns else 0
        rejected = len(df_input[df_input['event'] == 'rejected']) if 'event' in df_input.columns else 0
        completed = len(df_output[df_output['event'] == 'completed']) if 'event' in df_output.columns else 0
        
        # CPU usage statistics
        cpu_usage = []
        if 'cpu_usage' in df_input.columns:
            cpu_usage = df_input['cpu_usage'].dropna().tolist()
        
        # Processing times
        processing_times = []
        if 'processing_time' in df_output.columns:
            processing_times = df_output['processing_time'].dropna().tolist()
        
        # Rejection reasons
        rejection_reasons = {}
        if 'reason' in df_input.columns:
            rejected_df = df_input[df_input['event'] == 'rejected']
            if len(rejected_df) > 0:
                rejection_reasons = rejected_df['reason'].value_counts().to_dict()
        
        server_metrics[f'server_{server_id}'] = {
            'received': received,
            'rejected': rejected,
            'completed': completed,
            'rejection_rate': (rejected / max(1, received + rejected)) * 100,
            'avg_cpu_usage': np.mean(cpu_usage) if cpu_usage else 0,
            'max_cpu_usage': np.max(cpu_usage) if cpu_usage else 0,
            'avg_processing_time': np.mean(processing_times) if processing_times else 0,
            'rejection_reasons': rejection_reasons
        }
    
    return server_metrics

def calculate_throughput(log_dir, duration=None):
    """Calculate system throughput"""
    client_output = load_jsonl(os.path.join(log_dir, 'client_output', 'client.jsonl'))
    df = pd.DataFrame(client_output)
    
    if 'timestamp' in df.columns and len(df) > 0:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        successful = df[df['event'] == 'response_received']
        
        if len(successful) > 0:
            time_range = (successful['timestamp'].max() - successful['timestamp'].min()).total_seconds()
            if time_range > 0:
                throughput = len(successful) / time_range
            else:
                throughput = 0
        else:
            throughput = 0
    else:
        throughput = 0
    
    return throughput

def generate_report(input_dir, output_dir):
    """Generate comprehensive metrics report"""
    print("="*60)
    print("ANÁLISIS DE MÉTRICAS DEL SISTEMA")
    print("="*60)
    
    # Analyze client metrics
    print("\n📊 MÉTRICAS DEL CLIENTE:")
    print("-"*40)
    client_metrics = analyze_client_logs(input_dir)
    print(f"Total de requests enviadas: {client_metrics['total_sent']}")
    print(f"Respuestas exitosas: {client_metrics['successful']}")
    print(f"Respuestas fallidas: {client_metrics['failed']}")
    print(f"Tasa de éxito: {client_metrics['success_rate']:.2f}%")
    print(f"\nLatencias:")
    print(f"  - Promedio: {client_metrics['avg_latency']:.3f}s")
    print(f"  - P50: {client_metrics['p50_latency']:.3f}s")
    print(f"  - P95: {client_metrics['p95_latency']:.3f}s")
    print(f"  - P99: {client_metrics['p99_latency']:.3f}s")
    
    if client_metrics['request_types']:
        print(f"\nDistribución de tipos de request:")
        for req_type, count in client_metrics['request_types'].items():
            percentage = (count / client_metrics['total_sent']) * 100
            print(f"  - {req_type}: {count} ({percentage:.1f}%)")
    
    # Analyze server metrics
    print("\n🖥️ MÉTRICAS DE SERVIDORES:")
    print("-"*40)
    server_metrics = analyze_server_logs(input_dir)
    
    total_received = 0
    total_rejected = 0
    total_completed = 0
    
    for server_name, metrics in server_metrics.items():
        print(f"\n{server_name.upper()}:")
        print(f"  Recibidas: {metrics['received']}")
        print(f"  Rechazadas: {metrics['rejected']} ({metrics['rejection_rate']:.1f}%)")
        print(f"  Completadas: {metrics['completed']}")
        print(f"  CPU promedio: {metrics['avg_cpu_usage']:.1f}%")
        print(f"  CPU máximo: {metrics['max_cpu_usage']:.1f}%")
        print(f"  Tiempo procesamiento promedio: {metrics['avg_processing_time']:.3f}s")
        
        if metrics['rejection_reasons']:
            print(f"  Razones de rechazo:")
            for reason, count in metrics['rejection_reasons'].items():
                print(f"    - {reason}: {count}")
        
        total_received += metrics['received']
        total_rejected += metrics['rejected']
        total_completed += metrics['completed']
    
    # Calculate system metrics
    print("\n📈 MÉTRICAS DEL SISTEMA:")
    print("-"*40)
    throughput = calculate_throughput(input_dir)
    print(f"Throughput: {throughput:.2f} requests/segundo")
    print(f"Total procesadas por servidores: {total_received}")
    print(f"Total rechazadas: {total_rejected}")
    print(f"Tasa de rechazo global: {(total_rejected / max(1, total_received + total_rejected)) * 100:.1f}%")
    
    # Load balance distribution
    print(f"\n⚖️ DISTRIBUCIÓN DE CARGA:")
    print("-"*40)
    if total_received > 0:
        for server_name, metrics in server_metrics.items():
            percentage = (metrics['received'] / total_received) * 100
            print(f"{server_name}: {percentage:.1f}% ({metrics['received']} requests)")
    
    # Save metrics to JSON
    all_metrics = {
        'client': client_metrics,
        'servers': server_metrics,
        'system': {
            'throughput': throughput,
            'total_received': total_received,
            'total_rejected': total_rejected,
            'total_completed': total_completed,
            'global_rejection_rate': (total_rejected / max(1, total_received + total_rejected)) * 100
        }
    }
    
    # Remove latencies list for JSON serialization
    all_metrics['client'].pop('latencies', None)
    
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, 'metrics.json')
    with open(output_file, 'w') as f:
        json.dump(all_metrics, f, indent=2)
    
    print(f"\n✅ Métricas guardadas en: {output_file}")
    
    return all_metrics

def main():
    parser = argparse.ArgumentParser(description='Analyze load balancer metrics')
    parser.add_argument('--input', required=True, help='Input directory with logs')
    parser.add_argument('--output', required=True, help='Output directory for results')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"Error: Input directory {args.input} does not exist")
        return
    
    generate_report(args.input, args.output)

if __name__ == "__main__":
    main()