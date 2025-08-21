#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>

#define MAX_PACKET_SIZE 2048

int main(int argc, char *argv[]) {
    if (argc != 5) {
        printf("Usage: %s <packet size in bits> <destination IP> <time between pairs (ms)> <total number of packet-pairs>\n", argv[0]);
        return 1;
    }

    int packet_size = atoi(argv[1]) / 8;  // Convert bits to bytes
    char *dest_ip = argv[2];
    int interval_ms = atoi(argv[3]);
    int total_packet_pairs = atoi(argv[4]);
    int total_packets = total_packet_pairs * 2;  // Two packets for each pair

    int sockfd = socket(AF_INET, SOCK_DGRAM, 0);
    if (sockfd < 0) {
        perror("Socket creation failed");
        return 1;
    }

    struct sockaddr_in dest_addr;
    memset(&dest_addr, 0, sizeof(dest_addr));
    dest_addr.sin_family = AF_INET;
    dest_addr.sin_port = htons(8000);
    if (inet_pton(AF_INET, dest_ip, &dest_addr.sin_addr) <= 0) {
        perror("Invalid destination IP address");
        return 1;
    }

    char packet1[packet_size];
    char packet2[packet_size];
    for (int i = 0; i < total_packet_pairs; ++i) {
        for (int j = 0; j < 2; ++j) {
            int packet_number = i * 2 + j + 1;  // Calculate packet number (1-based index)
            snprintf((j == 0) ? packet1 : packet2, packet_size, "PACKET %d outof %d, SIZE %d", packet_number, total_packets, packet_size);
            if (j == 0) {
                printf("Part 1 set: %s\n", packet1);
            } else {
                printf("Part 2 set: %s\n", packet2);
            }
        }
        if (sendto(sockfd, packet1, packet_size, 0, (struct sockaddr *) &dest_addr, sizeof(dest_addr)) < 0) {
            perror("Send packet 1 failed");
            continue;
        }

        if (sendto(sockfd, packet2, packet_size, 0, (struct sockaddr *) &dest_addr, sizeof(dest_addr)) < 0) {
            perror("Send packet 2 failed");
        }
        usleep(interval_ms * 1000);
    }

    close(sockfd);
    printf("All packets sent.\n");
    return 0;
}
