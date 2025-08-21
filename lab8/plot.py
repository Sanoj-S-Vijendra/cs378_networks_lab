
# Plot the data with error bars as well as a line connecting the means at x = 10, 50, 100

import matplotlib.pyplot as plt
import numpy as np

# Data
x_cubic = [10, 50, 100]
means_cubic = [14.64, 3.87, 1.72]
std_deviation_cubic = [12.58, 3.05, 0.87]
x_reno = [10, 50, 100]
means_reno = [23.40, 3.52, 1.16]
std_deviation_reno = [16.22, 2.82, 0.14]
# Sort x values and corresponding means and standard deviations for correct ordering in line plot
x_sorted_cubic, means_sorted_cubic, std_sorted_cubic = zip(*sorted(zip(x_cubic, means_cubic, std_deviation_cubic)))
x_sorted_reno, means_sorted_reno, std_sorted_reno = zip(*sorted(zip(x_reno, means_reno, std_deviation_reno)))

# Calculate 90% confidence intervals
confidence_intervals_cubic = [1.645 * sd / np.sqrt(20) for sd in std_sorted_cubic]
confidence_intervals_reno = [1.645 * sd / np.sqrt(20) for sd in std_sorted_reno]

# Plot
plt.figure(figsize=(8, 6))
plt.errorbar(x_sorted_cubic, means_sorted_cubic, yerr=confidence_intervals_cubic, fmt='o', color='red', ecolor='blue', capsize=5, label="90% Confidence Interval for cubic")
plt.plot(x_sorted_cubic, means_sorted_cubic, color='red', linestyle='-', label="cubic")
plt.errorbar(x_sorted_reno, means_sorted_reno, yerr=confidence_intervals_reno, fmt='o', color='green', ecolor='orange', capsize=5, label="90% Confidence Interval for reno")
plt.plot(x_sorted_reno, means_sorted_reno, color='green', linestyle='-', label="reno")

# Labels and title
plt.xlabel("Delay (ms)")
plt.ylabel("Throughput (Mbps)")
plt.title("Throughput vs. Delay with Loss = 1%")
plt.legend()
plt.grid(True)

# Show plot
plt.show()
