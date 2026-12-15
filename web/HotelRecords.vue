<script setup lang="ts">
import { ref, computed } from "vue";
import { useI18n } from "vue-i18n";
const { t, locale } = useI18n();
const props = defineProps<{
  page: string;
  rows: any[];
  editable: boolean;
  creatable: boolean;
  canUpdate: boolean;
}>();
const emit = defineEmits<{
  search: [];
  save: [key: string, body: object, method: string];
}>();
const query = defineModel<string>("query");
const editor = ref<any>();
const fields: Record<string, string[]> = {
  profile: ["name", "email"],
  room: ["name", "capacity"],
  booking: ["profileId", "roomId", "arrival", "departure"],
  invoice: ["bookingId", "cents"],
  cleaning: ["roomId", "description", "employee"],
  incident: ["roomId", "description", "employee"],
};
const choices: Record<string, string[]> = {
  cleaning: ["housekeeping", "housekeeping2"],
  incident: ["maintenance"],
};
const states: Record<string, string[]> = {
  booking: ["reserved", "arrived", "departed", "cancelled"],
  invoice: ["unpaid", "paid"],
  room: ["available", "occupied"],
  roster: ["shift", "off"],
  cleaning: ["open", "done"],
  incident: ["open", "done"],
  profile: ["active", "archived"],
};
function transitions(row: any) {
  if (props.page === "booking")
    return row.status === "reserved"
      ? ["arrived", "cancelled"]
      : row.status === "arrived"
        ? ["departed", "reserved"]
        : [];
  return (states[props.page] || []).filter((s) => s !== row.status);
}
function display(field: string, value: any) {
  if (field === "cents")
    return new Intl.NumberFormat(locale.value, {
      style: "currency",
      currency: "EUR",
    }).format(value / 100);
  if (["arrival", "departure"].includes(field))
    return new Date(value + "T12:00:00").toLocaleDateString(locale.value);
  return value;
}
const counts = computed(() =>
  Array.from(new Set(props.rows.map((r) => r.status))).map((status) => ({
    status,
    total: props.rows.filter((r) => r.status === status).length,
  })),
);
function openEditor(row?: any) {
  editor.value = {
    key: row?.id || "new",
    revision: row?.revision || 0,
    details: { kind: props.page, ...row?.details },
  };
}
function save() {
  const { key, revision, details } = editor.value;
  emit("save", key, { revision, details }, "POST");
}
</script>
<template>
  <small v-if="counts.length">{{ t("onPage") }}</small>
  <div class="stats" v-if="counts.length">
    <section v-for="c in counts" :key="c.status">
      {{ t(c.status) }}<b>{{ c.total.toLocaleString(locale) }}</b>
    </section>
  </div>
  <section>
    <header>
      <form class="lookup" @submit.prevent="emit('search')">
        <input
          maxlength="128"
          v-model="query"
          type="search"
          :aria-label="t('search')"
          :placeholder="t('search')"
        />
        <button>{{ t("search") }}</button>
      </form>
      <button class="primary" v-if="creatable" @click="openEditor()">
        ＋ {{ t("create") }}
      </button>
    </header>
    <form v-if="editor" @submit.prevent="save">
      <h2>{{ t(editor.key === "new" ? "create" : "edit") }} · {{ t(page) }}</h2>
      <label v-for="field in fields[page]" :key="field"
        >{{ t(field) }}
        <select
          v-if="field === 'employee'"
          required
          v-model="editor.details[field]"
        >
          <option v-for="u in choices[page]">{{ u }}</option>
        </select>
        <input
          v-else-if="field === 'capacity' || field === 'cents'"
          required
          type="number"
          min="1"
          :max="field === 'capacity' ? 8 : 100000000"
          v-model.number="editor.details[field]"
        />
        <input
          v-else
          v-model="editor.details[field]"
          required
          :type="
            ['arrival', 'departure'].includes(field)
              ? 'date'
              : field === 'email'
                ? 'email'
                : 'text'
          "
          :pattern="
            field.endsWith('Id')
              ? '[1-9][0-9]{2,5}'
              : field === 'email'
                ? '.+@example[.]org'
                : undefined
          "
          maxlength="80"
        />
      </label>
      <button class="primary">{{ t("save") }}</button><button
        type="button"
        @click="editor = null"
      >
        {{ t("close") }}
      </button>
    </form>
    <article v-for="r in rows" :key="r.id">
      <header>
        <h3>#{{ r.id }}　{{ r.owner }}</h3>
        <span
          :class="{
            active: ['paid', 'done', 'available', 'shift'].includes(r.status),
          }"
          >{{ t(r.status) }}</span
        >
      </header>
      <div class="facts">
        <div v-for="field in fields[r.details?.kind]" :key="field">
          <small>{{ t(field) }}</small>
          <div>{{ display(field, r.details[field]) }}</div>
        </div>
      </div>
      <button
        v-if="
          editable &&
          ![
            'archived',
            'cancelled',
            'arrived',
            'departed',
            'paid',
            'done',
          ].includes(r.status)
        "
        @click="openEditor(r)"
      >
        {{ t("edit") }}
      </button>
      <template v-if="canUpdate"
        ><button
          v-for="s in transitions(r)"
          @click="
            emit('save', r.id, { status: s, revision: r.revision }, 'PUT')
          "
        >
          {{ t(s) }}
        </button></template
      >
    </article>
    <p v-if="!rows.length">{{ t("empty") }}</p>
  </section>
</template>
