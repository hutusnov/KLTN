param(
    [string]$Kind = 'kind',
    [string]$Helm = 'helm'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location $projectRoot
try {
    & docker info --format '{{.OSType}}'
    if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop with Linux containers first.' }
    $clusters = & $Kind get clusters
    if ($LASTEXITCODE -ne 0) { throw 'Cannot list kind clusters.' }
    if ($clusters -contains 'netpolguard') { throw 'Cluster netpolguard already exists. Reuse it or explicitly remove it before creating a new lab.' }
    & $Kind create cluster --name netpolguard --config infra/kind.yaml --kubeconfig .kube/netpolguard.config
    if ($LASTEXITCODE -ne 0) { throw 'Cluster creation failed.' }
    & $Helm repo add cilium https://helm.cilium.io/
    if ($LASTEXITCODE -ne 0) { throw 'Cannot add Cilium chart repository.' }
    & $Helm upgrade --install cilium cilium/cilium --version 1.18.3 --namespace kube-system --kubeconfig .kube/netpolguard.config --kube-context kind-netpolguard --set ipam.mode=kubernetes --set operator.replicas=1 --set image.pullPolicy=IfNotPresent --set hubble.enabled=true --wait --timeout 5m
    if ($LASTEXITCODE -ne 0) { throw 'Cilium installation failed; cluster retained for diagnostics.' }
    & kubectl --kubeconfig .kube/netpolguard.config --context kind-netpolguard wait --for=condition=Ready nodes --all --timeout=180s
    if ($LASTEXITCODE -ne 0) { throw 'Node did not become ready.' }
    & kubectl --kubeconfig .kube/netpolguard.config --context kind-netpolguard rollout status daemonset/cilium -n kube-system --timeout=180s
    if ($LASTEXITCODE -ne 0) { throw 'Cilium did not become ready.' }
} finally { Pop-Location }
