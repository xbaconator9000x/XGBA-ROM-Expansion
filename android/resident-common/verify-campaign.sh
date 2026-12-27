#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
cd "$root"
javac --release 17 -d "$out" android/resident-common/campaign-java/org/xgba/persistence/CampaignStore.java android/resident-common/tests/CampaignStoreTest.java android/xgba-tester/app/src/main/java/org/xgba/tester/ProjectInstall.java android/resident-common/tests/ProjectInstallTest.java
java -cp "$out" org.xgba.persistence.CampaignStoreTest
java -cp "$out" org.xgba.tester.ProjectInstallTest
