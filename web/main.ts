import { createApp } from "vue";
import { createI18n } from "vue-i18n";
import Keycloak from "keycloak-js";
import App from "./App.vue";
import "./style.css";
import words from "./words.txt?raw";
const messages: Record<string, Record<string, string>> = {
  en: {},
  sk: {},
  ru: {},
};
for (const row of words.trim().split("\n")) {
  const [key, ...values] = row.split("|");
  if (values.length !== 3 || values.some((v) => !v)) throw Error(key);
  Object.keys(messages).forEach((lang, i) => (messages[lang][key] = values[i]));
}
const locale = Object.hasOwn(messages, localStorage.locale)
  ? localStorage.locale
  : "en";
const i18n = createI18n({ legacy: false, locale, messages });
const base = import.meta.env.BASE_URL;
const admin = base === "/admin/";
document.title = admin ? "AIS Access" : "AIS Hotel";
const kc = new Keycloak({
  url: location.origin + "/auth",
  realm: "ais",
  clientId: admin ? "admin" : "hotel",
});
const section = location.pathname.slice(base.length).replace(/\/$/, "");
if (/^[a-z]{2,20}$/.test(section)) sessionStorage.setItem(base, section);
async function start() {
  await kc.init({
    onLoad: "login-required",
    pkceMethod: "S256",
    redirectUri: location.origin + base,
    checkLoginIframe: false,
    locale,
  });
  kc.onTokenExpired = () =>
    void kc
      .updateToken(30)
      .catch(() => kc.login({ redirectUri: location.origin + base }));
  const endpoint = admin ? "pap-service" : "hotel-api";
  const response = await fetch("/api/" + endpoint + "/session", {
    headers: { Authorization: "Bearer " + kc.token },
  });
  if (!response.ok) throw Error(response.status === 401 ? "auth" : "service");
  const session = await response.json();
  createApp(App, { kc, admin, session }).use(i18n).mount("#app");
}
start().catch((err) => {
  document.documentElement.lang = locale;
  const msg = document.createElement("p");
  msg.setAttribute("role", "alert");
  msg.textContent =
    messages[locale][
      err?.message === "service" || err instanceof TypeError
        ? "unavailable"
        : "authError"
    ];
  const retry = document.createElement("button");
  retry.textContent = messages[locale].retry;
  retry.onclick = () => location.replace(location.origin + base);
  document.body.replaceChildren(msg, retry);
});
