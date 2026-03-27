#!/usr/bin/env python3
"""
Oracle Cloud Ampere Instance Auto-Retry Script
Keeps retrying until capacity is available.
"""

import subprocess
import time
import json
import sys
from datetime import datetime

# ─────────────────────────────────────────────
# Load config from config.json
# ─────────────────────────────────────────────
import pathlib

_config_path = pathlib.Path(__file__).parent / "config.json"
with open(_config_path) as _f:
    _cfg = json.load(_f)

COMPARTMENT_ID = _cfg["compartment_id"]
SUBNET_ID      = _cfg["subnet_id"]
IMAGE_ID       = _cfg["image_id"]
SSH_KEY_PATH   = _cfg["ssh_key_path"]
INSTANCE_NAME  = _cfg["instance_name"]
SHAPE          = _cfg["shape"]
OCPUS          = _cfg["ocpus"]
MEMORY_GB      = _cfg["memory_gb"]
RETRY_INTERVAL = _cfg["retry_interval"]
# ─────────────────────────────────────────────
 
 
def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")
 
 
def read_public_key(path):
    expanded = path.replace("~", str(__import__("pathlib").Path.home()))
    with open(expanded, "r") as f:
        return f.read().strip()
 
 
def try_create_instance():
    try:
        ssh_key = read_public_key(SSH_KEY_PATH)
    except FileNotFoundError:
        log(f"❌ SSH public key not found at {SSH_KEY_PATH}")
        log("   Make sure you've set SSH_KEY_PATH correctly.")
        sys.exit(1)
 
    shape_config = json.dumps({
        "ocpus": float(OCPUS),
        "memoryInGBs": float(MEMORY_GB)
    })
 
    # Get the full availability domain name
    ad_result = subprocess.run([
        "oci", "iam", "availability-domain", "list",
        "--compartment-id", COMPARTMENT_ID,
        "--query", "data[0].name",
        "--raw-output"
    ], capture_output=True, text=True)
    
    availability_domain = ad_result.stdout.strip()
    if not availability_domain:
        log("❌ Could not fetch availability domain. Check your COMPARTMENT_ID.")
        sys.exit(1)
    
    log(f"   Availability Domain: {availability_domain}")
 
    cmd = [
        "oci", "compute", "instance", "launch",
        "--compartment-id", COMPARTMENT_ID,
        "--availability-domain", availability_domain,
        "--shape", SHAPE,
        "--shape-config", shape_config,
        "--subnet-id", SUBNET_ID,
        "--image-id", IMAGE_ID,
        "--display-name", INSTANCE_NAME,
        "--ssh-authorized-keys-file", SSH_KEY_PATH.replace("~", str(__import__("pathlib").Path.home())),
        "--assign-public-ip", "true",
    ]
 
    result = subprocess.run(cmd, capture_output=True, text=True)
 
    if result.returncode == 0:
        data = json.loads(result.stdout)
        instance_id = data["data"]["id"]
        public_ip   = data["data"].get("public-ip", "check console")
        log(f"✅ SUCCESS! Instance created.")
        log(f"   Instance ID : {instance_id}")
        log(f"   Public IP   : {public_ip}")
        return True
    else:
        error = result.stderr.strip()
        if "Out of capacity" in error or "out of host capacity" in error.lower():
            log("⏳ Out of capacity — will retry...")
        elif "timed out" in error.lower() or "timeout" in error.lower() or "RequestException" in error:
            log("⏳ Connection timed out — will retry...")
        else:
            log(f"⚠️  Unexpected error: {error}")
        return False
 
 
def main():
    log("🚀 OCI Ampere Auto-Retry Script Started")
    log(f"   Shape    : {SHAPE} ({OCPUS} OCPUs, {MEMORY_GB} GB RAM)")
    log(f"   Interval : every {RETRY_INTERVAL // 60} minutes")
    log("   Press Ctrl+C to stop.\n")
 
    attempt = 0
    while True:
        attempt += 1
        log(f"Attempt #{attempt}...")
        success = try_create_instance()
        if success:
            log("🎉 Done! You can now SSH into your instance.")
            break
        log(f"   Next retry in {RETRY_INTERVAL // 60} minutes...\n")
        time.sleep(RETRY_INTERVAL)
 
 
if __name__ == "__main__":
    main()