---
title: Password and Account Security Policy
category: IT
owner: IT Security
effective: 2026-01-01
---

# Password and Account Security Policy

All Northwind Labs systems use single sign-on (SSO) with your company account. This policy sets the rules for passwords, multi-factor authentication and account lockouts.

## Password requirements

- Minimum length of **14 characters**, or a passphrase of at least 4 words.
- Must not contain your name, username, or the word "Northwind".
- Passwords expire every **180 days**. You cannot reuse any of your last 10 passwords.
- Never share your password with anyone, including IT staff. IT will never ask for your password.

## Multi-factor authentication (MFA)

MFA is mandatory for all accounts. Use the **Microsoft Authenticator** app or a hardware security key. SMS codes are allowed only as a temporary backup. If you change phones, re-register MFA at the self-service portal before wiping the old device.

## Resetting a forgotten password

1. Go to the self-service password reset portal at **https://passwordreset.northwindlabs.example**.
2. Enter your work email and verify with your registered MFA method.
3. Choose a new password that meets the requirements above.
4. Sign out of and back in to all devices, including your phone mail app and the VPN client.

If you cannot complete MFA verification (for example, you lost your phone), raise an IT ticket. The service desk verifies your identity over a video call before resetting your account.

## Account lockout

Accounts are **locked for 30 minutes after 5 failed sign-in attempts**. Wait 30 minutes or reset your password through the self-service portal. Repeated lockouts are investigated by IT Security as a possible attack.

## Reporting a compromised account

If you suspect your account or password is compromised, reset your password immediately and report it as a **P1 security incident** by raising an IT ticket or calling the IT hotline at extension 4357 (HELP).
