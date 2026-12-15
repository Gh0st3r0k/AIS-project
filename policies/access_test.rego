package ais_test
import rego.v1
import data.ais.result

rule := {"key":"A","role":"staff","resource":"room","action":"read","effect":"permit","condition":"shift"}
grant := {"user":"a","resource":"room","id":"101","action":"read","start":1,"end":10,"status":"approved"}
base := {"user":"a","roles":["staff"],"resource":"room","action":"read","id":"101","rules":[rule],"now":5,"grants":[]}
test_missing if { not result.decision with input as base }
test_shift if { result.decision with input as base with input.shift as true }
test_temporary if { result.decision with input as base with input.grants as [grant] }
test_expired if { not result.decision with input as base with input.grants as [grant] with input.now as 10 }
test_scope if { not result.decision with input as base with input.grants as [grant] with input.id as "102" }
test_override if {
 deny := object.union(rule,{"effect":"deny","key":"D"})
 not result.decision with input as base with input.rules as [rule,deny] with input.shift as true with input.grants as [grant]
}
test_rule_interval if {
 dated := object.union(rule,{"validFrom":5,"validUntil":6})
 result.decision with input as base with input.shift as true with input.rules as [dated]
 not result.decision with input as base with input.shift as true with input.rules as [dated] with input.now as 6
}
test_revocation if {
 revoked := object.union(grant,{"status":"revoked"})
 not result.decision with input as base with input.grants as [revoked]
}
test_inactive_role if { not result.decision with input as base with input.shift as true with input.active as "guest" }
test_inactive_deny_still_blocks if {
 deny := object.union(rule,{"effect":"deny","role":"other"})
 not result.decision with input as base with input.shift as true with input.active as "staff" with input.roles as ["staff","other"] with input.rules as [rule,deny]
}
test_task_delegation if {
 g := object.union(grant,{"resource":"cleaning"})
 not result.decision with input as base with input.resource as "cleaning" with input.grants as [g]
 result.decision with input as base with input.resource as "cleaning" with input.grants as [g] with input.roles as ["housekeeping"]
}
test_grant_navigation_scope if {
 enter := object.union(rule,{"resource":"hotel-session","action":"enter","condition":"always"})
 scope := object.union(base,{"action":"enter","active":"staff","resource":"hotel-session","rules":[enter],"grants":[grant]})
 ["room","read"] in result.hints with input as scope
 count(result.hints)==0 with input as scope with input.now as 10
}

test_portal_ownership if {
 broad := object.union(rule,{"resource":"stay","condition":"always"})
 deny := object.union(broad,{"key":"ownership","effect":"deny","condition":"notOwner"})
 temporary := object.union(grant,{"resource":"stay"})
 portal := object.union(base,{"resource":"stay","rules":[broad,deny],"grants":[temporary]})
 not result.decision with input as portal
 not result.decision with input as portal with input.owner as "b"
 result.decision with input as portal with input.owner as "a"
}

test_visible_before_pagination if {
 assigned := object.union(rule,{"condition":"assigned"})
 scope := object.union(base,{"owners":{"101":"b","102":"a","103":"b"},"rules":[assigned]})
 data.ais.listing.visible == {"102"} with input as scope
 deny := object.union(assigned,{"effect":"deny","key":"D"})
 count(data.ais.listing.visible)==0 with input as scope with input.rules as [assigned,deny] with input.grants as [object.union(grant,{"id":"102"})]
}
