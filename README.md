<p align="center">
  <img src="https://raw.githubusercontent.com/Tuncay-Ayhan/purecharged-ha/main/images/logo.png" alt="PureCharged" width="300">
</p>

# PureCharged - Home Assistant integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![HACS validation](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hacs.yml/badge.svg)](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hacs.yml)
[![Hassfest](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hassfest.yml/badge.svg)](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hassfest.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A Home Assistant custom integration for your **PureCharged** charging account
([my.purecharged.com](https://my.purecharged.com/)). Sign in with your PureCharged
account and Home Assistant shows your charging sessions, energy use, costs and
charge card status.

> ℹ️ **Community integration.** This integration is maintained independently by
> [@Tuncay-Ayhan](https://github.com/Tuncay-Ayhan). It is not made, endorsed or
> supported by PureCharged or VDK. The PureCharged name and logo belong to their
> respective owners and are used here only to identify the service this integration
> connects to.

## ⚠️ Read this first: one login at a time

The integration signs in to PureCharged with its **own session token**. PureCharged
refreshes that token every time you sign in, so the two logins invalidate each other:

- **Do not sign in to [my.purecharged.com](https://my.purecharged.com/) with the same
  account while the integration is running.** Signing in on the website renews the
  token, and the token the integration holds stops working.
- If you did sign in on the website anyway, fix it in Home Assistant:
  **Settings → Devices & services → PureCharged → ⋮ → Reconfigure**, and enter
  your login again.
- If PureCharged rejects the stored login completely (for example after a password
  change), Home Assistant shows a **Reauthenticate** notice. Enter your new password
  there.

*Nederlands: log niet tegelijk in op de PureCharged-website met hetzelfde account als
de integratie gebruikt. Gebeurt dat toch, kies dan bij de integratie
**Opnieuw configureren** en log opnieuw in.*

## Built on E-Flux

PureCharged is not a standalone charging backend. Its dashboard and API run on
**[E-Flux](https://www.e-flux.io/)**, the white-label charge point management and
charge card platform for EV charging. That is what this integration talks to:

- The PureCharged dashboard (`my.purecharged.com`) is a white-label front end of the
  E-Flux platform. Its public page loads its configuration from the E-Flux API
  (`api.e-flux.nl`) and its brand assets from the E-Flux asset storage
  (`e-flux-assets/PureCharged`).
- The integration uses the same REST API as that dashboard: login, account, user,
  charge cards and charging sessions.
- The PureCharged website itself presents PureCharged as part of the **VDK group**.

So data, session fields and billing information follow the E-Flux platform. Other
brands on E-Flux use the same platform but have their own provider ID, so this
integration is for **PureCharged accounts only**.

## Features

- Account, user and charge card status
- Charging sessions: total count, energy (kWh), duration and costs
- Costs including VAT
- Totals per **month** and per **year** (sessions, energy, costs)
- **Last session** details: time, location, operator, energy, duration, cost incl. VAT
- Active (not yet ended) charging sessions
- Session history stored locally in Home Assistant, deduplicated and capped at
  5000 sessions, so statistics keep working beyond what the API returns at once
- Diagnostic sensors: API status, last API update, stored history size, billed usage
- Token is saved after every refresh, so a Home Assistant restart does not need a new login
- If your password is rejected, Home Assistant asks you to sign in again
  (reauthentication) instead of retrying in the background
- Reconfigure flow to renew the login without removing the integration
- English and Dutch translations

Data is refreshed every **5 minutes**. The API returns the latest 100 sessions per
request.

## Sensors

| Group | Sensors |
| --- | --- |
| Account | Account, User, Active users, Active connectors, EVSE controllers, Charging card |
| Totals | Charging sessions, Charging energy, Charging duration, Charging costs, Charging costs incl. VAT |
| Month / year | Charging sessions / energy / costs this month and this year |
| Last session | Last charging session, Last session location, operator, energy, cost incl. VAT, duration |
| Active | Active charging sessions |
| Diagnostic | API status, Last API update, Stored session history, User billed usage, Account billed usage |

Note: the "costs this month" and "costs this year" sensors are the amount **excluding VAT**
as reported by the operator; "Charging costs incl. VAT" and "Last session cost incl. VAT"
include VAT.

## Installation

### HACS custom repository

1. Open HACS → three-dot menu → **Custom repositories**.
2. Add `https://github.com/Tuncay-Ayhan/purecharged-ha`, category **Integration**.
3. Search for **PureCharged**, install it and restart Home Assistant.

Requires Home Assistant 2024.11 or newer.

### Manual

Copy [`custom_components/purecharged`](custom_components/purecharged) to
`<config>/custom_components/purecharged` and restart Home Assistant.

## Setup

1. **Settings → Devices & services → Add integration → PureCharged**.
2. Enter the email address and password of your PureCharged account.

Only one PureCharged account can be configured. The integration has no extra Python
dependencies: it uses the libraries that ship with Home Assistant.

## Troubleshooting

| Problem | Solution |
| --- | --- |
| Sensors became unavailable after you used the PureCharged website | The website login renewed the token. Use **Reconfigure** on the integration. |
| "Reauthenticate" notice | The password was rejected. Enter the current password. |
| Session sensors are empty | The account has no sessions yet, or the sessions endpoint failed. Check the Home Assistant log for `Unable to update charging sessions`. |

For bug reports, please [open an issue](https://github.com/Tuncay-Ayhan/purecharged-ha/issues)
and include the relevant log lines (remove any email addresses first).

## Disclaimer

This integration uses the same web API as the PureCharged dashboard. It is not an
official API, so it can change without notice. Use at your own risk.

## License

MIT license, see [LICENSE](LICENSE).
