# PQC TLS Hybrid Key Exchange Measurement Lab
# OpenSSL 3.5.9: pinned, checksum-verified research toolchain

FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV OPENSSL_VERSION=3.5.9
ENV OPENSSL_PREFIX=/opt/openssl-3.5.9
ENV PATH=/opt/openssl-3.5.9/bin:$PATH
ENV LD_LIBRARY_PATH=/opt/openssl-3.5.9/lib
ENV OPENSSL_CONF=/opt/openssl-3.5.9/ssl/openssl.cnf

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    perl \
    wget \
    curl \
    git \
    python3 \
    python3-pip \
    python3-venv \
    tcpdump \
    tshark \
    iproute2 \
    iputils-ping \
    net-tools \
    pkg-config \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tmp/openssl-build

RUN set -eux; \
    wget -O openssl-${OPENSSL_VERSION}.tar.gz \
      https://github.com/openssl/openssl/releases/download/openssl-${OPENSSL_VERSION}/openssl-${OPENSSL_VERSION}.tar.gz; \
    echo "603f5602e2eef00d77fbd429d34dcd5822bb301757a1bc9cdb24c670f1eb859a  openssl-${OPENSSL_VERSION}.tar.gz" \
      | sha256sum -c -; \
    tar -xzf openssl-${OPENSSL_VERSION}.tar.gz; \
    cd openssl-${OPENSSL_VERSION}; \
    ./Configure linux-x86_64 \
      --prefix=${OPENSSL_PREFIX} \
      --openssldir=${OPENSSL_PREFIX}/ssl \
      --libdir=lib \
      shared \
      zlib; \
    make -j2; \
    make test; \
    make install_sw; \
    ${OPENSSL_PREFIX}/bin/openssl version -a; \
    ${OPENSSL_PREFIX}/bin/openssl list -tls-groups; \
    cd /; \
    rm -rf /tmp/openssl-build

WORKDIR /opt/pqc-lab

CMD ["/bin/bash"]
