// Azure Policy: deny storage accounts that lack the catalog tag. Template Specs stamp it; hand-built accounts cannot.
targetScope = 'managementGroup'
resource def 'Microsoft.Authorization/policyDefinitions@2023-04-01' = {
  name: 'deny-storage-not-from-catalog'
  properties: {
    policyType: 'Custom'
    mode: 'All'
    displayName: 'Deny storage accounts not deployed from the approved catalog'
    policyRule: {
      if: { allOf: [
        { field: 'type', equals: 'Microsoft.Storage/storageAccounts' }
        { field: 'tags[catalog-product]', exists: 'false' } ] }
      then: { effect: 'deny' }
    }
  }
}
