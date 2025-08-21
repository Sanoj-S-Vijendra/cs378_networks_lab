from scapy.all import *

target_ip = "10.64.98.136" 
spoofed_ip = "123.45.67.89" 

syn_packet = IP(src=spoofed_ip, dst=target_ip)/TCP(dport=80, flags="S")

send(syn_packet)
