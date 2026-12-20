# Changelog

## 1.4.2

- Total time is rounded to four decimals of an hour, so converting it back to seconds matches the
  website to the second.
- Small clean-ups in the README and code comments.

## 1.4.1

- New sensor **Billed others today**: billed usage of the other users added today (same method as Billed today).

## 1.4.0

- Clearer sensor names: Total sessions, Total energy, Total time, Total costs, Billed this month,
  Billed today, Share mine, Share fair, Share difference, Share vs fair,
  Billed others this month, User name, Card status, Stored sessions.
- Total time is now in hours (for example 74.14 h) instead of seconds, with an attribute
  `formatted` such as "3 d 2 h 8 min". Home Assistant may show a one-time statistics unit repair
  for this sensor; choose to update the unit.
- Unique IDs are unchanged, so history is kept. Existing entity IDs stay the same until you reset
  them in the entity settings.

## 1.3.4

- PureCharged answers a blocked login with HTTP 401 and the code TOO_MANY_ATTEMPTS, including how
  many minutes to wait. The integration now reads that, waits exactly that long and shows the
  minutes in the setup, Reauthenticate and Reconfigure screens.
- The wait is remembered per account, so a restart, a new setup or Reconfigure does not try again too early.

## 1.3.3

- The log now shows exactly what PureCharged answers when a login is not accepted (HTTP status and
  the first part of the reply), so a wrong "too many attempts" message can be traced.
- A blocked login is only recognised from HTTP 429 or a reply that says so, not from general
  "try again later" wording.

## 1.3.2

- Fixed: too many logins. When the token expired, three requests each signed in at the same time,
  which also signed you out of the website. PureCharged then blocked the account for a while
  ("Te veel inlogpogingen") and the integration asked to reauthenticate. Now only one login runs
  at a time, a renewed token is reused, and a failing sessions request no longer triggers a login.
- When PureCharged blocks logins, the integration waits 30 minutes instead of trying again, and
  setup shows a clear "too many attempts" message.

## 1.3.1

- Fixed: the session totals were always empty. The integration now reads the same data as
  "My usage" on the PureCharged website, so these sensors return: Charging sessions, Charging
  energy, Charging duration and Charging costs.

## 1.3.0

- Slimmer sensor set. Removed: Last charging session, Last session cost incl. VAT, duration,
  energy and operator, Charging sessions this year, Charging energy (total, month, year),
  Charging duration, Charging costs (total, incl. VAT, month, year), Charging energy today and
  Charging costs today. Existing entities are removed automatically.
- Also removed all session sensors: Charging sessions (total, this month, today), Active charging
  sessions and Last session location.
- Kept: user and card status, billed usage today, the share sensors and the diagnostic sensors.

## 1.2.0

- New "today" sensors: User billed usage today, Charging sessions today, Charging energy today,
  Charging costs today. They replace daily Utility Meter helpers.

## 1.1.0

- Only user related sensors remain. Removed: Account, Account billed usage, Active users,
  Active connectors, EVSE controllers. Existing entries are removed automatically.
- New share sensors: My share of usage, Fair share per user, Share difference, Share
  compared to fair share, Other users usage.
- The account name is no longer added as an attribute on every sensor.

## 1.0.1

- Reconfigure now refuses a login from a different PureCharged account.
- Entries created by older versions are migrated automatically.
- README: E-Flux background, one-login-at-a-time warning, troubleshooting.

## 1.0.0

- First public release: account, charge card and charging session sensors, month and
  year totals, last session details, local session history, reauthentication and
  reconfigure flow, English and Dutch translations.
