Instructions to Compile and Run the Code
1. Compilation
To compile both the sender.c and receiver.c programs, use the following commands in your terminal:
   Compile sender.c:
      gcc -o sender sender.c
   Compile receiver.c:
      gcc -o receiver receiver.c
You need to start the receiver first so that it can listen for incoming packets:
   ./receiver output.txt
output.txt: This file will store the output results, such as the estimated speed for each packet pair.
Run the Sender
   After the receiver is running, execute the sender program:
      ./sender <packet size in bits> <destination IP> <time between pairs (ms)> <total number of packet-pairs>
      Example Command:
      ./sender 8192 127.0.0.1 2000 100
      Here,
      8192: Packet size in bits (equivalent to 1024 bytes).
      127.0.0.1: Destination IP address (using loopback for local communication).
      2000: Time in milliseconds between sending each pair of packets.
      100: Total number of packet pairs to send.
Important Notes
   Always run the receiver before the sender to ensure the receiver is ready to capture packets.
   You can run both programs on the same machine or on different machines in the same network by 
   providing the appropriate destination IP address in the sender's command.
   IP address can be found using ifconfig command.
