<script setup lang="ts">
import Governance from "./Governance.vue";
import HotelRecords from "./HotelRecords.vue";
import { ref, computed, reactive, watch } from "vue";
import { useI18n } from "vue-i18n";
import type Keycloak from "keycloak-js";
import {
  ShieldCheck,
  Hotel,
  LogOut,
  Layers,
  ArrowLeftRight,
  Search,
} from "lucide-vue-next";
const { kc, admin, session } = defineProps<{
  kc: Keycloak;
  admin: boolean;
  session: {
    roles: string[];
    active: string;
    demo: boolean;
    allowed: boolean;
    capabilities: Record<string, string[]>;
  };
}>();
const { locale, t } = useI18n();
const theme = ref(localStorage.theme || "system");
watch(
  theme,
  (v) => (document.documentElement.dataset.theme = localStorage.theme = v),
);
watch(
  locale,
  (v) => (localStorage.locale = document.documentElement.lang = v),
  { immediate: true },
);
const has = (r: string) => session.active === r;
const manage = has("manager"),
  author = has("policy"),
  inspect = manage || author || has("auditor");
const modules = [
  "booking",
  "room",
  "cleaning",
  "invoice",
  "incident",
  "stay",
  "profile",
  "roster",
];
const mine = modules.filter((module) => session.capabilities[module]?.length);
const nav = !session.allowed
  ? []
  : admin
    ? inspect
      ? [
          "policies",
          ...(manage ? ["requests"] : []),
          "events",
          "dashboard",
          "users",
          "reviews",
          "reports",
        ]
      : has("it")
        ? ["dashboard"]
        : has("demo")
          ? ["demo"]
          : ["requests"]
    : [...new Set(mine)];
const demoEnabled = ref(false);
const page = ref(nav[0] || "denied"),
  search = ref(""),
  error = ref(""),
  busy = ref(false),
  notice = ref("");
watch(locale, () => {
  notice.value = "";
  error.value = "";
});
const data = ref<any>({ versions: [], grants: [] }),
  rows = ref<any[]>([]);
const current = computed(() => data.value.versions[data.value.active - 1]);
const rules = computed<any[]>(() => current.value?.rules || []);
const pending = computed(
  () => data.value.versions.filter((v: any) => v.status === "pending").length,
);
const filter = (list: any[]) =>
  list.filter((r) =>
    JSON.stringify(r).toLowerCase().includes(search.value.toLowerCase()),
  );
const controls: Record<string, string[]> = {
  role: [
    "guest",
    "reception",
    "finance",
    "housekeeping",
    "maintenance",
    "manager",
  ],
  resource: modules,
  action: ["read", "update", "create", "edit"],
  condition: ["always", "assigned", "shift", "assignedShift"],
  effect: ["permit", "deny"],
};
const rule = reactive<Record<string, string>>(
  Object.fromEntries(Object.entries(controls).map(([k, v]) => [k, v[0]])),
);
const actions = computed(() => session.capabilities[page.value] || []);
const historical = reactive<Record<string, any[] | null>>({});
async function bundle(event: Event, digest: string) {
  if (!(event.target as HTMLDetailsElement).open || digest in historical)
    return;
  try {
    historical[digest] = await api("bundles/" + digest);
  } catch {
    historical[digest] = null;
  }
}
const refresh = ref(0);
function saveRecord(key: string, body: object, method: string) {
  run(async () => {
    await api("records/" + page.value + "/" + key, body, method);
    refresh.value++;
    notice.value = t("completed");
    await load();
  });
}
const form = reactive({
  rule,
  reason: "",
  id: "101",
  seconds: 60,
  shift: true,
  assigned: true,
});
const edit = ref(false);
const date = (n: number) => new Date(n * 1000).toLocaleString(locale.value);
async function api(path: string, body?: object, method = "POST") {
  try {
    await kc.updateToken(25);
  } catch {
    throw Error(t("authError"));
  }
  const response = await fetch(
    "/api/" + (admin ? "pap-service" : "hotel-api") + "/" + path,
    {
      method: body ? method : "GET",
      headers: {
        Authorization: "Bearer " + kc.token,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    },
  );
  if (response.status === 401) {
    sessionStorage.setItem(import.meta.env.BASE_URL, page.value);
    await kc.login({ redirectUri: locationOrigin() });
    return;
  }
  if (!response.ok)
    throw Error(
      response.status === 403
        ? t("denied") + " " + (await response.json()).detail
        : t(
            response.status === 409
              ? "conflict"
              : response.status === 422
                ? "invalid"
                : "unavailable",
          ),
    );
  if (response.headers.has("X-Total-Count"))
    total.value = Number(response.headers.get("X-Total-Count"));
  return response.json();
}
async function run(task: () => Promise<void>) {
  busy.value = true;
  error.value = "";
  notice.value = "";
  try {
    await task();
  } catch (e) {
    error.value =
      e instanceof Error && !(e instanceof TypeError)
        ? e.message
        : t("unavailable");
  } finally {
    busy.value = false;
  }
}
const info = ref<any>();
const governancePages = ["dashboard", "users", "reviews", "reports"];
const criteria = reactive({
  user: "",
  app: "",
  action: "",
  result: "",
  outcome: "",
  from: "",
  until: "",
});
const events = rows;
const total = ref(0),
  position = ref(1),
  size = 25;
let applied = "";
function applyFilters() {
  const params = new URLSearchParams();
  if (search.value.trim()) params.set("q", search.value.trim());
  if (page.value === "events") {
    for (const key of ["user", "action", "app", "result", "outcome"] as const) {
      const value = criteria[key].trim();
      if (value) params.set(key, value);
    }
    if (criteria.from)
      params.set("since", String(Date.parse(criteria.from) / 1000));
    params.set(
      "until",
      String((criteria.until ? Date.parse(criteria.until) : Date.now()) / 1000),
    );
  }
  applied = params.toString();
  position.value = 1;
}
function jump(n: number) {
  if (n === 0) applyFilters();
  else position.value = n;
  run(load);
}
const finding = reactive({ finding: "", recommendation: "", refer: "reviews" });
function send(path: string, body: object) {
  run(async () => {
    await api(path, body);
    finding.finding = "";
    finding.recommendation = "";
    notice.value = t("completed");
    await load();
  });
}
async function load() {
  rows.value = [];
  total.value = 0;
  const query = "?page=" + position.value + "&size=" + size + "&" + applied;
  if (page.value === "denied") throw Error(t("denied"));
  if (!admin) rows.value = await api("records/" + page.value + query);
  else if (governancePages.includes(page.value)) {
    info.value = null;
    info.value = await api(has("it") ? "services" : "governance");
  } else if (page.value === "events") {
    rows.value = await api("events" + query);
  } else if (page.value === "requests" && !manage)
    rows.value = await api("workflow");
  else if (page.value !== "demo") {
    data.value = await api("registry");
    rows.value = data.value.grants;
  }
}
const draft = reactive({
  editVersion: 0,
  editRevision: 0,
  replaceKey: "",
  from: "",
  until: "",
});
const sim = ref<any>();
const compare = ref(0);
function localTime(seconds: number) {
  if (!seconds || seconds === 253402300800) return "";
  const value = new Date(seconds * 1000);
  return new Date(value.getTime() - value.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 19);
}
function begin(v = 0, r?: any) {
  edit.value = true;
  Object.assign(draft, {
    editVersion: v,
    editRevision: v ? data.value.versions[v - 1].revision || 0 : 0,
    replaceKey: r?.key || "",
    from: localTime(r?.validFrom),
    until: localTime(r?.validUntil),
  });
  for (const k of Object.keys(controls)) rule[k] = r?.[k] || controls[k][0];
  window.scrollTo(0, 0);
}
function describe(r: any) {
  return (
    [r.role, r.resource, r.action, r.condition, r.effect]
      .map((k) => t(k))
      .join(" · ") +
    (r.validFrom ? " · " + date(r.validFrom) : "") +
    (r.validUntil && r.validUntil !== 253402300800
      ? " → " + date(r.validUntil)
      : "")
  );
}
function changes(v: any) {
  const old = data.value.versions[compare.value - 1] || current.value;
  return v.rules.flatMap((r: any) => {
    const before = old.rules.find((b: any) => b.key === r.key);
    return !before
      ? ["+ " + describe(r)]
      : describe(before) !== describe(r)
        ? ["− " + describe(before), "+ " + describe(r)]
        : [];
  });
}
function signature(g: any) {
  return ["approved", "pending"].includes(g.status) && g.end <= clock.value
    ? "expired"
    : g.status;
}
const clock = ref(Date.now() / 1000);
setInterval(() => (clock.value = Date.now() / 1000), 1000);
function workflow(
  action: string,
  number = 1,
  kind = "policy",
  expected?: boolean,
) {
  run(async () => {
    const payload: any = { action, number, kind };
    if (action === "request")
      Object.assign(payload, {
        ...form,
        rule: { ...rule, role: "guest", effect: "permit", condition: "always" },
      });
    if (action === "review") payload.reason = form.reason;
    if (action === "draft" || action === "simulate") {
      const { from, until, ...target } = draft;
      Object.assign(payload, target, {
        rule: {
          ...rule,
          validFrom: from ? Date.parse(from) / 1000 : 0,
          validUntil: until ? Date.parse(until) / 1000 : 253402300800,
        },
        assigned: form.assigned,
        shift: form.shift,
        expected,
      });
    }
    const result = await api("workflow", payload);
    sim.value = result.simulation ? result : null;
    notice.value =
      action === "simulate"
        ? t(result.decision ? "permit" : "deny") +
          " · " +
          t(result.reason) +
          " " +
          result.matched.join(", ")
        : t("completed");
    if (action !== "simulate") edit.value = false;
    await load();
  });
}
function navigate(name: string) {
  edit.value = false;
  sim.value = null;
  rule.action = "read";
  rule.resource = "booking";
  page.value = name;
  history.replaceState(null, "", import.meta.env.BASE_URL + name);
  search.value = "";
  for (const key of Object.keys(criteria) as (keyof typeof criteria)[])
    criteria[key] = "";
  jump(0);
}
function switchRole(role: string) {
  run(async () => {
    await api("session/role", { role });
    location.replace(locationOrigin());
  });
}
function locationOrigin() {
  return location.origin + import.meta.env.BASE_URL;
}
function next(s: string) {
  return s === "draft" ? "submit" : s === "approved" ? "publish" : "rollback";
}
run(async () => {
  const base = import.meta.env.BASE_URL;
  const destination = sessionStorage.getItem(base);
  sessionStorage.removeItem(base);
  if (destination)
    page.value = nav.includes(destination) ? destination : "denied";
  if (page.value !== "denied")
    history.replaceState(null, "", base + page.value);
  demoEnabled.value = session.demo;
  if (!session.active) {
    page.value = "activate";
    return;
  }
  if (page.value === "demo" && !demoEnabled.value) throw Error(t("denied"));
  applyFilters();
  await load();
});
</script>
<template>
  <aside>
    <strong
      ><component :is="admin ? ShieldCheck : Hotel" />
      {{ admin ? "AIS Access" : "AIS Hotel" }}</strong
    >
    <nav>
      <button
        v-for="name in nav"
        :class="{ selected: name === page }"
        @click="navigate(name)"
        :disabled="busy"
      >
        <Layers :size="17" />{{ t(name) }}
      </button>
    </nav>
    <footer>
      <label v-if="session.roles.length > 1"
        >{{ t("activate") }}
        <select
          :value="session.active"
          @change="switchRole(($event.target as HTMLSelectElement).value)"
        >
          <option disabled value="">—</option>
          <option v-for="r in session.roles" :value="r">{{ t(r) }}</option>
        </select></label
      >
      <a :href="admin ? '/hotel/' : '/admin/'"
        ><ArrowLeftRight :size="16" />
        {{ admin ? "AIS Hotel" : "AIS Access" }}</a
      >
      <div>
        {{ kc.tokenParsed?.preferred_username }}
        <button
          :title="t('logout')"
          @click="kc.logout({ redirectUri: locationOrigin() })"
        >
          <LogOut :size="16" />
        </button>
      </div>
      <select v-model="locale" aria-label="EN SK RU">
        <option v-for="l in ['en', 'sk', 'ru']" :value="l">
          {{ l.toUpperCase() }}
        </option>
      </select>
      <select v-model="theme" :aria-label="t(theme)">
        <option v-for="s in ['system', 'light', 'dark']" :value="s">
          {{ t(s) }}
        </option>
      </select>
    </footer>
  </aside>
  <main>
    <span v-if="demoEnabled" class="pending">{{ t("demo") }} · </span>
    <small
      >{{ t(admin ? "authorization" : "operations") }}　/　{{ t(page) }}</small
    >
    <header>
      <h1>{{ t(page) }}</h1>
      <button
        class="primary"
        v-if="page === 'policies' && author"
        @click="edit ? (edit = false) : begin()"
      >
        ＋ {{ t("new") }}
      </button>
    </header>
    <p role="alert" v-if="error">{{ error }}</p>
    <p role="status" v-if="busy">{{ t("loading") }}</p>
    <p role="status" v-if="notice">{{ notice }}</p>
    <fieldset :disabled="busy">
      <section v-if="page === 'activate'">
        <button v-for="r in session.roles" @click="switchRole(r)">
          {{ t(r) }}
        </button>
        <p v-if="!session.roles.length">{{ t("denied") }}</p>
      </section>
      <template v-if="page === 'policies' || page === 'requests'">
        <section v-if="(page === 'requests' && !manage) || edit">
          <label
            v-for="(choices, key) in controls"
            v-show="edit || ['resource', 'action'].includes(String(key))"
            >{{ t(String(key)) }}
            <select v-model="rule[key]">
              <option
                v-for="v in choices.filter(
                  (v) => edit || !['create', 'edit', 'roster'].includes(v),
                )"
                :value="v"
              >
                {{ t(v) }}
              </option>
            </select></label
          >
          <template v-if="edit">
            <label
              >{{ t("from")
              }}<input type="datetime-local" step="1" v-model="draft.from"
            /></label>
            <label
              >{{ t("until")
              }}<input type="datetime-local" step="1" v-model="draft.until"
            /></label>
            <p>
              {{ draft.editVersion ? "v" + draft.editVersion : t("new") }} ·
              {{ describe(rule) }}
            </p>
            <button @click="workflow('draft')">{{ t("save") }}</button>
            <label
              ><input type="checkbox" v-model="form.shift" />{{
                t("shift")
              }}</label
            >
            <label
              ><input type="checkbox" v-model="form.assigned" />{{
                t("assigned")
              }}</label
            >
          </template>
          <template v-else>
            <label
              >{{ t("record")
              }}<input
                v-model="form.id"
                pattern="[1-9][0-9]{2,5}"
                maxlength="6"
                required
            /></label>
            <label
              >{{ t("seconds") }}
              <input type="number" v-model="form.seconds" min="10" max="3600"
            /></label>
            <input v-model="form.reason" :placeholder="t('reason')" /><button
              class="primary"
              @click="workflow('request')"
            >
              {{ t("request") }}
            </button>
          </template>
        </section>
      </template>
      <template v-if="page === 'policies' && current">
        <div class="stats">
          <section>
            {{ t("activeCount") }}<b>{{ rules.length }}</b
            ><span class="active"
              >{{ rules.filter((r) => r.effect === "permit").length }}
              {{ t("permitCount") }}</span
            >
          </section>
          <section>
            {{ t("pendingCount") }}<b>{{ pending }}</b
            ><span class="pending">{{ t("needs") }}</span>
          </section>
        </div>
        <section>
          <header>
            <h2>{{ t("registry") }}</h2>
            <label
              ><Search :size="15" /><input
                v-model="search"
                :placeholder="t('search')"
            /></label>
          </header>
          <table>
            <thead>
              <tr>
                <th
                  v-for="k in [
                    'resource',
                    'role',
                    'action',
                    'condition',
                    'effect',
                    'status',
                  ]"
                >
                  {{ t(k) }}
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in filter(rules)">
                <td
                  v-for="k in [
                    'resource',
                    'role',
                    'action',
                    'condition',
                    'effect',
                  ]"
                >
                  {{ t(r[k]) }}
                </td>
                <td class="active">{{ t("active") }} · v{{ data.active }}</td>
              </tr>
            </tbody>
          </table>
          <p v-if="!filter(rules).length">{{ t("empty") }}</p>
        </section>
        <section>
          <h2>{{ t("history") }}</h2>
          <label
            >{{ t("compare")
            }}<select v-model="compare">
              <option :value="0">{{ t("active") }}</option>
              <option v-for="(_, i) in data.versions" :value="+i + 1">
                v{{ +i + 1 }}
              </option>
            </select></label
          >
          <article v-for="(v, i) in data.versions">
            v{{ +i + 1 }} · {{ v.author }} · {{ date(v.at) }} ·
            {{ t(v.status) }}
            <details>
              <summary>{{ v.rules.length }} · {{ t("policies") }}</summary>
              <p v-for="r in v.rules">
                {{ r.key }} · {{ describe(r) }}
                <button
                  v-if="author && ['active', 'draft'].includes(v.status)"
                  @click="begin(v.status === 'draft' ? +i + 1 : 0, r)"
                >
                  {{ t("edit") }}
                </button>
              </p>
            </details>
            <details>
              <summary>{{ t("compare") }} · {{ changes(v).length }}</summary>
              <p v-for="line in changes(v)">{{ line }}</p>
            </details>
            <template v-if="v.status === 'draft' && author">
              <button @click="begin(+i + 1)">＋ {{ t("create") }}</button>
              <button
                v-for="expect in [true, false]"
                @click="workflow('simulate', +i + 1, 'policy', expect)"
              >
                {{ t("expected") }} · {{ t(expect ? "permit" : "deny") }}
              </button>
              <p v-for="c in v.cases">
                {{ describe(c.rule) }} → {{ t(c.expected ? "permit" : "deny") }}
              </p>
            </template>
            <ol v-if="sim?.version === +i + 1">
              <li>
                {{ t("simulate") }} · {{ date(sim.at) }} · v{{ sim.version }}
              </li>
              <li>
                {{ t("opa") }} · {{ t(sim.reason) }} ·
                {{ sim.matched.join(", ") }}
              </li>
              <li :class="sim.decision ? 'permit' : 'deny'">
                {{ t(sim.decision ? "permit" : "deny") }}
                {{
                  sim.passed === undefined
                    ? ""
                    : t(sim.passed ? "completed" : "conflict")
                }}
              </li>
            </ol>
            <button v-if="author" @click="workflow('simulate', +i + 1)">
              {{ t("simulate") }}
            </button>
            <button
              v-if="
                author && ['draft', 'approved', 'archived'].includes(v.status)
              "
              @click="workflow(next(v.status), +i + 1)"
            >
              {{ t(next(v.status)) }}
            </button>
            <template v-if="manage && v.status === 'pending'"
              ><button
                v-for="a in ['approve', 'reject']"
                @click="workflow(a, +i + 1)"
              >
                {{ t(a) }}
              </button></template
            >
          </article>
        </section>
      </template>
      <section v-else-if="page === 'demo' && demoEnabled">
        <h2>{{ t("reception") }}</h2>
        <button
          v-for="v in [true, false]"
          @click="
            run(async () => {
              await api('demo/' + v, {});
              notice = t('completed');
            })
          "
        >
          {{ t(v ? "shift" : "off") }}
        </button>
      </section>
      <section v-else-if="page === 'requests'">
        <input v-model="search" :placeholder="t('search')" />
        <article v-for="(g, i) in rows" v-show="filter([g]).length">
          {{ g.user }} · {{ t(g.resource) }} #{{ g.id }} · {{ t(g.action) }} ·
          {{ g.reason }} · {{ date(g.end) }} ·
          {{ t(signature(g)) }}
          <details>
            <summary>{{ t("history") }}</summary>
            <p>{{ date(g.start) }} · {{ g.user }}</p>
            <p v-for="e in g.history">
              {{ date(e.at) }} · {{ e.user }} · {{ t(e.action) }}
            </p>
          </details>
          <template v-if="manage && signature(g) !== 'expired'"
            ><button
              v-for="a in g.status === 'pending'
                ? ['approve', 'reject']
                : g.status === 'approved'
                  ? ['revoke']
                  : []"
              @click="workflow(a, i + 1, 'grant')"
            >
              {{ t(a) }}
            </button></template
          >
        </article>
        <template v-if="manage"
          ><input v-model="form.reason" :placeholder="t('reason')" /><button
            @click="workflow('review')"
          >
            {{ t("review") }}
          </button>
          <p v-for="r in data.reviews">
            {{ date(r.at) }} · {{ r.reason }}
          </p></template
        >
      </section>
      <Governance
        v-else-if="admin && governancePages.includes(page)"
        :info="info"
        :page="page"
        :manage="manage"
        @send="send"
      />
      <section v-else-if="page === 'events'">
        <small>{{ t("onPage") }}</small>
        <div class="facts">
          <div v-for="out in ['permit', 'deny', 'error', 'unknown']">
            <small>{{ t(out) }}</small><b>{{
              events.filter((e) =>
                out === "unknown" ? !e.end : e.result === out,
              ).length
            }}</b>
          </div>
        </div>
        <form @submit.prevent="jump(0)">
          <label
            >{{ t("user") }}<input v-model="criteria.user" maxlength="128"
          /></label>
          <label v-for="k in ['app', 'action', 'result', 'outcome'] as const"
            >{{ t(k) }}
            <select v-model="criteria[k]">
              <option value="">{{ t("all") }}</option>
              <option
                v-for="v in k === 'app'
                  ? ['admin', 'hotel']
                  : k === 'result'
                    ? ['permit', 'deny', 'error']
                    : k === 'outcome'
                      ? ['completed', 'blocked', 'conflict', 'unknown']
                      : [
                          'activate',
                          'enter',
                          'read',
                          'update',
                          'edit',
                          'create',
                          'request',
                          'approve',
                          'reject',
                          'revoke',
                          'draft',
                          'submit',
                          'publish',
                          'rollback',
                          'review',
                          'simulate',
                          'registry',
                          'events',
                          'own',
                          'governance',
                          'finding',
                          'demo',
                          'services',
                        ]"
                :value="v"
              >
                {{
                  k === "app"
                    ? v === "admin"
                      ? "AIS Access"
                      : "AIS Hotel"
                    : v === "conflict"
                      ? t("conflictStatus")
                      : t(v)
                }}
              </option>
            </select></label
          >
          <label
            >{{ t("from")
            }}<input type="datetime-local" v-model="criteria.from"
          /></label>
          <label
            >{{ t("until")
            }}<input type="datetime-local" v-model="criteria.until"
          /></label>
          <input
            type="search"
            v-model="search"
            :aria-label="t('search')"
            maxlength="128"
            :placeholder="t('search')"
          />
          <button>{{ t("search") }}</button>
        </form>
        <p v-if="!busy && !error && !events.length">{{ t("empty") }}</p>
        <details v-for="e in events" :key="e.id">
          <summary>
            {{ date(e.timestamp) }} · {{ e.user }} · {{ e.resource }} ·
            {{ t(e.action) }} · <span :class="e.result">{{ t(e.result) }}</span>
          </summary>
          <h3>{{ t("trace") }} · {{ e.id }}</h3>
          <ol>
            <li v-for="s in e.stages" :class="{ error: s.failed }">
              {{ date(s.at) }} · {{ t(s.name) }}
              {{ s.ms != null ? s.ms + " ms" : "" }}
              {{ s.failed ? t("error") : "" }}
            </li>
            <li>
              {{
                t(
                  e.end?.outcome === "conflict"
                    ? "conflictStatus"
                    : e.end?.outcome || "unknown",
                )
              }}
            </li>
          </ol>
          <p v-for="(value, k) in e.evidence" v-show="value != null">
            {{
              t(k === "reason" ? "basis" : k === "active" ? "role" : String(k))
            }}
            ·
            {{
              (k === "reason" || k === "active") && value
                ? t(String(value))
                : k === "now"
                  ? date(Number(value))
                  : k === "shift"
                    ? t(value ? "yes" : "no")
                    : value
            }}
          </p>
          <details
            v-if="e.evidence.hash"
            @toggle="bundle($event, e.evidence.hash)"
          >
            <summary>{{ t("policies") }} · v{{ e.evidence.version }}</summary>
            <p v-if="historical[e.evidence.hash] === null">
              {{ t("unavailable") }}
            </p>
            <p v-else-if="!historical[e.evidence.hash]">{{ t("loading") }}</p>
            <p v-for="r in historical[e.evidence.hash]">
              {{ r.key }} · {{ describe(r) }}
            </p>
          </details>
          <form
            v-if="has('auditor')"
            @submit.prevent="send('findings', { ...finding, decision: e.id })"
          >
            <label
              >{{ t("finding")
              }}<input
                required
                minlength="4"
                maxlength="400"
                v-model="finding.finding"
            /></label>
            <label
              >{{ t("recommendation")
              }}<input
                required
                minlength="4"
                maxlength="400"
                v-model="finding.recommendation"
            /></label>
            <select v-model="finding.refer" :aria-label="t('action')">
              <option v-for="v in ['policies', 'reviews']" :value="v">
                {{ t(v) }}
              </option>
            </select>
            <button>{{ t("save") }}</button>
          </form>
        </details>
      </section>
      <HotelRecords
        v-else-if="!admin && page !== 'denied' && page !== 'activate'"
        :key="page + refresh"
        :page="page"
        :rows="rows"
        :editable="actions.includes('edit')"
        :creatable="actions.includes('create')"
        :can-update="actions.includes('update')"
        v-model:query="search"
        @search="jump(0)"
        @save="saveRecord"
      />
      <div
        class="pager"
        v-if="(!admin || page === 'events') && (total || position > 1)"
      >
        <button v-if="position > 1" @click="jump(position - 1)">
          {{ t("previous") }}
        </button>
        <span aria-live="polite"
          >{{ t("page") }} {{ position }} · {{ t("total") }} {{ total }}</span
        >
        <button v-if="position * size < total" @click="jump(position + 1)">
          {{ t("nextPage") }}
        </button>
      </div>
    </fieldset>
  </main>
</template>
