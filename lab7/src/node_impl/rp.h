#ifndef RP_H
#define RP_H

#include "../node.h"

#include <vector>
#include <unordered_map>
#include <vector>
#include <limits>
#include <unordered_set>
#include <cstring>


struct RoutingEntry {
    MACAddress next_hop;
    size_t distance;
    size_t expiry;
};

class RPNode : public Node {
    /*
     * XXX
     * Add any fields, helper functions etc here
     */
    std::unordered_map<IPAddress, RoutingEntry> routing_table;
    std::unordered_set<MACAddress> neighbors;
    void update_routing_table(IPAddress ip, MACAddress next_hop, size_t distance);
    void expire_routing_entries();
    void broadcast_routing_table() const;
public:
    /*
     * NOTE You may not modify the constructor of this class
     */
    RPNode(Simulation* simul, MACAddress mac, IPAddress ip) : Node(simul, mac, ip) { }

    void send_segment(IPAddress dest_ip, std::vector<uint8_t> const& segment) const override;
    void receive_packet(MACAddress src_mac, std::vector<uint8_t> packet, size_t distance) override;
    void do_periodic() override;
};

#endif
