#!/usr/bin/env bash
set -u

# macOS only (uses networksetup). Override the adapter with PANEL_LAN_SERVICE.
SERVICE="${PANEL_LAN_SERVICE:-USB 10/100 LAN}"

SUBNETS=(
  "192.168.0"
  "192.168.1"
  "192.168.4"
  "192.168.10"
  "192.168.100"
  "10.0.0"
  "10.10.10"
  "172.16.0"
)

HOSTS=(
  "1"
  "2"
  "10"
  "50"
  "99"
  "100"
  "101"
  "200"
  "254"
)

PORTS=(
  "22"
  "23"
  "80"
  "443"
  "502"
  "1883"
  "8000"
  "8080"
  "8888"
)

restore_dhcp() {
  echo
  echo "Restoring DHCP on ${SERVICE}..."
  networksetup -setdhcp "${SERVICE}" >/dev/null 2>&1 || true
}

trap restore_dhcp EXIT INT TERM

echo "Probing panel LAN through service: ${SERVICE}"
echo "This temporarily changes only the USB Ethernet adapter config."

for subnet in "${SUBNETS[@]}"; do
  my_ip="${subnet}.250"
  echo
  echo "== Subnet ${subnet}.0/24, local IP ${my_ip} =="
  if ! networksetup -setmanual "${SERVICE}" "${my_ip}" "255.255.255.0" >/dev/null 2>&1; then
    echo "Could not set manual IP for ${SERVICE}. Try running this script with sudo."
    exit 1
  fi
  sleep 2

  for host in "${HOSTS[@]}"; do
    ip="${subnet}.${host}"
    if ping -c 1 -W 300 "${ip}" >/dev/null 2>&1; then
      echo "Host responds to ping: ${ip}"
      for port in "${PORTS[@]}"; do
        if nc -G 1 -z "${ip}" "${port}" >/dev/null 2>&1; then
          echo "  open tcp/${port}"
        fi
      done
    else
      for port in 80 8080 23 502; do
        if nc -G 1 -z "${ip}" "${port}" >/dev/null 2>&1; then
          echo "Host has open tcp/${port}: ${ip}"
        fi
      done
    fi
  done
done

echo
echo "Done."
