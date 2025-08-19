from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import set_ev_cls
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.ofproto import ofproto_v1_0

from ryu.lib import hub
from ryu.lib.mac import haddr_to_bin
from ryu.lib.packet import packet, ethernet, ether_types
from ryu.topology.api import get_switch, get_link, get_host

import csv
import os
from time import time
from datetime import datetime

class MyApp(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_0.OFP_VERSION]
    
    PROBE_ETH_TYPE = 0x07c3   
    PROBE_DST      = '00:00:00:00:00:02'  
    PROBE_DST2      = '00:00:00:00:00:03' 
    PROBE_PERIOD   = 10            

    def __init__(self, *args, **kwargs):
        super(MyApp, self).__init__(*args, **kwargs)
        self.mac_to_port = {}
        self.datapaths = {}
        
        self.probe_send_times  = {}   
        self.seq = 0   
        self.probe_send_times2  = {}   
        self.seq2 = 0            
        self.name_to_dpid = {
            's1': 1,
            's2': 2,
            's3': 3,
        }                   	
        
        self.num_switches = 3
        self.state_change_count = 0
        self.lldp_done = False
        self.mac_reset_done = False
        self.monitor_thread = hub.spawn(self.monitor)

    def monitor(self):
        probe_routes = [('s1', 2), ('s2', 3)]
        index = 0
        while True:
            hub.sleep(self.PROBE_PERIOD) 
            if self.lldp_done:
                sw_name, out_port = probe_routes[index]
                dpid = self.name_to_dpid[sw_name]
                datapath = self.datapaths.get(dpid)
                if datapath:
                    self.logger.info(f"Gửi probe từ {sw_name} qua cổng {out_port}")
                    if dpid == 1:
                        mac_src = '00:00:00:00:%02x:%02x' % (self.seq // 256, self.seq % 256)
                        self.send_packet(datapath, out_port, mac_src = mac_src, mac_dst = self.PROBE_DST, probe_send_times = self.probe_send_times)
                        self.seq += 1
                    if dpid == 2:
                        mac_src2 = '00:00:00:%02x:%02x:00' % (self.seq2 // 256, self.seq2 % 256)
                        self.send_packet(datapath, out_port, mac_src = mac_src2, mac_dst = self.PROBE_DST2, probe_send_times = self.probe_send_times2)
                        self.seq2 += 1
                index = (index + 1) % len(probe_routes)

    def get_topology(self):
        hub.sleep(3)   
        switch_list = get_switch(self, None)
        self.switches = [switch.dp.id for switch in switch_list]
        links_list = get_link(self, None)
        self.links = [(link.src.dpid, link.dst.dpid, {'port': link.src.port_no}) for link in links_list]
        host_list = get_host(self, None)
        self.hosts = [(host.mac, host.port.dpid, {'port': host.port.port_no}) for host in host_list]
        
        self.logger.info("Switches %s", self.switches)
        self.logger.info("Links %s", self.links)
        self.logger.info("Hosts %s \n", self.hosts)
        self.install_flows()

    def install_flows(self):
        for dpid, datapath in self.datapaths.items():
            ofp = datapath.ofproto
            ofp_parser = datapath.ofproto_parser
            
            # Ghi đè flow LLDP
            match1 = ofp_parser.OFPMatch(dl_dst=haddr_to_bin("01:80:c2:00:00:0e"), dl_type = 0x88cc)
            mod1 = ofp_parser.OFPFlowMod(
                datapath=datapath, match=match1, cookie=0,
                command=ofp.OFPFC_ADD, idle_timeout=0, hard_timeout=0,
                priority=65535,
                flags=ofp.OFPFF_SEND_FLOW_REM, actions=[])
            datapath.send_msg(mod1)
            
            # Chặn multicast
            match2 = ofp_parser.OFPMatch(dl_type = 0x86DD)
            mod2 = ofp_parser.OFPFlowMod(
                datapath=datapath, match=match2, cookie=0,
                command=ofp.OFPFC_ADD, idle_timeout=0, hard_timeout=0,
                priority=65535,
                flags=ofp.OFPFF_SEND_FLOW_REM, actions=[])
            datapath.send_msg(mod2)

            if dpid == 2:
                match = ofp_parser.OFPMatch(dl_dst=haddr_to_bin(self.PROBE_DST), dl_type=self.PROBE_ETH_TYPE)
                actions = [ofp_parser.OFPActionOutput(ofp.OFPP_CONTROLLER)]
                mod = ofp_parser.OFPFlowMod(
                    datapath=datapath, match=match, cookie=0,
                    command=ofp.OFPFC_ADD, idle_timeout=0, hard_timeout=0,
                    priority=65535,
                    flags=ofp.OFPFF_SEND_FLOW_REM, actions=actions)
                datapath.send_msg(mod)
  
            if dpid == 3:
                match = ofp_parser.OFPMatch(dl_dst=haddr_to_bin(self.PROBE_DST2), dl_type=self.PROBE_ETH_TYPE)
                actions = [ofp_parser.OFPActionOutput(ofp.OFPP_CONTROLLER)]
                mod = ofp_parser.OFPFlowMod(
                    datapath=datapath, match=match, cookie=0,
                    command=ofp.OFPFC_ADD, idle_timeout=0, hard_timeout=0,
                    priority=65535,
                    flags=ofp.OFPFF_SEND_FLOW_REM, actions=actions)
                datapath.send_msg(mod)
    
    def send_packet(self, dp, out_port, mac_src, mac_dst, probe_send_times):
        ofp = dp.ofproto
        ofp_parser = dp.ofproto_parser

        # Ethernet packet 
        eth = ethernet.ethernet(dst=mac_dst, src=mac_src, ethertype=self.PROBE_ETH_TYPE)
        pkt = packet.Packet()
        pkt.add_protocol(eth)
        pkt.serialize()

        probe_send_times[mac_src] = time()
        
        # gửi ra cổng
        actions = [ofp_parser.OFPActionOutput(out_port)]
        out = ofp_parser.OFPPacketOut(
            datapath=dp,
            buffer_id=ofp.OFP_NO_BUFFER,
            in_port=ofp.OFPP_NONE,
            actions=actions,
            data=pkt.data
        )
        dp.send_msg(out)
        # self.logger.info("Sent packet from switch %s to port 2", dp.id)
        
    @set_ev_cls(ofp_event.EventOFPStateChange, MAIN_DISPATCHER)
    def state_change_handler(self, ev):
        datapath = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            if self.state_change_count < self.num_switches:
                if datapath.id not in self.datapaths:
                    self.datapaths[datapath.id] = datapath
                    self.logger.info("Register datapath: %016x", datapath.id)
                    self.state_change_count += 1
        
            if not self.lldp_done and self.state_change_count == self.num_switches:
                self.get_topology()
                self.lldp_done = True

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        # test = time()
        msg = ev.msg
        datapath = msg.datapath
        in_port = msg.in_port
        ofp = datapath.ofproto
        ofp_parser = datapath.ofproto_parser

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        # self.logger.info("PacketIn from switch %s, in_port %s, ethernet %s", datapath.id, in_port, eth)
        
        # ignore lldp packet (control plane) as data plane packet
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return
            
        src = eth.src
        dst = eth.dst
        
        if dst.startswith("33:33:"):  # IPv6 multicast
            return
        
        dpid = datapath.id
#        if dpid not in [1, 2, 3] and not self.mac_reset_done:
#            self.mac_to_port.clear()
#            self.mac_reset_done = True
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port
        # self.logger.info("PacketIn from switch %s, in_port %s, dst %s", dpid, in_port, dst)
        
        if eth.ethertype == self.PROBE_ETH_TYPE:
            # self.logger.info("PacketIn from switch %s, in_port %s, dst %s", dpid, in_port, dst)
            now = time()
            if src in self.probe_send_times:
                if dst in self.mac_to_port[dpid]:
                    out_port = self.mac_to_port[dpid][dst]
                    actions = [ofp_parser.OFPActionOutput(out_port)]
                else:
                    actions = [ofp_parser.OFPActionOutput(ofp.OFPP_FLOOD)]
                self.add_flow(datapath, in_port, dst, self.PROBE_ETH_TYPE, actions)
                # test2 = time()

                send_time = self.probe_send_times.pop(src)
                if send_time:
                    # process = test2 - test
                    # self.logger.info("Process: %.3f ms", process*1000)
                    # delay = test - send_time
                    # self.logger.info("Delay: %.3f ms", delay*1000)
                    latency = now - send_time
                    self.logger.info("Latency Topology: %.3f ms\n", latency*1000)
                    
            if src in self.probe_send_times2:
                # now = time()
                if dst in self.mac_to_port[dpid]:
                    out_port = self.mac_to_port[dpid][dst]
                    actions = [ofp_parser.OFPActionOutput(out_port)]
                else:
                    actions = [ofp_parser.OFPActionOutput(ofp.OFPP_FLOOD)]
                self.add_flow(datapath, in_port, dst, self.PROBE_ETH_TYPE, actions)
                # test2 = time()

                send_time = self.probe_send_times2.pop(src)
                if send_time:
                    # process = test2 - test
                    # self.logger.info("Process 2: %.3f ms", process*1000)
                    # delay = test - send_time
                    # self.logger.info("Delay 2: %.3f ms", delay*1000)
                    latency = now - send_time
                    self.logger.info("Latency Topology 2: %.3f ms\n", latency*1000)

    def add_flow(self, datapath, in_port, dst, dl_type, actions):
        ofp = datapath.ofproto
        ofp_parser = datapath.ofproto_parser

        match = ofp_parser.OFPMatch(in_port = in_port, dl_dst=haddr_to_bin(dst), dl_type = dl_type)

        mod = ofp_parser.OFPFlowMod(
            datapath=datapath, match=match, cookie=0,
            command=ofp.OFPFC_ADD, idle_timeout=0, hard_timeout=0,
            priority=60000,
            flags=ofp.OFPFF_SEND_FLOW_REM, actions=actions)
        datapath.send_msg(mod)
      
