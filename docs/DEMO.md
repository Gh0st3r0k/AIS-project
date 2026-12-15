# Demonstration

Use separate private browser profiles for different users. Set DEMO=true first.

1. Sign in to AIS Hotel as reception. Bookings 101 and 102 are visible. Switch to AIS Access and back via the footer without entering credentials again.
2. As demo in AIS Access choose End shift. Click Bookings again as reception. The authorized list is empty.
3. Switch reception to AIS Access and request Bookings / Read / 101 with a reason and 180 seconds. As manager open Requests and approve. Refresh Bookings in AIS Hotel. Only 101 appears. Revoke or wait until expiry and refresh. Restore On shift as demo.
4. As policy create a Deny rule for Reception / Bookings / Read / Always. Save, inspect the draft history, use the builder selectors for simulation and submit. Confirm both bookings are still visible. Approve as manager, publish as policy and refresh Bookings. Restore the prior archived version and verify visibility returns.
5. Manager can record a review note on Requests. Full entitlement review is outstanding.
6. As auditor open Audit logs, search reception and expand individual decisions. Compare matched identifiers, versions and PEP outcomes. Missing outcomes are unknown. This checkpoint does not generate formal audit reports.
