modules = ["booking", "room", "cleaning", "invoice", "incident", "stay"]
roles = "guest reception housekeeping maintenance finance manager policy auditor it demo".split()
records = {}
for module, status, owner in zip(
    modules,
    ["reserved", "available", "open", "unpaid", "open", "reserved"],
    ["guest", "", "housekeeping", "", "maintenance", "guest"],
):
    for i in [1, 2]:
        key = str(100 + i)
        records[module + key] = dict(
            id=key,
            resource=module,
            status=status,
            owner=owner
            + ("2" if i == 2 and owner in ["guest", "housekeeping"] else ""),
            revision=1,
        )

rules = []


def add(role, resources, actions, condition="always"):
    for resource in resources.split():
        for action in actions.split():
            rules.append(
                dict(
                    key=str(len(rules) + 1),
                    role=role,
                    resource=resource,
                    action=action,
                    condition=condition,
                    effect="permit",
                )
            )


add("reception", "booking room", "read update", "shift")
add("housekeeping", "cleaning", "read update", "assigned")
add("guest", "stay", "read", "assigned")
add("maintenance", "incident", "read update", "assigned")
add("finance", "invoice", "read update", "shift")
add("manager", "booking room cleaning incident", "read")
add("manager", "cleaning incident", "update")
bootstrap = []
for role in roles:
    actions = ["request", "own"] if role in roles[:6] else []
    if role in ["policy", "manager", "auditor"]:
        actions += ["registry", "events", "governance"]
    if role == "auditor":
        actions += ["finding"]
    if role == "policy":
        actions += ["draft", "submit", "publish", "rollback", "simulate"]
    if role == "manager":
        actions += ["approve", "reject", "revoke", "review"]
    if role == "demo":
        actions += ["demo"]
    for action in actions:
        bootstrap.append(
            dict(
                key="admin-" + role + "-" + action,
                role=role,
                action=action,
                resource="control",
                condition="always",
                effect="permit",
            )
        )

# Extend the initial catalog without mutating already published snapshots.
modules.extend(["profile", "roster"])
extension_start = len(rules)
add("reception", "profile", "read update", "shift")
add("reception", "profile booking room", "create edit", "shift")
add("manager", "roster", "read update")
add("manager", "incident cleaning", "create edit")
add("finance", "invoice", "create edit", "shift")
extensions = rules[extension_start:]
del rules[extension_start:]
for rule in extensions:
    rule["key"] = "hotel-" + rule["key"]

for role in roles:
    for resource in ["hotel-session", "control"]:
        bootstrap.append(
            dict(
                key=f"activate-{resource}-{role}",
                role=role,
                resource=resource,
                action="activate",
                condition="selfRole",
                effect="permit",
            )
        )

# Entry is evaluated independently for each OIDC client.
for role in roles:
    for resource in ["control", "hotel-session"]:
        if resource == "hotel-session" and role not in roles[:6]:
            continue
        bootstrap.append(
            dict(
                key=f"enter-{resource}-{role}",
                role=role,
                resource=resource,
                action="enter",
                condition="always",
                effect="permit",
            )
        )
bootstrap.append(
    dict(
        key="it-services",
        role="it",
        resource="control",
        action="services",
        condition="always",
        effect="permit",
    )
)

# In the guest portal, a temporary grant or a broad permit cannot defeat ownership.
for role in roles:
    extensions.append(
        dict(
            key=f"stay-owner-{role}",
            role=role,
            resource="stay",
            action="read",
            condition="notOwner",
            effect="deny",
        )
    )
