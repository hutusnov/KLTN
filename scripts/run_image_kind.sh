#!/usr/bin/env bash
# Isolated kind runner only. Mount the fixture and orchestration script, never the Python source tree.
set -euo pipefail
image=${1:?image}
digest=${2:?baseline hash}
test "$(kubectl config current-context)" = kind-npg-synthetic
test "$(docker image inspect "$image" --format '{{.Config.User}}')" = 65532:65532
docker image inspect "$image" --format '{{.Id}} {{.Config.User}} {{.Architecture}}' > evidence/image.txt
cfg=$(mktemp)
trap 'rm -f "$cfg"' EXIT
kind get kubeconfig --internal --name npg-synthetic > "$cfg"
docker run --rm --network kind --read-only --cap-drop ALL --security-opt no-new-privileges \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  -v "$cfg:/lab.config:ro" -v "$PWD/examples/runtime:/work/examples/runtime:ro" \
  -v "$PWD/scripts/run_s2_lab.py:/work/scripts/run_s2_lab.py:ro" \
  -v "$RUNNER_TEMP/restore.yaml:/restore.yaml:ro" -v "$PWD/evidence/evidence:/out" \
  --entrypoint python "$image" /work/scripts/run_s2_lab.py \
  --context kind-npg-synthetic --kubeconfig /lab.config --output /out/runtime \
  --restore-policy /restore.yaml --restore-sha256 "$digest"
