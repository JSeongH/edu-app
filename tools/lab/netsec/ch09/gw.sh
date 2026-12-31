#!/bin/bash
# 게이트웨이 컨테이너 안에 사설망 호스트(inside)와 다른 망의 호스트(outside)를 네트워크 네임스페이스로 만든다(2장과 같은 방법).
set -e
ip netns add inside
ip link add veth-gw type veth peer name veth-in
ip link set veth-in netns inside
ip addr add 192.168.50.1/24 dev veth-gw
ip link set veth-gw up
ip -n inside addr add 192.168.50.2/24 dev veth-in
ip -n inside link set veth-in up
ip -n inside link set lo up
ip -n inside route add default via 192.168.50.1
# 9-8절에서 쓰는 outside: 게이트웨이 너머 다른 망(172.16.9.0/24)의 호스트
ip netns add outside
ip link add veth-gw2 type veth peer name veth-out
ip link set veth-out netns outside
ip addr add 172.16.9.1/24 dev veth-gw2
ip link set veth-gw2 up
ip -n outside addr add 172.16.9.2/24 dev veth-out
ip -n outside link set veth-out up
ip -n outside link set lo up
ip -n outside route add default via 172.16.9.1
