#!/usr/bin/env bash
# Publish the Bicep pattern as a versioned Template Spec, then grant consumers Reader on it.
set -euo pipefail
RG="${CATALOG_RG:-rg-platform-catalog}"; LOC="${CATALOG_LOC:-eastus}"; VER="${1:-2.3.0}"
az group create -n "$RG" -l "$LOC" >/dev/null
az ts create -g "$RG" -n secure-object-storage -v "$VER" -l "$LOC" \
  --template-file "$(dirname "$0")/templatespecs/storage-secure.bicep" --yes
echo "Consumers deploy with:"
echo "  az deployment group create -g <their-rg> --template-spec \$(az ts show -g $RG -n secure-object-storage -v $VER --query id -o tsv) --parameters name=... "
