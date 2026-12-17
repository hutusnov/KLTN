#!/bin/bash
set -euo pipefail
umask 077
export DEBIAN_FRONTEND=noninteractive
export KUBECONFIG=/root/.kube/netpolguard-aws
mkdir -p /var/log/netpolguard /opt/netpolguard-lab /root/.kube
exec > >(tee -a /var/log/netpolguard/bootstrap.log) 2>&1
trap 'printf "FAILED\n" > /opt/netpolguard-lab/bootstrap-status' ERR
printf 'STARTED\n' > /opt/netpolguard-lab/bootstrap-status

# Stop compute after 90 minutes while preserving evidence on the root volume.
# A persistent deadline also survives an unexpected reboot.
deadline=$(date -u -d '+90 minutes' '+%Y-%m-%d %H:%M:%S UTC')
cat > /etc/systemd/system/netpolguard-stop.service <<'EOF'
[Unit]
Description=Stop temporary NetPolGuard lab
[Service]
Type=oneshot
ExecStart=/usr/sbin/shutdown -h now
EOF
cat > /etc/systemd/system/netpolguard-stop.timer <<EOF
[Unit]
Description=Temporary lab lifetime limit
[Timer]
OnCalendar=$deadline
Persistent=true
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now netpolguard-stop.timer
# Freeze package resolution for this diagnostic cohort; keep signature checks enabled.
# https://snapshot.ubuntu.com/ documents --snapshot on Ubuntu 24.04 apt-get.
snapshot_id=20261203T000000Z
printf '%s\n' "$snapshot_id" > /var/log/netpolguard/ubuntu-snapshot.txt
# This CLI-only lab needs package indexes, not translated descriptions,
# command-not-found suggestions or desktop application metadata.
apt_index_options=(
  -o Acquire::Languages=none
  -o Acquire::IndexTargets::deb::CNF::DefaultEnabled=false
  -o Acquire::IndexTargets::deb::DEP-11::DefaultEnabled=false
)
printf '%s\n' "${apt_index_options[@]}" > /var/log/netpolguard/apt-index-options.txt
apt-get "${apt_index_options[@]}" update --snapshot "$snapshot_id"
# Retry a transient archive failure once, retaining already downloaded packages.
# Both attempts share one deadline; never change the snapshot or bypass signatures.
install_snapshot_packages() {
  local deadline=$((SECONDS + 600)) remaining attempt code=1
  for attempt in 1 2; do
    remaining=$((deadline - SECONDS))
    if (( remaining <= 0 )); then return 124; fi
    printf 'Pinned package install attempt %s; remaining budget %ss\n' "$attempt" "$remaining"
    if timeout --kill-after=10s "${remaining}s" apt-get install --snapshot "$snapshot_id" -y --no-install-recommends ca-certificates curl docker.io python3-venv; then
      return 0
    else
      code=$?
    fi
    if (( attempt == 1 )); then sleep 5; fi
  done
  return "$code"
}
install_snapshot_packages
systemctl enable --now docker
cd /opt/netpolguard-lab

curl -fL --retry 3 -o kind https://github.com/kubernetes-sigs/kind/releases/download/v0.28.0/kind-linux-amd64
curl -fL --retry 3 -o kind.sha256sum https://github.com/kubernetes-sigs/kind/releases/download/v0.28.0/kind-linux-amd64.sha256sum
printf '%s  kind\n' "$(cut -d ' ' -f1 kind.sha256sum)" | sha256sum --check
install -m 0755 kind /usr/local/bin/kind
curl -fL --retry 3 -o kubectl https://dl.k8s.io/release/v1.33.0/bin/linux/amd64/kubectl
curl -fL --retry 3 -o kubectl.sha256 https://dl.k8s.io/release/v1.33.0/bin/linux/amd64/kubectl.sha256
printf '%s  kubectl\n' "$(cat kubectl.sha256)" | sha256sum --check
install -m 0755 kubectl /usr/local/bin/kubectl
curl -fL --retry 3 -o helm.tar.gz https://get.helm.sh/helm-v3.19.0-linux-amd64.tar.gz
curl -fL --retry 3 -o helm.sha256 https://get.helm.sh/helm-v3.19.0-linux-amd64.tar.gz.sha256sum
printf '%s  helm.tar.gz\n' "$(cut -d ' ' -f1 helm.sha256)" | sha256sum --check
tar -xzf helm.tar.gz
install -m 0755 linux-amd64/helm /usr/local/bin/helm

cat > kind.yaml <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  podSubnet: "10.244.0.0/16"
nodes:
  - role: control-plane
    image: kindest/node:v1.33.0@sha256:02f73d6ae3f11ad5d543f16736a2cb2a63a300ad60e81dac22099b0b04784a4e
EOF
kind create cluster --name netpolguard-aws --config kind.yaml --kubeconfig "$KUBECONFIG"
helm repo add cilium https://helm.cilium.io/
helm repo update
helm upgrade --install cilium cilium/cilium --version 1.18.3 \
  --namespace kube-system --set operator.replicas=1 \
  --set ipam.mode=kubernetes --set kubeProxyReplacement=false \
  --set hubble.enabled=true --set hubble.relay.enabled=true --wait --timeout 10m
kubectl --context kind-netpolguard-aws wait --for=condition=Ready node --all --timeout=180s
kubectl --context kind-netpolguard-aws get nodes -o json > /var/log/netpolguard/nodes.json
kubectl --context kind-netpolguard-aws version -o json > /var/log/netpolguard/kubernetes-version.json
helm list -A -o json > /var/log/netpolguard/helm-releases.json
dpkg-query -W > /var/log/netpolguard/os-packages.txt
docker version > /var/log/netpolguard/docker-version.txt
printf 'READY\n' > /opt/netpolguard-lab/bootstrap-status
