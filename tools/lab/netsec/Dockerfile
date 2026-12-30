# 네트워크 보안 과목 실험실 이미지(netsec 0장). 기본 망에서 한 번 빌드하고, internal 실험망에서는 실행만 한다.
#   docker build -t netsec-lab:1 tools/lab/netsec
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      tcpdump nftables nmap openssl openssh-server openssh-client \
      python3 python3-scapy dnsmasq-base netcat-openbsd curl iproute2 \
      iputils-ping traceroute dnsutils sqlite3 ca-certificates procps \
 && rm -rf /var/lib/apt/lists/*
CMD ["sleep", "infinity"]
