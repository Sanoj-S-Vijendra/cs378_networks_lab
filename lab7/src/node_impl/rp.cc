#include "rp.h"

#include <cassert>
#include <cstring>
#include <queue>

constexpr size_t MAX_TTL = 16;
constexpr size_t MAX_EXPIRY = 16;

void RPNode::send_segment(IPAddress dest_ip, std::vector<uint8_t> const& segment) const
{
    /*
     * XXX
     * Implement this function
     */
    auto it = routing_table.find(dest_ip);
    if (it != routing_table.end()) 
    {
        std::vector<uint8_t> packet(sizeof(IPAddress) * 2 + sizeof(size_t) + segment.size());
        memcpy(packet.data(), &ip, sizeof(IPAddress));                   
        memcpy(packet.data() + sizeof(IPAddress), &dest_ip, sizeof(IPAddress));  
        size_t ttl = MAX_TTL;
        memcpy(packet.data() + sizeof(IPAddress) * 2, &ttl, sizeof(size_t)); 
        memcpy(packet.data() + sizeof(IPAddress) * 2 + sizeof(size_t), segment.data(), segment.size());  
        send_packet(it->second.next_hop, packet, true);
    } 
    else 
    {
        broadcast_packet_to_all_neighbors(segment, true);
    }
    // assert(false && "Unimplemented");
}

void RPNode::receive_packet(MACAddress src_mac, std::vector<uint8_t> packet, size_t distance)
{
    /*
     * XXX
     * Implement this function
     */
    // neighbors.insert(src_mac);

    if (packet.size() < sizeof(IPAddress) * 2 + sizeof(size_t)) return;

    IPAddress src_ip, dest_ip;
    size_t ttl;
    memcpy(&src_ip, packet.data(), sizeof(IPAddress));
    memcpy(&dest_ip, packet.data() + sizeof(IPAddress), sizeof(IPAddress));
    memcpy(&ttl, packet.data() + sizeof(IPAddress) * 2, sizeof(size_t));

    if (dest_ip == ip) 
    {
        std::vector<uint8_t> segment(packet.begin() + sizeof(IPAddress) * 2 + sizeof(size_t), packet.end());
        receive_segment(src_ip, segment);
        return;
    }

    if (packet.size() > sizeof(IPAddress) * 2 + sizeof(size_t)) 
    {
        size_t offset = sizeof(IPAddress) * 2 + sizeof(size_t);
        while (offset + sizeof(IPAddress) + sizeof(size_t) <= packet.size()) 
        {
            IPAddress entry_ip;
            size_t entry_distance;
            memcpy(&entry_ip, packet.data() + offset, sizeof(IPAddress));
            memcpy(&entry_distance, packet.data() + offset + sizeof(IPAddress), sizeof(size_t));
            offset += sizeof(IPAddress) + sizeof(size_t);

            if (routing_table[entry_ip].next_hop == src_mac) continue;

            if (routing_table.find(entry_ip) == routing_table.end() || routing_table[entry_ip].distance > distance + entry_distance) 
            {
                update_routing_table(entry_ip, src_mac, distance + entry_distance);
            } 
            else if (routing_table[entry_ip].distance == distance + entry_distance) 
            {
                routing_table[entry_ip].expiry = MAX_EXPIRY;
            }
        }
    }

    if (ttl > 0) 
    {
        ttl--;
        memcpy(packet.data() + sizeof(IPAddress) * 2, &ttl, sizeof(size_t));

        auto it = routing_table.find(dest_ip);
        if (it != routing_table.end()) 
        {
            send_packet(it->second.next_hop, packet, true);
        } 
        else 
        {
            broadcast_packet_to_all_neighbors(packet, true);
        }
    }
}

void RPNode::do_periodic()
{
    /*
     * XXX
     * Implement this function
     */
    expire_routing_entries();
    broadcast_routing_table();
    // assert(false && "Unimplemented");
}

void RPNode::update_routing_table(IPAddress ip, MACAddress next_hop, size_t distance) 
{
    routing_table[ip] = {next_hop, distance, MAX_EXPIRY};
}

void RPNode::expire_routing_entries() 
{
    for (auto it = routing_table.begin(); it != routing_table.end();) 
    {
        if (it->second.expiry == 0) 
        {
            it = routing_table.erase(it);
        } else 
        {
            --it->second.expiry;
            ++it;
        }
    }
}

void RPNode::broadcast_routing_table() const 
{
    // for (const auto& neighbor : neighbors) 
    // {
    //     std::vector<uint8_t> packet(sizeof(IPAddress) * 2 + sizeof(size_t));
    //     for (const auto& [ip, entry] : routing_table) 
    //     {
    //         if (entry.next_hop == neighbor) continue;

    //         packet.insert(packet.end(), reinterpret_cast<const uint8_t*>(&ip), reinterpret_cast<const uint8_t*>(&ip) + sizeof(IPAddress));
    //         packet.insert(packet.end(), reinterpret_cast<const uint8_t*>(&entry.distance), reinterpret_cast<const uint8_t*>(&entry.distance) + sizeof(size_t));
    //     }

    //     if (packet.size() > sizeof(IPAddress) * 2 + sizeof(size_t)) 
    //     {
    //         send_packet(neighbor, packet, true);
    //     }
    // }
    std::vector<uint8_t> packet;

    for (const auto& [ip, entry] : routing_table) {
        packet.insert(packet.end(), reinterpret_cast<const uint8_t*>(&ip), reinterpret_cast<const uint8_t*>(&ip) + sizeof(IPAddress));
        packet.insert(packet.end(), reinterpret_cast<const uint8_t*>(&entry.distance), reinterpret_cast<const uint8_t*>(&entry.distance) + sizeof(size_t));
    }

    if (!packet.empty()) {
        broadcast_packet_to_all_neighbors(packet, false);
    }
}
