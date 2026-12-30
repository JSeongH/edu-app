#!/bin/bash
# 라우터 컨테이너 안에 호스트 두 개(h1, h2)를 네트워크 네임스페이스로 만들고 veth로 잇는다.
set -e
ip netns add h1
ip netns add h2
ip link add r-h1 type veth peer name eth0 netns h1
ip link add r-h2 type veth peer name eth0 netns h2
ip addr add 172.16.1.1/24 dev r-h1
ip addr add 172.16.2.1/24 dev r-h2
ip link set r-h1 up
ip link set r-h2 up
ip -n h1 addr add 172.16.1.10/24 dev eth0
ip -n h2 addr add 172.16.2.20/24 dev eth0
ip -n h1 link set eth0 up
ip -n h2 link set eth0 up
ip -n h1 link set lo up
ip -n h2 link set lo up
ip -n h1 route add default via 172.16.1.1
ip -n h2 route add default via 172.16.2.1
