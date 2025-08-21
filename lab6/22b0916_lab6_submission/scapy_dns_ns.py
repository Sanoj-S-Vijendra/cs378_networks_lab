from scapy.all import *

dns_server = "8.8.8.8"
domain = "example.com"

dns_query = IP(dst=dns_server)/UDP(dport=53)/DNS(rd=1, qd=DNSQR(qname=domain, qtype="ANY"))

response = sr1(dns_query, timeout=2)

if response:
    response.show()
else:
    print("No response received.")
