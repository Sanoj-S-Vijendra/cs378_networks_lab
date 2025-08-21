#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <errno.h>

#define MAX_PACKET_SIZE 2048

double calculate_time_diff(struct timeval t1, struct timeval t2) {
    return (t2.tv_sec - t1.tv_sec) * 1000000.0 + (t2.tv_usec - t1.tv_usec);
}

void extract_packet_info(const char *buffer, int *total_packets, int *packet_number, int *packet_size) {
    sscanf(buffer, "PACKET %d-%d SIZE %d", total_packets, packet_number, packet_size);
}

int main(int argc, char *argv[]) {
    if (argc != 2) {
        printf("Usage: %s <output file>\n", argv[0]);
        return 1;
    }

    FILE *output_file = fopen(argv[1], "w");
    if (!output_file) {
        perror("File opening failed");
        return 1;
    }

    // Create socket
    int sockfd = socket(AF_INET, SOCK_DGRAM, 0);
    if (sockfd < 0) {
        perror("Socket creation failed");
        return 1;
    }

    struct sockaddr_in recv_addr;
    memset(&recv_addr, 0, sizeof(recv_addr));
    recv_addr.sin_family = AF_INET;
    recv_addr.sin_port = htons(8000);  // Listening port (same as in sender)
    recv_addr.sin_addr.s_addr = INADDR_ANY;

    if (bind(sockfd, (struct sockaddr *) &recv_addr, sizeof(recv_addr)) < 0) {
        perror("Bind failed");
        return 1;
    }

    char buffer[MAX_PACKET_SIZE];
    struct timeval t1;
    int total_packets = 0;
    int num_fails = 0;
    int last_packet = -1;
    int received_pairs = 0;
    int packet_size;
    struct timeval t_last;
    t_last.tv_sec = 0;
    t_last.tv_usec = 0;
    
    
    struct timeval timeout;
    timeout.tv_sec = 30;  // 30 seconds timeout
    timeout.tv_usec = 0;
    int curr_packet_num;
    setsockopt(sockfd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout));
    while (1) {
        if(num_fails==5){
            printf("Exiting due to 5 consecutive fails in receiving\n");
            break;
        }
        if (recvfrom(sockfd, buffer, MAX_PACKET_SIZE, 0, NULL, NULL) < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                printf("Timeout occurred while waiting for a packet.\n");
            } else {
                perror("Receive failed");
            }
            num_fails++;
            continue;
        }
        num_fails = 0;
        gettimeofday(&t1, NULL);  // Record time of current packet
        extract_packet_info(buffer, &curr_packet_num, &total_packets, &packet_size);  // Content extraction
        if(curr_packet_num %2==0 && last_packet ==-1) continue;
        if(curr_packet_num %2==1){
            last_packet = curr_packet_num;
            t_last = t1;
            continue;
        }
        if(last_packet == curr_packet_num-1){
            double time_diff_us = calculate_time_diff(t_last,t1);
            int P = packet_size*8 ;
            double C = P / (time_diff_us );
            received_pairs++;
            fprintf(output_file, "Pair %d having link speed in Mbps: %f\n", curr_packet_num / 2, C); 
            fflush(output_file);
        }
        if(total_packets>0 && curr_packet_num == total_packets) break;
   
    }

    fclose(output_file);
    close(sockfd);
    return 0;
}
