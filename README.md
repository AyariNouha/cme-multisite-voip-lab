cme-multisite-voip-lab

Cisco Packet Tracer lab: multi-site IP telephony (Cisco Unified CME) over an OSPF WAN, with a WAN failure test and a small Netmiko script (dry-run by default).

Topology
Site	Router	Switch	Phones	VLANs
HQ	R-HQ (2811)	SW-HQ (2960)	1001, 1002, 1003 (7960)	10 data 192.168.10.0/24, 20 voice 192.168.20.0/24
Branch	R-BR (2811)	SW-BR (2960)	4001, 4002 (7960)	30 data 192.168.30.0/24, 40 voice 192.168.40.0/24
WAN: serial 10.0.0.0/30 (R-HQ 10.0.0.1 DCE clock rate 64000, R-BR 10.0.0.2), OSPF area 0.
Router-on-a-stick (fa0/0.X), DHCP with option 150, telephony-service (max-dn 10, auto assign, create cnf-files).
Dial-peers: R-HQ 4... -> 10.0.0.2, R-BR 1... -> 10.0.0.1.
What was tested in Packet Tracer
All 5 phones registered (show ephone).
Local and inter-site calls work in both directions.
WAN failure: shutdown on R-HQ s0/0/0.
OSPF neighbor and routes disappear on both routers.
Local calls keep working on each site (CME is local, 1001->1002 and 4001->4002).
Inter-site calls fail (1001->4001 and 4001->1001).
no shutdown: OSPF returns to FULL and inter-site calls work again.
Repository content
File	Purpose
configs/R-HQ_deploy.txt, configs/R-BR_deploy.txt	Clean base configuration sent by the script
configs/R-HQ_base.txt, configs/R-BR_base.txt	Raw show running-config of the lab, kept as evidence (contain leftovers from an abandoned test: ephone-dn 10 on R-HQ, dial-peer voice 1000 on R-BR)
ipt_lab.py	Netmiko script: deploy, fail, restore, status, demo
Script
pip install -r requirements.txt
python ipt_lab.py deploy      # prints the commands only (dry-run)
python ipt_lab.py fail        # shutdown s0/0/0 on R-HQ
python ipt_lab.py restore     # no shutdown
python ipt_lab.py status      # show commands on both routers
python ipt_lab.py demo        # baseline, failure, pause for calls, restore

Default mode is dry-run: nothing is sent. --live connects for real (credentials from the IPT_USER, IPT_PASS, IPT_SECRET environment variables). --device-type cisco_ios selects SSH for real hardware.

Honest limitations
The script was only tested in dry-run. The same commands were typed by hand in Packet Tracer. --live was not tested against Packet Tracer.
The routers in the lab have no vty password or management access, so a live Netmiko connection needs extra management configuration first.
This Packet Tracer build refuses call-forward, ephone-hunt, button (Currently not supported in PT) and secondary numbers. A virtual support number 1000 ringing on all HQ phones was therefore not possible: dialing 1000 from the branch returns "Unknown Number".
reset all and show ephone-dn summary are also unavailable.
Production configuration

A version for real hardware (ephone-hunt, night-service, call-forward) is planned in a later commit.
