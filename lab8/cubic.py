import subprocess
import time
import numpy as np

# Constants
# tcp_variants = ["reno", "cubic"]
tcp_variants = ["cubic"]
# delays = [10, 50, 100]  # in ms
# loss_rates = [0.1, 0.5, 1]  # in percentage
# runs = 20
# output_file = "experiment_results.txt"
delays = [10]  # in ms
loss_rates = [0.1]  # in percentage
runs = 1
output_file = "a.txt"
file_size = 20 * 1024 * 1024  # 20 MB in bytes

# Function to set TCP congestion control
def set_tcp_variant(variant):
    subprocess.run(["sudo", "sysctl", "-w", f"net.ipv4.tcp_congestion_control={variant}"])

# Function to configure network conditions
def configure_network(delay, loss):
    # Remove any existing qdisc configuration
    subprocess.run(["sudo", "tc", "qdisc", "del", "dev", "lo", "root"])
    # Add delay, loss, and rate limits
    # sudo tc qdisc add dev lo root handle 1: tbf rate 1mbit burst 32kbit latency 400ms
    # sudo tc qdisc add dev lo parent 1: netem delay 5ms loss 10%
    subprocess.run(["sudo", "tc", "qdisc", "add", "dev", "lo", "root", "handle", "1:", "tbf", "rate", "100mbit", "burst", "32kbit", "latency", "120ms"])
    subprocess.run(["sudo", "tc", "qdisc", "add", "dev", "lo", "parent", "1:", "netem", "delay", f"{delay}ms", "loss", f"{loss}%"])
    
# Function to set MTU on loopback
def set_mtu():
    subprocess.run(["sudo", "ifconfig", "lo", "mtu", "1500"])

# Function to run iperf test and capture throughput
def run_iperf():
    # Start iperf server
    port_no = 5001
    server = subprocess.Popen(["iperf", "-s", "-1", "-p", str(port_no)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)  # Wait a moment to ensure server is up
    
    # Run iperf client
    client = subprocess.run(["iperf", "-c", "127.0.0.1", "-p", str(port_no), "-n", str(file_size)], capture_output=True, text=True)
    
    # Stop iperf server
    server.terminate()
    
    # Parse output for throughput
    throughput_line = next((line for line in client.stdout.splitlines() if "Mbits/sec" in line), None)
    if throughput_line:
        throughput = float(throughput_line.split()[-2])  # Mbits/sec value
        with open(output_file, "a") as f:
            f.write(f"{throughput: .3f} Mbits/sec   ")
        return throughput
    return None

# Function to log results
def log_results(variant, delay, loss, throughputs):
    mean_throughput = np.mean(throughputs)
    std_dev = np.std(throughputs)
    
    with open(output_file, "a") as f:
        f.write("\n")
        f.write(f"TCP Variant: {variant}, Delay: {delay}ms, Loss: {loss}%\n")
        f.write(f"Mean Throughput: {mean_throughput:.2f} Mbits/sec\n")
        f.write(f"Standard Deviation: {std_dev:.2f} Mbits/sec\n")
        f.write("\n")

# Main experiment loop
def run_experiments():
    # Prepare output file
    with open(output_file, "w") as f:
        f.write("TCP Throughput Experiment Results\n\n")
    
    # Set MTU once before starting experiments
    set_mtu()
    
    for variant in tcp_variants:
        set_tcp_variant(variant)
        
        for delay in delays:
            for loss in loss_rates:
                configure_network(delay, loss)
                
                # Run the experiment 20 times for the current configuration
                throughputs = []
                for _ in range(runs):
                    throughput = run_iperf()
                    if throughput:
                        throughputs.append(throughput)
                
                # Log results for current configuration
                log_results(variant, delay, loss, throughputs)
                print(f"Completed: {variant}, Delay: {delay}ms, Loss: {loss}%")
    
    # Clean up tc rules at the end
    subprocess.run(["sudo", "tc", "qdisc", "del", "dev", "lo", "root"])

# Run the experiments
if __name__ == "__main__":
    run_experiments()
