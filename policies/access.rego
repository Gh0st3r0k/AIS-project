package ais
import rego.v1

condition("always") if { true }
condition("shift") if { input.shift == true }
condition("assigned") if { input.owner == input.user }

matches contains r if {
 some r in input.rules
 r.role in input.roles
 role_scope(r)
 r.resource == input.resource
 r.action == input.action
 condition(r.condition)
 valid(r)
}
blocked if { some r in matches; r.effect == "deny" }
grant if {
 some g in input.grants
 valid_grantee
 g.user == input.user
 g.resource == input.resource
 g.id == input.id
 g.action == input.action
 g.status == "approved"
 g.start <= input.now
 input.now < g.end
}
default allow := false
allow if { not blocked; some r in matches; r.effect == "permit" }
allow if { not blocked; grant }
reason := "explicit" if blocked else := "temporary" if grant else := "matched" if allow else := "default"
result := {"hints":hints,"decision":allow,"reason":reason,"matched":[r.key | some r in matches]}

condition("assignedShift") if { input.shift == true; input.owner == input.user }
valid(r) if {
 object.get(r,"validFrom",0) <= object.get(input,"now",0)
 object.get(input,"now",0) < object.get(r,"validUntil",253402300800)
}

# A role can be activated only when UserInfo still contains the requested role.
condition("selfRole") if { input.id in input.roles }
role_scope(r) if { r.effect == "deny" }
role_scope(r) if { r.action == "activate"; input.id == r.role }
role_scope(r) if { r.action != "activate"; r.role == object.get(input,"active",r.role) }

delegation_role := {"cleaning":"housekeeping","incident":"maintenance"}
valid_grantee if {
 not delegation_role[input.resource]
 object.get(input,"active","single") != ""
}
valid_grantee if {
 target := delegation_role[input.resource]
 target in input.roles
 object.get(input,"active",target) == target
}

# Navigation is only a list of candidate actions. Individual records still require evaluation.
hints contains [r.resource, r.action] if {
 input.action == "enter"
 allow
 some r in input.rules
 r.role == input.active
 r.effect == "permit"
 r.action in {"read","update","create","edit"}
 valid(r)
}
hints contains [g.resource, g.action] if {
 input.action == "enter"
 allow
 some g in input.grants
 g.user == input.user
 g.status == "approved"
 g.start <= input.now
 input.now < g.end
 valid_grantee with input.resource as g.resource
}

# Missing ownership evidence must never unlock another guest's stay.
condition("notOwner") if { not condition_owner }
condition_owner if { input.owner == input.user; input.owner != "" }

# One trusted ownership snapshot, same allow predicate as a direct read per ID.
visible contains id if {
 some id, owner in input.owners
 allow with input.id as id with input.owner as owner
}
listing := {"decision": count(visible) > 0, "visible": visible, "reason": "collection", "matched": []}
