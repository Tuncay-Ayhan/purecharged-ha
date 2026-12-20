<p align="center">
  <img src="https://raw.githubusercontent.com/Tuncay-Ayhan/purecharged-ha/main/images/logo.png" alt="PureCharged" width="300">
</p>

# PureCharged - Home Assistant integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Release](https://img.shields.io/github/v/release/Tuncay-Ayhan/purecharged-ha)](https://github.com/Tuncay-Ayhan/purecharged-ha/releases)
[![HACS validation](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hacs.yml/badge.svg)](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hacs.yml)
[![Hassfest](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hassfest.yml/badge.svg)](https://github.com/Tuncay-Ayhan/purecharged-ha/actions/workflows/hassfest.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Tuncay-Ayhan&repository=purecharged-ha&category=integration)

A Home Assistant integration for your **PureCharged** charging account
([my.purecharged.com](https://my.purecharged.com/)). Sign in with your PureCharged
account and Home Assistant shows your charging sessions, energy use, costs and
charge card status.

| | |
| --- | --- |
| Service | PureCharged ([my.purecharged.com](https://my.purecharged.com/)) |
| Platform behind it | [E-Flux](https://www.e-flux.io/) |
| Integration type | Cloud polling, every 5 minutes |
| Home Assistant | 2024.11 or newer |
| Extra Python packages | None |
| Languages | English, Dutch |
| Maintainer | [@Tuncay-Ayhan](https://github.com/Tuncay-Ayhan) |

> ℹ️ **Independent integration.** This integration is maintained by
> [@Tuncay-Ayhan](https://github.com/Tuncay-Ayhan). It is not made, endorsed or
> supported by PureCharged, VDK or E-Flux. The PureCharged name and logo belong to
> their respective owners and are used here only to identify the service this
> integration connects to.

## ⚠️ Read this first: one login at a time

The integration signs in to PureCharged with its **own session token**. PureCharged
renews that token every time you sign in, so the integration and the website
invalidate each other's login:

- **Do not sign in to [my.purecharged.com](https://my.purecharged.com/) with the same
  account while the integration is running.** Signing in on the website renews the
  token, and the token the integration holds stops working.
- If you signed in on the website anyway, fix it in Home Assistant:
  **Settings → Devices & services → PureCharged → ⋮ → Reconfigure**, and enter
  your login again.
- If PureCharged rejects the stored login completely (for example after a password
  change), Home Assistant shows a **Reauthenticate** notice. Enter your new password
  there.

Tip: if you want to use the website and Home Assistant side by side, ask PureCharged
whether a second account is possible for the integration.

*Nederlands: log niet tegelijk in op de PureCharged-website met hetzelfde account als
de integratie gebruikt. Gebeurt dat toch, kies dan bij de integratie
**Opnieuw configureren** en log opnieuw in.*

## Built on E-Flux

PureCharged is not a standalone charging backend. Its dashboard and API run on
**[E-Flux](https://www.e-flux.io/)**, the charge point management and charge card
platform for EV charging, operated from Amsterdam by Road
([e-flux.io](https://www.e-flux.io/) links to [road.io](https://road.io/)). E-Flux
provides charge point management, billing and settlement, roaming and charge cards to
many brands. PureCharged is one of them.

What that means for this integration:

- The PureCharged dashboard (`my.purecharged.com`) is a front end of the E-Flux
  platform, and the integration talks to the same REST API as that dashboard
  (`api.e-flux.nl`): login, account, user, charge cards and charging sessions.
- Data, session fields and billing information follow the E-Flux platform.
- Every brand on E-Flux has its own provider ID. This integration uses the PureCharged
  provider, so it is for **PureCharged accounts only**.

## Status

Built and tested against a live PureCharged account. Other account types (for example
accounts with several charge cards or business accounts) are untested. Reports are
welcome via [issues](https://github.com/Tuncay-Ayhan/purecharged-ha/issues).

## Features

- User and charge card status
- Your share of the billed usage compared to a fair share per user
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
- Reconfigure refuses a different account, so your history is never mixed up
- English and Dutch translations

Data is refreshed every **5 minutes**. The API returns the latest 100 sessions per
request.

## Sensors

Only data that belongs to **you** (the signed-in user) is exposed. Account-wide
numbers such as the company name, active users, connectors and EVSE controllers of
the whole account are not created as entities.

| Group | Sensors |
| --- | --- |
| User | User, Charging card |
| Totals | Charging sessions, Charging energy, Charging duration, Charging costs, Charging costs incl. VAT |
| Month / year | Charging sessions / energy / costs this month and this year |
| Last session | Last charging session, Last session location, operator, energy, cost incl. VAT, duration |
| Today | User billed usage today, Charging sessions / energy / costs today |
| Active | Active charging sessions |
| Your share | My share of usage (%), Fair share per user (%), Share difference (%), Share compared to fair share (%), Other users usage (EUR) |
| Diagnostic | API status, Last API update, Stored session history, User billed usage |

The **share sensors** replace the template helpers you would otherwise build by hand.
"My share of usage" is your billed usage divided by the billed usage of the whole
account, "Fair share per user" is 100% divided by the number of active users, and
"Share difference" is the gap between the two in percentage points. The account totals
are only used inside these calculations and are not shown as entities.

The **today** sensors replace the daily Utility Meter helpers: "User billed usage today" is the
billed usage added since midnight. It counts from the moment the integration is installed,
because PureCharged only reports the running month. If you do not want a sensor, disable it
under **Settings → Devices & services → Entities**.

Note: the "costs this month" and "costs this year" sensors are the amount **excluding VAT**
as reported by the operator; "Charging costs incl. VAT" and "Last session cost incl. VAT"
include VAT.

If you upgrade from 1.0.x, the removed account-wide sensors are cleaned up
automatically.

## Installation

### HACS custom repository (recommended)

1. Open HACS → three-dot menu → **Custom repositories**
   (or use the button at the top of this page).
2. Add `https://github.com/Tuncay-Ayhan/purecharged-ha`, category **Integration**.
3. Search for **PureCharged**, install it and restart Home Assistant.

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
| "Different PureCharged account" when reconfiguring | Use the account the integration was set up with, or remove the integration and add it again. |
| Session sensors are empty | The account has no sessions yet, or the sessions endpoint failed. Check the Home Assistant log for `Unable to update charging sessions`. |

For bug reports, please [open an issue](https://github.com/Tuncay-Ayhan/purecharged-ha/issues)
and include the relevant log lines (remove any email addresses first).

## Disclaimer

This integration uses the same web API as the PureCharged dashboard. It is not a
documented public API, so it can change without notice. Use at your own risk.

## Credits and license

- PureCharged and E-Flux are the services this integration connects to. Names and
  logos belong to their respective owners.
- Maintained by [Tuncay Ayhan](https://github.com/Tuncay-Ayhan).

MIT license, see [LICENSE](LICENSE).
