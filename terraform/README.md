# Terraform: SecureServe on Azure

Creates a resource group, virtual network, firewall (NSG), static public IP and
an Ubuntu VM. On first boot the VM installs Docker and runs the API (and
Chroma) from the image CI pushes to GHCR. Every 5 minutes it pulls `:dev`
again, so each merge into `dev` also reaches the cloud VM.

| File | What it does |
|---|---|
| `versions.tf` | Terraform and AzureRM provider versions |
| `variables.tf` | Inputs, with safe defaults |
| `main.tf` | Network, firewall, public IP, VM |
| `cloud-init.yaml` | First-boot setup of the VM |
| `outputs.tf` | Public IP, app URL, SSH command |
| `example.tfvars` | Template for your own `terraform.tfvars` |

## Prerequisites (once)
```bash
winget install Hashicorp.Terraform Microsoft.AzureCLI    # PowerShell
az login
ssh-keygen -t ed25519            # press Enter for the defaults
```

## Deploy
```bash
cd terraform
cp example.tfvars terraform.tfvars
az account show --query id -o tsv     # paste into subscription_id
curl -s https://api.ipify.org; echo   # paste as allowed_ssh_cidr, add /32

terraform init
terraform plan -out tfplan
terraform apply tfplan
```
After 2 to 3 minutes, open the `app_url` output.

## Check the VM
```bash
ssh azureuser@<public_ip>
sudo docker compose -f /opt/secureserve/compose.yml ps
systemctl list-timers secureserve-update.timer
```

## Delete everything (do this after the demo)
```bash
terraform destroy
```

## Notes
- **Cost:** a small B-series VM, the static IP and disk all
  cost a few dollars a month from the $100 credit. Destroy it when not in use.
- **Region errors** (`RequestDisallowedByAzure`): Azure for Students allows only
  some regions. Set `location` in `terraform.tfvars` to another one, such as
  `koreacentral`, `austriaeast`, `denmarkeast`, `germanywestcentral` or `indiasouthcentral` (check yours with `az policy assignment list`).
- **Never commit** `terraform.tfvars`, `*.tfstate` or your private key. All are
  in `.gitignore`.
- **SkuNotAvailable:** B-series capacity varies by region. List usable sizes with
  `az vm list-skus -l <region> --size Standard_B -o table` (Restrictions = None)
  and set `vm_size` in `terraform.tfvars`.
