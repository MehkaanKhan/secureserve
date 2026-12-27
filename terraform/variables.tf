variable "subscription_id" {
  description = "Azure subscription ID: az account show --query id -o tsv"
  type        = string
}

variable "location" {
  description = "Azure region. Azure for Students allows only some regions."
  type        = string
  default     = "koreacentral"
}

variable "prefix" {
  description = "Name prefix for every resource"
  type        = string
  default     = "secureserve"
}

variable "vm_size" {
  description = "VM size. B-series capacity varies by region; check with az vm list-skus."
  type        = string
  default     = "Standard_B2ts_v2"
}

variable "admin_username" {
  description = "Linux user for SSH"
  type        = string
  default     = "azureuser"
}

variable "ssh_public_key_path" {
  description = "Path to your SSH public key (never the private key)"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "allowed_ssh_cidr" {
  description = "Only this address may SSH in, e.g. 203.0.113.10/32 (your public IP)"
  type        = string

  validation {
    condition     = can(cidrhost(var.allowed_ssh_cidr, 0)) && var.allowed_ssh_cidr != "0.0.0.0/0"
    error_message = "Use your own IP as a /32, not 0.0.0.0/0."
  }
}

variable "image" {
  description = "Container image that CI pushes after every merge into dev"
  type        = string
  default     = "ghcr.io/mehkaankhan/secureserve-api:dev"
}
