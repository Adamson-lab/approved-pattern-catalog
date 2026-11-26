// Approved pattern secure-object-storage v2.3.0 (Azure implementation)
targetScope = 'resourceGroup'
@minLength(3) @maxLength(24)
param name string
@allowed(['eastus','eastus2','usgovvirginia','westeurope'])
param location string
@allowed(['public','internal','confidential','restricted'])
param dataClassification string
@minValue(90) @maxValue(3650)
param retentionDays int = 365
param logAnalyticsWorkspaceId string
param keyVaultKeyUri string  // customer-managed key, owned by Security

resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: name
  location: location
  sku: { name: 'Standard_GRS' }
  kind: 'StorageV2'
  identity: { type: 'SystemAssigned' }
  tags: { 'data-classification': dataClassification, 'catalog-product': 'secure-object-storage', 'catalog-version': '2.3.0' }
  properties: {
    allowBlobPublicAccess: false
    publicNetworkAccess: 'Disabled'
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    allowSharedKeyAccess: false
    encryption: { keySource: 'Microsoft.Keyvault', requireInfrastructureEncryption: true
      keyvaultproperties: { keyvaulturi: keyVaultKeyUri } }
  }
}
resource blob 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: sa
  name: 'default'
  properties: {
    isVersioningEnabled: true
    deleteRetentionPolicy: { enabled: true, days: retentionDays > 365 ? 365 : retentionDays }
  }
}
resource diag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: blob
  name: 'to-central-logs'
  properties: { workspaceId: logAnalyticsWorkspaceId, logs: [ { categoryGroup: 'audit', enabled: true } ] }
}
