---
title: VPN and Remote Access Policy
category: IT
owner: IT Operations
effective: 2026-01-01
---

# VPN and Remote Access Policy

This policy explains how to connect securely to Northwind Labs systems from outside the office.

## When the VPN is required

The VPN is required to access internal systems such as the HR portal, internal Git servers, staging environments and finance tools. SaaS applications behind SSO (email, Slack, Google Drive) can be used without the VPN.

## Setting up the VPN

1. Install the **GlobalProtect** client from the Self Service app (macOS) or Software Center (Windows).
2. Enter the portal address **vpn.northwindlabs.example**.
3. Sign in with your SSO credentials and approve the MFA prompt.
4. Keep the client connected while working with internal systems.

## Troubleshooting

- If the VPN does not connect, check your internet connection and restart the GlobalProtect client.
- If you see "authentication failed", your password may have expired. Reset it at the self-service password portal and try again.
- VPN sessions disconnect automatically after **12 hours**. Reconnect to continue.
- If the problem continues, raise an IT ticket with a screenshot of the error.

## Rules for remote access

- Use only company-managed devices to connect to the VPN. Personal devices are blocked.
- Do not use public Wi-Fi without the VPN connected.
- Split tunnelling is disabled: all traffic goes through the VPN while connected.
