# OCI Ampere Auto-Retry

Auto-retries Oracle Cloud Ampere VM creation until capacity is available.

## Prerequisites
1. Install OCI CLI: `brew install oci-cli`
2. Configure CLI: `oci setup config`
3. Add the generated public key to Oracle Console:
   - Profile (top right) → User Settings → API Keys → Add API Key → Paste Public Key
   - Paste contents of `~/.oci/oci_api_key_public.pem`

## Getting Config Values

### `compartment_id`
```bash
cat ~/.oci/config | grep tenancy
```
Copy the value after `tenancy=` — it starts with `ocid1.tenancy.oc1..`

### `subnet_id`
```bash
oci network subnet list \
  --compartment-id <your-compartment-id> \
  --all \
  --query "data[*].{Name:\"display-name\", ID:id}" \
  --output table
```
Copy the OCID of your **public subnet**.

### `image_id`
```bash
oci compute image list \
  --compartment-id <your-compartment-id> \
  --all \
  --query "data[?contains(\"display-name\",'aarch64')].{Name:\"display-name\", ID:id}" \
  --output table
```
Pick the latest **Canonical-Ubuntu-22.04-Minimal-aarch64** image and copy its OCID.

### `ssh_key_path`
Generate a dedicated SSH key pair for your VM:
```bash
ssh-keygen -t ed25519 -f ~/.ssh/oci_instance
```
Set `ssh_key_path` to `~/.ssh/oci_instance.pub` (the public key).

You'll use the private key to SSH into your VM later:
```bash
ssh -i ~/.ssh/oci_instance ubuntu@<YOUR_VM_PUBLIC_IP>
```

## Setup
1. Copy config: `cp config.example.json config.json`
2. Fill in your values in `config.json`
3. Run: `python3 oci_retry.py`
