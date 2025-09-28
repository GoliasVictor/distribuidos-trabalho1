import os
import json
import argparse
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from datetime import datetime

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)

def load_metrics(results_dir):
    """Load metrics from multiple experiments"""
    all_metrics = {}
    
    for exp_dir in os.listdir(results_dir):
        if os.path.isdir(os.path.join(results_dir, exp_dir)):
            metrics_file = os.path.join(results_dir, exp_dir, 'metrics.json')
            if os.path.exists(metrics_file):
                with open(metrics_file, 'r') as f:
                    # Extract policy and load from directory name
                    parts = exp_dir.split('_')
                    if len(parts) >= 2:
                        policy = parts[0]
                        load = parts[1]
                        key = f"{policy}_{load}"
                        all_metrics[key] = json.load(f)
    
    return all_metrics

def plot_throughput_comparison(metrics_dict, output_dir):
    """Plot throughput comparison across policies and loads"""
    data = []
    for key, metrics in metrics_dict.items():
        policy, load = key.split('_')
        throughput = metrics['system']['throughput']
        data.append({
            'Policy': policy,
            'Load': load,
            'Throughput': throughput
        })
    
    df = pd.DataFrame(data)
    
    if len(df) > 0:
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.barplot(data=df, x='Policy', y='Throughput', hue='Load', ax=ax)
        ax.set_title('Throughput Comparison by Policy and Load Level')
        ax.set_ylabel('Throughput (requests/second)')
        ax.set_xlabel('Load Balancing Policy')
        plt.legend(title='Load Level')
        plt.tight_layout()
        
        output_file = os.path.join(output_dir, 'throughput_comparison.png')
        plt.savefig(output_file, dpi=300)
        plt.close()
        print(f"Saved: {output_file}")

def plot_latency_comparison(metrics_dict, output_dir):
    """Plot latency comparison across policies"""
    data = []
    for key, metrics in metrics_dict.items():
        policy, load = key.split('_')
        data.append({
            'Policy': policy,
            'Load': load,
            'Avg Latency': metrics['client']['avg_latency'],
            'P50 Latency': metrics['client']['p50_latency'],
            'P95 Latency': metrics['client']['p95_latency'],
            'P99 Latency': metrics['client']['p99_latency']
        })
    
    df = pd.DataFrame(data)
    
    if len(df) > 0:
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        # Average Latency
        sns.barplot(data=df, x='Policy', y='Avg Latency', hue='Load', ax=axes[0, 0])
        axes[0, 0].set_title('Average Latency')
        axes[0, 0].set_ylabel('Latency (seconds)')
        
        # P50 Latency
        sns.barplot(data=df, x='Policy', y='P50 Latency', hue='Load', ax=axes[0, 1])
        axes[0, 1].set_title('P50 Latency (Median)')
        axes[0, 1].set_ylabel('Latency (seconds)')
        
        # P95 Latency
        sns.barplot(data=df, x='Policy', y='P95 Latency', hue='Load', ax=axes[1, 0])
        axes[1, 0].set_title('P95 Latency')
        axes[1, 0].set_ylabel('Latency (seconds)')
        
        # P99 Latency
        sns.barplot(data=df, x='Policy', y='P99 Latency', hue='Load', ax=axes[1, 1])
        axes[1, 1].set_title('P99 Latency')
        axes[1, 1].set_ylabel('Latency (seconds)')
        
        plt.suptitle('Latency Comparison Across Policies and Load Levels', fontsize=14)
        plt.tight_layout()
        
        output_file = os.path.join(output_dir, 'latency_comparison.png')
        plt.savefig(output_file, dpi=300)
        plt.close()
        print(f"Saved: {output_file}")

def plot_server_distribution(metrics_dict, output_dir):
    """Plot load distribution across servers"""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    for idx, (load_level, ax) in enumerate(zip(['low', 'medium', 'high'], axes)):
        data = []
        for key, metrics in metrics_dict.items():
            if load_level in key:
                policy = key.split('_')[0]
                for server_id in range(1, 4):
                    server_key = f'server_{server_id}'
                    if server_key in metrics['servers']:
                        received = metrics['servers'][server_key]['received']
                        data.append({
                            'Policy': policy,
                            'Server': f'Server {server_id}',
                            'Requests': received
                        })
        
        if data:
            df = pd.DataFrame(data)
            pivot_df = df.pivot(index='Policy', columns='Server', values='Requests')
            pivot_df.plot(kind='bar', stacked=False, ax=ax)
            ax.set_title(f'Server Distribution - {load_level.capitalize()} Load')
            ax.set_ylabel('Number of Requests')
            ax.set_xlabel('Policy')
            ax.legend(title='Server')
    
    plt.suptitle('Load Distribution Across Servers', fontsize=14)
    plt.tight_layout()
    
    output_file = os.path.join(output_dir, 'server_distribution.png')
    plt.savefig(output_file, dpi=300)
    plt.close()
    print(f"Saved: {output_file}")

def plot_rejection_rates(metrics_dict, output_dir):
    """Plot rejection rates across policies and loads"""
    data = []
    for key, metrics in metrics_dict.items():
        policy, load = key.split('_')
        rejection_rate = metrics['system']['global_rejection_rate']
        data.append({
            'Policy': policy,
            'Load': load,
            'Rejection Rate': rejection_rate
        })
    
    df = pd.DataFrame(data)
    
    if len(df) > 0:
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.barplot(data=df, x='Policy', y='Rejection Rate', hue='Load', ax=ax)
        ax.set_title('Request Rejection Rates by Policy and Load Level')
        ax.set_ylabel('Rejection Rate (%)')
        ax.set_xlabel('Load Balancing Policy')
        plt.legend(title='Load Level')
        plt.tight_layout()
        
        output_file = os.path.join(output_dir, 'rejection_rates.png')
        plt.savefig(output_file, dpi=300)
        plt.close()
        print(f"Saved: {output_file}")

def plot_cpu_usage(metrics_dict, output_dir):
    """Plot CPU usage across servers"""
    data = []
    for key, metrics in metrics_dict.items():
        policy, load = key.split('_')
        for server_id in range(1, 4):
            server_key = f'server_{server_id}'
            if server_key in metrics['servers']:
                avg_cpu = metrics['servers'][server_key]['avg_cpu_usage']
                max_cpu = metrics['servers'][server_key]['max_cpu_usage']
                data.append({
                    'Policy': policy,
                    'Load': load,
                    'Server': f'Server {server_id}',
                    'Avg CPU': avg_cpu,
                    'Max CPU': max_cpu
                })
    
    df = pd.DataFrame(data)
    
    if len(df) > 0:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Average CPU
        pivot_avg = df.pivot_table(index=['Policy', 'Load'], columns='Server', values='Avg CPU')
        pivot_avg.plot(kind='bar', ax=ax1)
        ax1.set_title('Average CPU Usage')
        ax1.set_ylabel('CPU Usage (%)')
        ax1.set_xlabel('Policy and Load')
        ax1.axhline(y=85, color='r', linestyle='--', label='CPU Threshold (85%)')
        ax1.legend()
        
        # Max CPU
        pivot_max = df.pivot_table(index=['Policy', 'Load'], columns='Server', values='Max CPU')
        pivot_max.plot(kind='bar', ax=ax2)
        ax2.set_title('Maximum CPU Usage')
        ax2.set_ylabel('CPU Usage (%)')
        ax2.set_xlabel('Policy and Load')
        ax2.axhline(y=85, color='r', linestyle='--', label='CPU Threshold (85%)')
        ax2.legend()
        
        plt.suptitle('CPU Usage Analysis', fontsize=14)
        plt.tight_layout()
        
        output_file = os.path.join(output_dir, 'cpu_usage.png')
        plt.savefig(output_file, dpi=300)
        plt.close()
        print(f"Saved: {output_file}")

def create_summary_table(metrics_dict, output_dir):
    """Create a summary table of all metrics"""
    summary_data = []
    
    for key, metrics in metrics_dict.items():
        policy, load = key.split('_')
        summary_data.append({
            'Policy': policy,
            'Load': load,
            'Throughput (req/s)': f"{metrics['system']['throughput']:.2f}",
            'Avg Latency (s)': f"{metrics['client']['avg_latency']:.3f}",
            'P95 Latency (s)': f"{metrics['client']['p95_latency']:.3f}",
            'Success Rate (%)': f"{metrics['client']['success_rate']:.1f}",
            'Rejection Rate (%)': f"{metrics['system']['global_rejection_rate']:.1f}",
            'Total Processed': metrics['system']['total_received']
        })
    
    df = pd.DataFrame(summary_data)
    
    # Save to CSV
    csv_file = os.path.join(output_dir, 'metrics_summary.csv')
    df.to_csv(csv_file, index=False)
    print(f"Saved: {csv_file}")
    
    # Display table
    print("\n" + "="*80)
    print("METRICS SUMMARY TABLE")
    print("="*80)
    print(df.to_string(index=False))
    print("="*80)
    
    return df

def main():
    parser = argparse.ArgumentParser(description='Generate visualizations for load balancer metrics')
    parser.add_argument('--results', default='results', help='Directory containing experiment results')
    parser.add_argument('--output', default='reports', help='Output directory for visualizations')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.results):
        print(f"Error: Results directory {args.results} does not exist")
        print("Run experiments first using run_experiment.sh")
        return
    
    # Load all metrics
    print("Loading metrics from experiments...")
    metrics_dict = load_metrics(args.results)
    
    if not metrics_dict:
        print("No metrics found. Make sure to run experiments and analysis first.")
        return
    
    print(f"Found {len(metrics_dict)} experiment results")
    
    # Create output directory
    os.makedirs(args.output, exist_ok=True)
    
    # Generate visualizations
    print("\nGenerating visualizations...")
    
    try:
        plot_throughput_comparison(metrics_dict, args.output)
    except Exception as e:
        print(f"Warning: Could not generate throughput comparison: {e}")
    
    try:
        plot_latency_comparison(metrics_dict, args.output)
    except Exception as e:
        print(f"Warning: Could not generate latency comparison: {e}")
    
    try:
        plot_server_distribution(metrics_dict, args.output)
    except Exception as e:
        print(f"Warning: Could not generate server distribution: {e}")
    
    try:
        plot_rejection_rates(metrics_dict, args.output)
    except Exception as e:
        print(f"Warning: Could not generate rejection rates: {e}")
    
    try:
        plot_cpu_usage(metrics_dict, args.output)
    except Exception as e:
        print(f"Warning: Could not generate CPU usage plots: {e}")
    
    # Create summary table
    create_summary_table(metrics_dict, args.output)
    
    print(f"\n✅ All visualizations saved to: {args.output}/")

if __name__ == "__main__":
    main()