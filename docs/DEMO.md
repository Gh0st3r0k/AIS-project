# Demonstration

Use separate private browser profiles for different users. Set DEMO=true first.

1. Sign in to AIS Hotel as reception. Bookings 101 and 102 are visible. Switch to AIS Access and back via the footer without entering credentials again.
2. As demo in AIS Access choose End shift. Click Bookings again as reception. The authorized list is empty.
3. Switch reception to AIS Access and request Bookings / Read / 101 with a reason and 180 seconds. As manager open Requests and approve. Refresh Bookings in AIS Hotel. Only 101 appears. Revoke or wait until expiry and refresh. Restore On shift as demo.
4. As policy create a Deny rule for Reception / Bookings / Read / Always. Save, inspect the draft history, use the builder selectors for simulation and submit. Confirm both bookings are still visible. Approve as manager, publish as policy and refresh Bookings. Restore the prior archived version and verify visibility returns.
5. As manager review an employee and check the recorded assignments, shift and grants before deciding. Follow the scoped review below.
6. As auditor open Audit logs, search reception and expand individual decisions. Compare matched identifiers, versions and PEP outcomes. Missing outcomes are unknown. Expand the version to inspect rules archived under the decision’s SHA-256 digest. Older decisions without archived rules show unavailable. Create a finding and recommendation as described below.

## Stage 6 hotel flow

Use only synthetic data. As reception create a Guest profile with an example.org email, then a Room. Record both generated IDs. Create a booking using those IDs and non-overlapping dates. Check in and inspect the occupied room, then check out to release it. An overlapping reservation is rejected. New walk-in profiles have no IAM account. The two linked synthetic guest accounts can inspect their own stays.

As manager create a cleaning task for the new room and assign it to housekeeping. Open Cleaning as that worker in a separate profile. Reassign to housekeeping2 and refresh the first session. Use Staff shifts to change reception availability. Restore the shift afterwards. As finance create an invoice for the booking using integer cents. Mark it paid to simulate settlement. The unpaid action reverses a simulated settlement.

## Policy editor

Use the version history disclosure to edit an existing rule, or add a new rule to a draft. Validity uses local date/time converted to UTC seconds and an exclusive end. Compare versions using the selector above the history. Select rule inputs in the builder and use Save expectation on a draft. Saving another expectation for the same inputs replaces it. Submission and publication rerun these cases in OPA. Unmet expectations produce a conflict.

## Scoped access review and audit report

Open Users to confirm current IAM roles. In Access reviews as manager choose reception and Bookings and create a review. Expand its snapshot of candidate rules and grants. This list cannot predict access outside the evaluated context. Record a justification and choose Keep, Request policy change or Revoke. Revocation needs the number of a current approved grant in scope. Refresh the employee's request list. Change produces a referral without silently rewriting the policy.

As auditor open Audit logs, enter filters for application, user, action, result, outcome or period and click Search. Next and Previous browse all matching stored decisions. Inspect timeline steps and the historical rule version. Compare the decision to the operation outcome. Unknown means the final signal has not been recorded. Attach a finding with a recommendation and refer it to Policies or Access reviews. Open Audit reports to see the preserved evidence. Verify current permissions are unchanged.

## Assigned roles and shift cover

On a fresh demo realm sign in to AIS Hotel as duty. Select Reception to see bookings. Use the footer selector to activate Housekeeping. Bookings are no longer available to that role. The selection applies to one application in one Keycloak session. A single assigned role is used automatically. Explicit denials across assigned roles still apply.

As housekeeping request read access for cleaning task 102 in AIS Access. Approve with manager and refresh Cleaning in AIS Hotel. Revoke the grant and refresh again. Temporary cover of cleaning and incident tasks requires the corresponding active employment role. Roles and grant state are checked at decision time.
