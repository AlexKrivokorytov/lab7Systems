#!/usr/bin/env bash
set -Eeuo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl git

curl -fsSL https://get.docker.com | sh
groupadd -f docker
usermod -aG docker ubuntu
systemctl enable --now docker
su - ubuntu -c "docker ps >/dev/null"
touch /var/tmp/docker-ready

