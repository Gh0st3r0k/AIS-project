<script setup lang="ts">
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
const { kc, admin } = defineProps<{ kc: Keycloak; admin: boolean }>();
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
const has = (r: string) => kc.hasRealmRole(r);
const manage = has("manager"),
  author = has("policy"),
  inspect = manage || author || has("auditor");
const modules = ["booking", "room", "cleaning", "invoice", "incident", "stay"];
const nav = admin
  ? inspect
    ? ["policies", ...(manage ? ["requests"] : []), "events"]
    : has("demo")
      ? ["demo"]
      : ["requests"]
  : modules;
const demoEnabled = ref(false);
const page = ref(nav[0]),
  search = ref(""),
  error = ref(""),
  busy = ref(false),
  notice = ref("");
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
  action: ["read", "update"],
  condition: ["always", "assigned", "shift"],
  effect: ["permit", "deny"],
};
const rule = reactive<Record<string, string>>(
  Object.fromEntries(Object.entries(controls).map(([k, v]) => [k, v[0]])),
);
const states: Record<string, string[]> = {
  booking: ["reserved", "arrived", "departed"],
  room: ["available", "occupied"],
  invoice: ["unpaid", "paid"],
  incident: ["open", "done"],
  cleaning: ["open", "done"],
};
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
  await kc.updateToken(25);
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
    await kc.login();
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
  return response.json();
}
async function run(task: () => Promise<void>) {
  busy.value = true;
  error.value = "";
  notice.value = "";
  try {
    await task();
  } catch (e) {
    error.value = String(e instanceof Error ? e.message : e);
  } finally {
    busy.value = false;
  }
}
async function load() {
  rows.value = [];
  if (!admin) rows.value = await api("records/" + page.value);
  else if (page.value === "events") rows.value = await api("events");
  else if (page.value === "requests" && !manage)
    rows.value = await api("workflow");
  else if (page.value !== "demo") {
    data.value = await api("registry");
    rows.value = data.value.grants;
  }
}
function workflow(action: string, number = 1, kind = "policy") {
  run(async () => {
    const result = await api("workflow", { ...form, action, number, kind });
    notice.value =
      action === "simulate"
        ? t(result.decision ? "permit" : "deny") +
          " · " +
          t(result.reason) +
          " " +
          result.matched.join(", ")
        : t("completed");
    edit.value = false;
    await load();
  });
}
function navigate(name: string) {
  page.value = name;
  search.value = "";
  run(load);
}
function locationOrigin() {
  return location.origin + import.meta.env.BASE_URL;
}
function next(s: string) {
  return s === "draft" ? "submit" : s === "approved" ? "publish" : "rollback";
}
run(async () => {
  demoEnabled.value = (await api("session")).demo;
  if (page.value === "demo" && !demoEnabled.value) throw Error(t("denied"));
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
        @click="edit = !edit"
      >
        ＋ {{ t("new") }}
      </button>
    </header>
    <p role="alert" v-if="error">{{ error }}</p>
    <p v-if="busy">{{ t("loading") }}</p>
    <p v-if="notice">{{ notice }}</p>
    <fieldset :disabled="busy">
      <template v-if="page === 'policies' || page === 'requests'">
        <section v-if="(page === 'requests' && !manage) || edit">
          <label
            v-for="(choices, key) in controls"
            v-show="edit || ['resource', 'action'].includes(String(key))"
            >{{ t(String(key)) }}
            <select v-model="rule[key]">
              <option v-for="v in choices" :value="v">{{ t(v) }}</option>
            </select></label
          >
          <template v-if="edit">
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
            <select v-model="form.id">
              <option>101</option>
              <option>102</option>
            </select>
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
          <article v-for="(v, i) in data.versions">
            v{{ +i + 1 }} · {{ v.author }} · {{ date(v.at) }} ·
            {{ t(v.status) }}
            <details>
              <summary>{{ v.rules.length }} · {{ t("policies") }}</summary>
              <p v-for="r in v.rules">
                {{
                  [r.role, r.resource, r.action, r.condition, r.effect]
                    .map((k) => t(k))
                    .join(" · ")
                }}
              </p>
            </details>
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
        <article v-for="(g, i) in rows">
          {{ g.user }} · {{ t(g.resource) }} #{{ g.id }} · {{ t(g.action) }} ·
          {{ g.reason }} · {{ date(g.end) }} ·
          {{ t(g.end < Date.now() / 1000 ? "expired" : g.status) }}
          <template v-if="manage"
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
      <section v-else-if="page === 'events'">
        <input v-model="search" :placeholder="t('search')" />
        <details v-for="e in filter(rows)">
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
            <li>{{ t(e.end?.outcome || "unknown") }}</li>
          </ol>
          <p v-for="(value, k) in e.evidence">
            {{ t(k === "reason" ? "basis" : String(k)) }} ·
            {{
              k === "reason"
                ? t(String(value))
                : k === "now"
                  ? date(Number(value))
                  : k === "shift"
                    ? t(value ? "yes" : "no")
                    : value
            }}
          </p>
        </details>
      </section>
      <section v-else-if="!admin">
        <input v-model="search" :placeholder="t('search')" />
        <article v-for="r in filter(rows)">
          #{{ r.id }} · {{ r.owner }} · {{ t(r.status) }}
          <template v-if="states[page]"
            ><button
              v-for="s in states[page].filter((s) => s !== r.status)"
              @click="
                run(async () => {
                  await api(
                    'records/' + page + '/' + r.id,
                    { status: s, revision: r.revision },
                    'PUT',
                  );
                  await load();
                })
              "
            >
              {{ t(s) }}
            </button></template
          >
        </article>
        <p v-if="!rows.length && !busy">{{ t("empty") }}</p>
      </section>
    </fieldset>
  </main>
</template>
