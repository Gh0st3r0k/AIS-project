package ais
import rego.v1

condition("always") if { true }
condition("shift") if { input.shift == true }
condition("assigned") if { input.owner == input.user }

matches contains r if {
 some r in input.rules
 r.role in input.roles
 r.resource == input.resource
 r.action == input.action
 condition(r.condition)
 valid(r)
}
blocked if { some r in matches; r.effect == "deny" }
grant if {
 some g in input.grants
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
result := {"decision":allow,"reason":reason,"matched":[r.key | some r in matches]}

condition("assignedShift") if { input.shift == true; input.owner == input.user }
valid(r) if {
 object.get(r,"validFrom",0) <= object.get(input,"now",0)
 object.get(input,"now",0) < object.get(r,"validUntil",253402300800)
}
