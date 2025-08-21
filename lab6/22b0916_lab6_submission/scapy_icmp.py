from scapy.all import *

target_ip = "10.64.98.136"

icmp_request = IP(dst=target_ip)/ICMP()

response = sr1(icmp_request, timeout=2)

if response:
    response.show()
else:
    print("No response received.")