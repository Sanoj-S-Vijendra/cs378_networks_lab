import re
import matplotlib.pyplot as plt
import argparse
import os

# Function to extract estimated link speeds from the file
def extract_link_speeds(filename):
    link_speeds = []
    with open(filename, 'r') as file:
        for line in file:
            match = re.search(r'Pair \d+ having link speed in Mbps: ([\d.]+)', line)
            if match:
                link_speeds.append(float(match.group(1)))
    return link_speeds

# Function to plot the histogram of estimated link speeds
def plot_link_speeds(speeds, bin_size=1, max_speed=100, output_file="link_speeds_plot.png"):
    plt.figure(figsize=(12, 6))  # Adjusted figure size for better readability

    # Generate bins from 0 to the user-specified max_speed
    bins = range(0, int(max_speed) + bin_size, bin_size)
    plt.hist(speeds, bins=bins, edgecolor='black')

    # Add title and axis labels
    plt.title("Distribution of Estimated Link Speeds")
    plt.xlabel("Link Speed (Mbps)")
    plt.ylabel("Frequency")

    # Set x-axis ticks for each bin
    plt.xticks(bins)  # Show all bins on x-axis

    plt.xlim([0, max_speed])  # Limit the x-axis to 0 - max_speed
    plt.grid(True, which='both', axis='y', linestyle='--', linewidth=0.7)  # Add a grid for readability

    # Save the plot as an image file
    plt.savefig(output_file)
    print(f"Plot saved as {output_file}")

# Main function to run the program
if __name__ == "__main__":
    # Set up argument parser
    parser = argparse.ArgumentParser(description="Process link speeds and generate a histogram.")
    parser.add_argument('filename', type=str, help="Input text file with link speed data")
    parser.add_argument('--bin_size', type=int, default=10, help="Size of bins in the histogram (default: 10 Mbps)")
    parser.add_argument('--max_speed', type=float, default=100, help="Maximum link speed for the x-axis (default: 100 Mbps)")

    # Parse the arguments
    args = parser.parse_args()

    # Extract link speeds from the input file
    link_speeds = extract_link_speeds(args.filename)

    if link_speeds:
        print(f"Extracted {len(link_speeds)} estimated link speeds.")

        # Derive output plot filename from the input filename
        base_name = os.path.splitext(args.filename)[0]  # Remove the extension from the input file
        output_file = f"{base_name}_plot.png"

        # Plot link speeds and save the output
        plot_link_speeds(link_speeds, bin_size=args.bin_size, max_speed=args.max_speed, output_file=output_file)
    else:
        print("No estimated link speeds found.")