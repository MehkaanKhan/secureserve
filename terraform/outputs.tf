output "public_ip" {
  value = azurerm_public_ip.app.ip_address
}

output "app_url" {
  description = "Open /docs or /health. Give the VM 2 to 3 minutes after apply."
  value       = "http://${azurerm_public_ip.app.ip_address}/docs"
}

output "ssh_command" {
  value = "ssh ${var.admin_username}@${azurerm_public_ip.app.ip_address}"
}
