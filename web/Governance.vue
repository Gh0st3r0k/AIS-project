<script setup lang="ts">
import { computed, ref, reactive } from "vue";
import { useI18n } from "vue-i18n";
const { t, locale } = useI18n();
const props = defineProps<{ info: any; page: string; manage: boolean }>();
const emit = defineEmits<{ send: [path: string, body: object] }>();
const subject = ref("reception"),
  resource = ref("booking"),
  search = ref("");
const answer = reactive<
  Record<string, { outcome: string; justification: string; grant?: number }>
>({});
const date = (v: number) => new Date(v * 1000).toLocaleString(locale.value);
const visible = computed(() =>
  props.info.users.filter((u: any) =>
    [u.username, ...u.roles].join(" ").includes(search.value.toLowerCase()),
  ),
);
function start(id: string) {
  answer[id] = { outcome: "keep", justification: "" };
}
function close(id: string) {
  const { outcome, justification, grant } = answer[id];
  emit("send", "reviews/" + id, {
    outcome,
    justification,
    grant: outcome === "revoke" ? grant : undefined,
  });
}
</script>
<template>
  <template v-if="info">
    <template v-if="page === 'dashboard'">
      <div class="stats" v-if="info.users">
        <section>
          {{ t("users") }}<b>{{ info.users.length }}</b
          >{{ t("version") }} · v{{ info.version }}
        </section>
        <section>
          {{ t("reviews")
          }}<b>{{ info.reviews.filter((r: any) => !r.resolution).length }}</b
          >{{ t("needs") }}
        </section>
      </div>
      <section>
        <h2>{{ t("services") }}</h2>
        <article v-for="(ok, name) in info.services">
          {{ name }}　<span :class="ok ? 'active' : 'error'">{{
            t(ok ? "available" : "unavailable")
          }}</span>
        </article>
      </section>
      <section>
        <h2>{{ t("catalog") }}</h2>
        <p>AIS Access · pap-service · PEP</p>
        <p>AIS Hotel · hotel-api · PEP</p>
        <table>
          <tbody>
            <tr v-for="(ops, name) in info.catalog">
              <td>{{ t(String(name)) }}</td>
              <td>{{ (ops as string[]).map((o) => t(o)).join(" · ") }}</td>
            </tr>
          </tbody>
        </table>
      </section>
    </template>
    <section v-if="page === 'users'">
      <input v-model="search" :placeholder="t('search')" />
      <table>
        <thead>
          <tr>
            <th>{{ t("subject") }}</th>
            <th>{{ t("role") }}</th>
            <th>{{ t("status") }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in visible">
            <td>{{ u.username }}</td>
            <td>{{ u.roles.map((r: string) => t(r)).join(", ") }}</td>
            <td>{{ t(u.enabled ? "active" : "blocked") }}</td>
          </tr>
        </tbody>
      </table>
    </section>
    <template v-if="page === 'reviews'">
      <section v-if="manage">
        <form @submit.prevent="emit('send', 'reviews', { subject, resource })">
          <label
            >{{ t("subject")
            }}<select v-model="subject">
              <option v-for="u in info.users">{{ u.username }}</option>
            </select></label
          >
          <label
            >{{ t("resource")
            }}<select v-model="resource">
              <option v-for="(_, k) in info.catalog" :value="k">
                {{ t(String(k)) }}
              </option>
            </select></label
          >
          <button class="primary">{{ t("create") }}</button>
        </form>
      </section>
      <section>
        <p>{{ t("caveat") }}</p>
        <p v-if="!info.reviews.length">{{ t("empty") }}</p>
        <details v-for="r in [...info.reviews].reverse()" :key="r.id">
          <summary>
            {{ r.subject.username }} · {{ t(r.resource) }} · v{{ r.version }} ·
            {{ date(r.at) }} · {{ t(r.resolution?.outcome || "pending") }}
          </summary>
          <p>
            {{ r.subject.roles.map((x: string) => t(x)).join(", ") }} ·
            {{ r.openedBy }}
          </p>
          <p v-if="r.assignment">
            {{ t("assigned") }} ·
            {{ r.assignment.ids.join(", ") || t("empty") }} ·
            {{ t("revision") }} {{ r.assignment.revision }}
            <span v-if="r.assignment.shift != null">
              · {{ t("shift") }}
              {{ t(r.assignment.shift ? "yes" : "no") }}</span
            >
          </p>
          <p v-for="item in r.rules">
            {{ item.key }} · {{ t(item.role) }} · {{ t(item.action) }} ·
            {{ t(item.condition) }} · {{ t(item.effect) }}
          </p>
          <p v-for="g in r.grants">
            #{{ g.number }} · {{ g.id }} · {{ t(g.action) }} ·
            {{ t(g.status) }} · {{ date(g.start) }} – {{ date(g.end) }}
          </p>
          <p v-if="r.resolution">
            {{ r.resolvedBy }} · {{ date(r.resolvedAt) }} ·
            {{ r.resolution.justification }}
            {{ r.referral ? "→ " + t(r.referral) : "" }}
          </p>
          <template v-else-if="manage">
            <button v-if="!answer[r.id]" @click="start(r.id)">
              {{ t("review") }}
            </button>
            <form v-else @submit.prevent="close(r.id)">
              <select v-model="answer[r.id].outcome" :aria-label="t('action')">
                <option v-for="k in ['keep', 'change', 'revoke']" :value="k">
                  {{ t(k) }}
                </option>
              </select>
              <select
                v-if="answer[r.id].outcome === 'revoke'"
                required
                v-model="answer[r.id].grant"
                :aria-label="t('requests')"
              >
                <option
                  v-for="g in r.grants.filter(
                    (x: any) =>
                      x.status === 'approved' && x.end > Date.now() / 1000,
                  )"
                  :value="g.number"
                >
                  #{{ g.number }} · {{ g.id }}
                </option>
              </select>
              <input
                v-model="answer[r.id].justification"
                required
                minlength="4"
                maxlength="400"
                :placeholder="t('reason')"
              /><button>{{ t("save") }}</button>
            </form>
          </template>
        </details>
      </section>
    </template>
    <section v-if="page === 'reports'">
      <p v-if="!info.reports.length">{{ t("empty") }}</p>
      <article v-for="r in [...info.reports].reverse()">
        <h3>{{ r.actor }} · {{ date(r.at) }} → {{ t(r.refer) }}</h3>
        <p>
          {{ r.decision }} · {{ r.evidence.user }} · {{ r.evidence.resource }} ·
          {{ t(r.evidence.result) }} ·
          {{ t(r.evidence.end?.outcome || "unknown") }}
        </p>
        <p>{{ r.finding }}</p>
        <p>{{ t("recommendation") }} · {{ r.recommendation }}</p>
      </article>
    </section>
  </template>
</template>
