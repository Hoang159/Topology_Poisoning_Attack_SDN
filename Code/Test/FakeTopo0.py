#!/usr/bin/env python3

import subprocess
import time

# Controller IP and port
controller_ip = '127.0.0.1'
controller_port = 6633

# Mininet

#s1-eth1<->h1-eth0 
#s2-eth1<->h2-eth0 
#s3-eth1<->h3-eth0
 
#s1-eth2<->s2-eth2 
#s2-eth3<->s3-eth2 

bridge_1 = 's1'
bridge_2 = 's2'
bridge_3 = 's3'
ethernet_1 = 'eth1'
ethernet_2 = 'eth2'
ethernet_3 = 'eth3'

# Fake
bridge_fake = 's4'
datapath_id = '0000000000000004'
bridge_fake_2 = 's5'
datapath_id_2 = '0000000000000005'
bridge_fake_3 = 's6'
datapath_id_3 = '0000000000000006'

## Switch giữa s4 và s5
## s6 là switch đầu tiên trong chuỗi
#start_idx = 6 
#hop_count = 10
#chain_switches = [f's{i}' for i in range(start_idx, start_idx + hop_count)]

try:

#   # Delete link s1-s2 in mininet
    subprocess.run(['sudo', 'ip', 'link', 'delete', f'{bridge_1}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'del-port', bridge_1, f'{bridge_1}-{ethernet_2}'], check=True)
    #subprocess.run(['sudo', 'ip', 'link', 'delete', f'{bridge_2}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'del-port', bridge_2, f'{bridge_2}-{ethernet_2}'], check=True)
    print(f"Delete link '{bridge_1}-{bridge_2}' successfully.\n")
    time.sleep(0.5)

#   # Switch S4
    # Create OVS bridge s4
    subprocess.run(['sudo', 'ovs-vsctl', 'add-br', bridge_fake], check=True)
    print(f"Bridge fake '{bridge_fake}' created successfully.")
    
    # Set datapath ID s4
    subprocess.run(['sudo', 'ovs-vsctl', 'set', 'bridge', bridge_fake, f'other-config:datapath-id={datapath_id}'], check=True)
    print(f"Datapath ID set to {datapath_id} for bridge '{bridge_fake}'.")

    # Set controller for s4
    controller_target = f'tcp:{controller_ip}:{controller_port}'
    subprocess.run(['sudo', 'ovs-vsctl', 'set-controller', bridge_fake, controller_target], check=True)
    print(f"Controller set to {controller_target} for bridge '{bridge_fake}'.\n")
    
#   # Switch S5
    # Create OVS bridge s5
    subprocess.run(['sudo', 'ovs-vsctl', 'add-br', bridge_fake_2], check=True)
    print(f"Bridge fake '{bridge_fake_2}' created successfully.")
    
    # Set datapath ID s5
    subprocess.run(['sudo', 'ovs-vsctl', 'set', 'bridge', bridge_fake_2, f'other-config:datapath-id={datapath_id_2}'], check=True)
    print(f"Datapath ID set to {datapath_id_2} for bridge '{bridge_fake_2}'.")

    # Set controller for s5
    controller_target = f'tcp:{controller_ip}:{controller_port}'
    subprocess.run(['sudo', 'ovs-vsctl', 'set-controller', bridge_fake_2, controller_target], check=True)
    print(f"Controller set to {controller_target} for bridge '{bridge_fake_2}'.\n")
    
#   # Switch S6
    # Create OVS bridge s6
    subprocess.run(['sudo', 'ovs-vsctl', 'add-br', bridge_fake_3], check=True)
    print(f"Bridge fake '{bridge_fake_3}' created successfully.")
    
    # Set datapath ID s6
    subprocess.run(['sudo', 'ovs-vsctl', 'set', 'bridge', bridge_fake_3, f'other-config:datapath-id={datapath_id_3}'], check=True)
    print(f"Datapath ID set to {datapath_id_3} for bridge '{bridge_fake_3}'.")

    # Set controller for s6
    controller_target = f'tcp:{controller_ip}:{controller_port}'
    subprocess.run(['sudo', 'ovs-vsctl', 'set-controller', bridge_fake_3, controller_target], check=True)
    print(f"Controller set to {controller_target} for bridge '{bridge_fake_3}'.\n")
    
#   # Connect to switch in mininet 
    # s4-eth1<->s1-eth2
    subprocess.run(['sudo', 'ip', 'link', 'add', f'{bridge_fake}-{ethernet_1}', 'type', 'veth', 'peer', 'name', f'{bridge_1}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_fake, f'{bridge_fake}-{ethernet_1}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_1, f'{bridge_1}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'set', 'Interface', f'{bridge_1}-{ethernet_2}', 'ofport_request=2'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_fake}-{ethernet_1}', 'up'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_1}-{ethernet_2}', 'up'], check=True)
    print(f"Links {bridge_fake}-{ethernet_1} <-> {bridge_1}-{ethernet_2} successfully.")
    
    # s5-eth2<->s2-eth2
    subprocess.run(['sudo', 'ip', 'link', 'add', f'{bridge_fake_2}-{ethernet_2}', 'type', 'veth', 'peer', 'name', f'{bridge_2}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_fake_2, f'{bridge_fake_2}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_2, f'{bridge_2}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'set', 'Interface', f'{bridge_2}-{ethernet_2}', 'ofport_request=2'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_fake_2}-{ethernet_2}', 'up'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_2}-{ethernet_2}', 'up'], check=True)
    print(f"Links {bridge_fake_2}-{ethernet_2} <-> {bridge_2}-{ethernet_2} successfully.\n")
    
    # s4-eth2<->s6-eth1
    subprocess.run(['sudo', 'ip', 'link', 'add', f'{bridge_fake}-{ethernet_2}', 'type', 'veth', 'peer', 'name', f'{bridge_fake_3}-{ethernet_1}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_fake, f'{bridge_fake}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_fake_3, f'{bridge_fake_3}-{ethernet_1}'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_fake}-{ethernet_2}', 'up'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_fake_3}-{ethernet_1}', 'up'], check=True)
    print(f"Links {bridge_fake}-{ethernet_2} <-> {bridge_fake_3}-{ethernet_1} successfully.")
    
    # s5-eth1<->s6-eth2
    subprocess.run(['sudo', 'ip', 'link', 'add', f'{bridge_fake_2}-{ethernet_1}', 'type', 'veth', 'peer', 'name', f'{bridge_fake_3}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_fake_2, f'{bridge_fake_2}-{ethernet_1}'], check=True)
    subprocess.run(['sudo', 'ovs-vsctl', 'add-port', bridge_fake_3, f'{bridge_fake_3}-{ethernet_2}'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_fake_2}-{ethernet_1}', 'up'], check=True)
    subprocess.run(['sudo', 'ip', 'link', 'set', f'{bridge_fake_3}-{ethernet_2}', 'up'], check=True)
    print(f"Links {bridge_fake_2}-{ethernet_1} <-> {bridge_fake_3}-{ethernet_2} successfully.")

except subprocess.CalledProcessError as e:
    print("\n!!! Subprocess error !!!")
    print(f"Command failed: {e.cmd}\n")

