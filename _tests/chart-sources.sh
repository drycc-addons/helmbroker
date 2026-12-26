#!/usr/bin/env bash
# Chart publication and consumption must stay inside the drycc Harbor project.
#
# Runs with host bash only: no cluster, no network, no registry login. The
# assertions read the tracked Chart.yaml and the Woodpecker chart pipeline and
# fail when a chart URL points at the ownerless legacy `charts`/`charts-testing`
# project or when publication is not scoped to the repository owner.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHART="$ROOT/charts/helmbroker/Chart.yaml"
PIPELINE="$ROOT/.woodpecker/chart.yaml"

PUBLISH_REPO='oci://$DRYCC_REGISTRY/$CI_REPO_OWNER/$([ -z $CI_COMMIT_TAG ] && echo charts-testing || echo charts)'
DEPENDENCY_REPO='oci://$DEV_REGISTRY/drycc/$([ -z $CI_COMMIT_TAG ] && echo charts-testing || echo charts)'

fail() {
  printf 'FAIL: %s\n' "$1" >&2
  exit 1
}

# The library dependency is only published in the drycc project's stable
# channel; the component dependency keeps the channel-substituted placeholder.
grep -qF 'repository: oci://registry.drycc.dev/drycc/charts' "$CHART" \
  || fail "the common dependency is not in the drycc Harbor project"
grep -q 'repository: {{repository}}' "$CHART" \
  || fail "Chart.yaml must keep the {{repository}} placeholder for components"
! grep -q 'registry.drycc.dev/charts' "$CHART" \
  || fail "Chart.yaml still references the ownerless legacy project"

# Publication uses this repository's owner (drycc-addons), while the valkey
# dependency resolves from its publisher's drycc project.
grep -qF "helm push \$\${CI_REPO_NAME}-\$CHART_VERSION.tgz ${PUBLISH_REPO}" "$PIPELINE" \
  || fail "chart publication is not scoped to the repository owner"
grep -qF "sed -i s#{{repository}}#${DEPENDENCY_REPO}#g" "$PIPELINE" \
  || fail "the pipeline does not resolve dependencies from the drycc project"
grep -q 'helm package -u' "$PIPELINE" \
  || fail "the pipeline must resolve dependencies before packaging"

printf 'chart source assertions passed\n'
