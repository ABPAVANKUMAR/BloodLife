# BloodLife Controlled Pilot Operations

## Pilot Classification

BloodLife is suitable only for **controlled testing** with approved synthetic accounts and supervised administrators. It is not a clinical emergency service and does not guarantee donor availability, donation, transfusion, or compatibility beyond the implemented red-blood-cell ABO/Rh rules.

Hospitals and licensed blood banks remain responsible for clinical screening, eligibility, blood type confirmation, laboratory procedures, and transfusion decisions.

## Test Accounts

Use synthetic accounts only:

- One test administrator
- One test requester
- One test donor
- Optional second test donor for privacy and concurrency checks
- Optional unrelated test requester/donor for unauthorized-access checks

Use example-domain addresses and non-real patient references. Do not enter real patient names, medical records, phone numbers, or exact residential locations.

## Administrator Operating Procedure

1. Verify the administrator identity through the organization's normal access process.
2. Review the account approval queue.
3. Review registration details, account risk signals, and email-review evidence.
4. Request missing information where needed.
5. Approve, reject, suspend, or restore accounts only with a meaningful audit reason.
6. Review abuse/fraud reports and record the resolution or dismissal.
7. For donation reports, compare requester confirmation with donor evidence and hospital/blood-bank records supplied by the pilot coordinator.
8. Approve or reject certificates only after the two-stage donation confirmation workflow is complete.
9. Revoke a certificate only for a documented reason; verify public status hides the revocation reason.
10. Review account and donation audit history for every sensitive action.

Administrators cannot view passwords or authentication tokens through BloodLife. Password recovery is administrator-assisted and must use a separately verified contact channel.

## Privacy Incident Response

1. Stop the affected workflow.
2. Preserve audit history and relevant error records.
3. Restrict exposed access where possible.
4. Notify the pilot incident owner.
5. Determine whether a profile, request, report, notification, or certificate exposed private data.
6. Revoke active sessions or suspend the account if needed.
7. Remove or correct the unsafe record through the normal database-approved procedure.
8. Document resolution and verify public/privacy behavior again.

Do not send private details into chat, screenshots, issue descriptions, or public test records.

## Controlled Pilot Checklist

- [ ] Confirm test administrator and test accounts are approved.
- [ ] Confirm pending accounts cannot access protected workflows.
- [ ] Confirm donor profile fields and availability controls work.
- [ ] Confirm discovery consent is explicit.
- [ ] Confirm emergency and scheduled request validation.
- [ ] Confirm duplicate active requests are blocked.
- [ ] Confirm red-blood-cell matching and compatible/unavailable donor behavior.
- [ ] Confirm contact details remain hidden before acceptance.
- [ ] Confirm acceptance exchange unlocks only for participants.
- [ ] Confirm unrelated users receive 403 responses.
- [ ] Confirm cancellation requires a reason.
- [ ] Confirm expired requests close and cannot be accepted.
- [ ] Confirm requester and donor reject/withdraw behavior.
- [ ] Confirm requester donation confirmation.
- [ ] Confirm administrator verification queue and certificate issuance.
- [ ] Confirm PDF opens and contains a working in-repository verification URL in the QR code.
- [ ] Confirm invalid verification codes are rejected.
- [ ] Confirm revoked certificates show revoked status without a public reason.
- [ ] Confirm report creation and administrator resolution.
- [ ] Confirm notification read/unread status and preferences.
- [ ] Confirm responsive desktop, tablet and mobile layouts.
- [ ] Confirm no real personal information exists in test accounts or reports.

## Backup and Recovery

For SQLite pilots, use the existing SQLite online backup script or a separately verified filesystem snapshot process. Keep backup archives outside the application repository and restrict access.

For PostgreSQL deployments, use the hosting provider's verified backup, snapshot, or Point-in-Time Recovery procedure. The application backup endpoint does not execute an unmanaged PostgreSQL backup.

Before restoration:

1. Stop writes or route the application into maintenance mode.
2. Record the current commit and migration state.
3. Restore into an isolated staging database.
4. Run migrations and smoke tests.
5. Verify account, request, participation, certificate, and notification counts.
6. Switch traffic only after pilot incident owners approve.

## Rollback Procedure

1. Stop new pilot registrations or requests if the issue affects safety.
2. Preserve logs and database audit history.
3. Stop application traffic to the affected instance.
4. Return to the previous verified preview commit.
5. Restore only an isolated or approved snapshot if a database change requires it.
6. Run health, authentication, authorization, certificate, and matching smoke tests.
7. Re-enable pilot traffic gradually.

No rollback should delete or overwrite real user records without explicit data-owner approval.

## Certificate Verification During Controlled Pilot

The PDF is real generated PDF output and contains a QR code whose encoded URL is built from the configured frontend public-verification route.

Physical phone scanning and a hosted browser verification flow require the controlled pilot environment. Until those checks are performed, this document does not claim external QR scanning or hosted browser verification has succeeded.

## Remaining Technical Limits

- Plasma, platelet and whole-blood matching are not implemented.
- Independent phone/email ownership verification is not implemented.
- SMS, push and SMTP delivery are not implemented.
- Real-time guarantee language must not be used for database notifications.
- BloodLife does not replace hospital or blood-bank screening and clinical judgment.
