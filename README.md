# AIS Access a AIS Hotel – samostatný návod pre vyučujúceho

AIS Hotel spracúva hotelové záznamy. AIS Access spravuje pravidlá a dočasné oprávnenia a zobrazuje rozhodnutia o prístupe. Cieľom skúšky je sledovať, ako sa pri rovnakom prihlásení zmení výsledok po zmene služby zamestnanca, oprávnenia alebo politiky.

Použite iba fiktívne údaje a samostatnú lokálnu inštaláciu. Na obrázkoch sú skutočné obrazovky z testovania. Čísla verzií, dokladov a dátumy sa môžu líšiť. Vždy sa riaďte číslom, ktoré vytvorila vaša inštalácia. Rozhranie nechajte pri skúške v angličtine (EN).

## 1. Inštalácia od začiatku

Potrebujete Git, Docker s príkazom Compose v2, aktuálny Chrome alebo Edge, prístup k repozitáru a internet na prvé zostavenie. Uvoľnite port 8080. Odporúčame aspoň 8 GB RAM a 10 GB voľného miesta. Java, Python ani Node.js nemusia byť nainštalované na počítači.

- **Linux** – použite terminál Bash, Docker Engine a doplnok Docker Compose. Nasadenie a skúšky prebehli v Linuxe. V cloudovom prostredí s kontrolou TLS bol pri zostavení použitý aj lokálny certifikát.
- **Windows** – nainštalujte Git for Windows a Docker Desktop, zapnite WSL 2 a režim linuxových kontajnerov. Počkajte na spustenie Docker Engine. Príkazy zadávajte v PowerShelli v adresári, do ktorého môžete zapisovať. Kompatibilita sa predpokladá, na skutočnom Windows nebola overená.

V samostatnom priečinku spustite nasledujúce príkazy. Vetva `teacher` obsahuje samostatné vydanie pre výučbu. Pri stiahnutí ZIP tejto vetvy prvé dva príkazy Git vynechajte a prejdite do rozbaleného priečinka s `compose.yaml`.

```sh
git clone --branch teacher --single-branch https://github.com/Gh0st3r0k/AIS-project.git ais-teacher
cd ais-teacher
docker version
docker compose version
```

Musí sa zobraziť aj verzia servera Docker. Ak už máte v tomto priečinku súbor `.env`, neprepisujte ho. Nasledujúci príkaz spustite iba pri prvej inštalácii ako jeden riadok. Z predlohy vytvorí lokálne náhodné heslá a zapne ukážkový režim aj dokumentáciu.

```sh
docker run --rm -v "./:/repo" python:3.12-slim python -c "import secrets,pathlib; p=pathlib.Path('/repo'); (p/'.env').open('x').writelines(line.rstrip()+secrets.token_hex(16)+'\n' if line.rstrip().endswith('=') else line.replace('=false','=true') for line in (p/'.env.example').read_text().splitlines(True))"
```

V editore otvorte skrytý súbor `.env`. Skontrolujte `PORT=8080`, `DEMO=true`, `DOCS=true`. Hodnota za `DEMO_PASSWORD=` je spoločné heslo skúšobných používateľov. Skopírujte iba túto hodnotu. Súbor neodosielajte, nezdieľajte obrazovku s jeho obsahom a nemeňte heslá po inicializácii databázy. Pri štandardnej konfigurácii sú oba prepínače vypnuté.

```sh
docker compose config --quiet
docker compose up --build -d
docker compose ps -a
```

Prvý príkaz má skončiť bez chyby. Počkajte na 11 spustených kontajnerov. Sedem služieb má kontrolu stavu „healthy“. Pri „starting“ počkajte a zopakujte posledný príkaz. Používajte výhradne názov localhost, nie IP adresu.

| Aplikácia | Adresa | Čo sa zobrazí |
|---|---|---|
| AIS Hotel | http://localhost:8080/hotel/ | Prihlásenie alebo hotelové moduly |
| AIS Access | http://localhost:8080/admin/ | Prihlásenie alebo správa prístupu |
| Swagger | http://localhost:8080/developer/ | Odkazy na päť rozhraní API |

## 2. Prihlasovanie a účty

Pre každú osobu otvorte samostatný profil prehliadača. Dve karty rovnakého profilu zdieľajú prihlásenie a zvyčajne ho zdieľajú aj dve anonymné okná. Pri nedostatku profilov použite tlačidlo „Sign out“ vedľa mena a prihláste sa iným účtom. Počas skúšok zmien prístupu ponechajte profil recepcie prihlásený.

| Účet | Rola a zodpovednosť | Dostupné časti pri pôvodných pravidlách |
|---|---|---|
| reception | recepcia v službe | Hotel – „Bookings“, „Rooms“, „Guest profiles“ |
| reception2 | druhá recepcia mimo služby | rovnaké položky, bez prístupu k záznamom do začatia služby |
| housekeeping | upratovanie | Hotel – „Cleaning“, pridelená úloha 101 |
| housekeeping2 | druhý pracovník upratovania | „Cleaning“, úloha 102 |
| maintenance | technik | Hotel – „Incidents“, pridelené poruchy |
| finance | účtovník | Hotel – „Invoices“, simulované úhrady |
| guest | hosť | Hotel – „My stays“, pobyt 101 |
| guest2 | druhý hosť | „My stays“, pobyt 102 |
| manager | vedúci hotela | Hotel – prehľad rezervácií a izieb, úlohy, poruchy a „Staff shifts“. Access – „Policies“, „Requests“, „Access reviews“, „Audit logs“, „Users“, „Dashboard“, „Audit reports“ |
| duty | recepcia a upratovanie | výber jednej z dvoch rolí, vlastné pridelenia sa nemenia |
| policy | správca politík | Access – „Policies“, simulácia, publikovanie a obnova, čítanie prehľadov |
| auditor | bezpečnostný audítor | Access – „Audit logs“, „Audit reports“, zistenia a čítanie prehľadov vrátane politík |
| it | správca integrácie | Access – „Dashboard“, stav služieb a katalóg aplikácií |
| demo | obsluha ukážky | Access – „Demo Mode“, zmena služby používateľa reception |

Hotelové účty môžu po prepnutí do AIS Access podať žiadosť cez „Requests“. Vedúci v tejto časti rozhoduje o žiadostiach. Interné servisné identity nie sú prihlasovacie účty pre vyučujúceho. V staršej databáze môžu chýbať nové účty, preto odporúčame čistú inštaláciu.

## 3. Poradie skúšok

**Krátka ukážka (10–15 minút po spustení)** – TC-01, TC-06, TC-07 a otvorenie rozhodnutia v TC-09. Vopred otvorte profily reception, demo, manager, policy a auditor. Obnovte službu aj politiku.

**Úplné overenie** – TC-01 až TC-10 v poradí. Po zmene údajov v jednom profile znova vyberte položku ponuky v druhom. Zoznamy sa neobnovujú automaticky. V TC-06 a TC-07 nesmie zostať ďalšie aktívne povolenie ani zákaz z predchádzajúcich pokusov. TC-09 využíva zaznamenané odmietnutie z TC-06 alebo TC-07.

PEP je miesto kontroly v aplikácii, PIP získava dôveryhodné údaje, PAP poskytuje verziu pravidiel a OPA ako PDP rozhoduje. Keycloak overuje totožnosť. Výsledok operácie zaznamenáva audit. „Permit“ znamená povolenie, „Deny“ odmietnutie a „Error“ chybu vyhodnotenia. Samotné povolenie ešte nepotvrdzuje úspešný zápis.

## TC-01 – Prihlásenie a spoločná relácia

**Cieľ a komponenty.** Overiť jednotné prihlásenie cez Keycloak, oba klienty OIDC a kontrolu vstupu. **Účet, podmienky a údaje.** Nový profil, reception v službe, lokálne heslo.

1. Otvorte AIS Hotel. Do „Username or email“ zadajte reception, do „Password“ vložte lokálne heslo a stlačte „Sign In“. Má sa zobraziť „Bookings“ s rezerváciami 101 a 102.
2. Vľavo dole kliknite na „AIS Access“. Bez ďalšieho hesla sa otvorí „Requests“. Cez „AIS Hotel“ sa vráťte do hotela.
3. V spodnej časti postupne zvoľte SK, RU a EN, potom „Dark“, „Light“ a „System“. Ponuka sa preloží a farebná schéma sa zmení. Po obnovení stránky zostane výber uložený. Klávesom Tab prejdite na ďalší ovládací prvok, ktorého obrys sa zvýrazní.
4. Kliknite na ikonu „Sign out“ pri mene. Pri ďalšom otvorení oboch aplikácií v tomto profile sa vyžaduje prihlásenie.

**Úspech.** Prepnutie nežiada heslo, po odhlásení nefunguje pôvodná relácia. **Výsledok vývojára.** Prepnutie, zneplatnenie relácie, jazyky a témy overené v prehliadači. **Obnova.** Prihláste reception, nastavte EN a „System“.

![01 Prihlásenie](docs/assets/demonstration/01-login.png)
![02 Prepínač v hoteli](docs/assets/demonstration/02-hotel.png)
![03 Prechod do AIS Access](docs/assets/demonstration/03-access.png)

## TC-02 – H1: hosť, rezervácia a obsadenosť

**Cieľ a komponenty.** Prepojiť rezerváciu s izbou a overiť uloženie stavu v hotelovom systéme cez PEP a PostgreSQL. **Účet, podmienky a údaje.** AIS Hotel, reception v službe, nový hosť Livia Test a nová izba Danube 401.

1. „Guest profiles“ → „＋ Create“. Do „Name“ zadajte Livia Test, do „Email (example.org)“ zadajte livia.test@example.org. Stlačte „Save“. Na karte si poznačte číslo za #. Pri opakovaní použite inú adresu v doméne example.org.
2. „Rooms“ → „＋ Create“. Zadajte „Name“ Danube 401 a „Capacity“ 2. Po „Save“ skontrolujte „Available“ a poznačte si ID izby. Číslo v názve nie je ID. Pri opakovaní zvoľte nový názov.
3. „Bookings“ → „＋ Create“. Zadajte získané „Guest ID“ a „Room ID“ bez znaku #. V kalendári zvoľte „Arrival“ 7. mája 2032 a „Departure“ 10. mája 2032. Kliknite na „Save“. Očakávajte „Reserved“. Na čistej inštalácii sú obe nové ID zvyčajne 103.
4. Pri novej rezervácii stlačte „Checked in“. V „Rooms“ má byť príslušná izba „Occupied“. Vráťte sa do „Bookings“, stlačte „Checked out“ a v „Rooms“ overte „Available“.
5. Pri väčšom počte záznamov zadajte Danube do „Search“ v „Rooms“ a potvrďte tlačidlom „Search“. „Total matches“ počíta viditeľné výsledky, „Next“ a „Previous“ menia stranu. Prázdne hľadanie zobrazí celý povolený zoznam.

**Úspech.** Izba je obsadená iba počas pobytu. **Výsledok vývojára.** V prehliadači prešli vytvorenie aj oba prechody, API odmietlo prekrývajúci sa termín. Overené aj stránkovanie 31 izieb. **Obnova.** Odchod uvoľní izbu. Nové záznamy zostávajú v histórii, profil automaticky nevytvára účet Keycloak.

![04 Formulár rezervácie](docs/assets/demonstration/04-booking.png)

## TC-03 – H2: simulácia platby

**Cieľ a komponenty.** Overiť účtovníctvo, PEP a uloženie stavu faktúry. **Účet, podmienky a údaje.** AIS Hotel, finance, faktúra 101 v stave „Unpaid“, suma 145 EUR.

1. Otvorte „Invoices“ a nájdite #101. Porovnajte „Booking ID“ s rezerváciou 101.
2. Kliknite na „Paid“. Na karte sa zobrazí „Paid“ a ponúkne sa opačná operácia „Unpaid“. Obnovte stránku, stav má zostať uložený.
3. V profile reception skontrolujte, že „Invoices“ nie je medzi položkami recepcie. Priamu kontrolu servera ukazuje TC-05.

**Úspech.** Stav sa uloží bez skutočnej platby. **Výsledok vývojára.** Oba prechody úspešne vykonané cez UI a overené čítaním API. **Obnova.** Ako finance stlačte „Unpaid“ pri tej istej faktúre.

## TC-04 – H3: odstránenie poruchy

**Cieľ a komponenty.** Overiť technickú údržbu a podmienku pridelenia cez PIP a OPA. **Účet, podmienky a údaje.** AIS Hotel, maintenance, otvorená porucha #101 „Heating“.

1. Vyberte „Incidents“. Pri #101 overte „Room ID“ 101, „Assigned employee“ maintenance a „Open“.
2. Kliknite na „Done“. Po opätovnom výbere „Incidents“ je stav „Done“. Technik nevidí finančné údaje.
3. Kliknite na „Open“ na tej istej karte. Porucha je opäť otvorená.

**Úspech.** Obe zmeny sú viditeľné na pridelenej poruche. **Výsledok vývojára.** Prechody prešli cez UI aj API. **Obnova.** Ponechajte #101 v stave „Open“.

## TC-05 – H4: vlastný pobyt a samostatná skúška Swagger UI

**Cieľ a komponenty.** Overiť vlastníctvo na serveri cez hotel-api, PIP, OPA a Swagger UI. **Účet, podmienky a údaje.** guest v AIS Hotel, DOCS=true, pobyty 101 a 102. Použite iba vlastný dočasný token z lokálnej ukážky.

1. Otvorte „My stays“. Hosť guest má vidieť #101, nie #102. V osobitnom profile má guest2 opačný výsledok.
2. V profile guest stlačte F12 → „Network“. Obnovte stránku hotela, vyberte požiadavku GET s cestou /api/hotel-api/records/stay. V „Headers“ → „Request Headers“ vyhľadajte „Authorization“. Skopírujte iba hodnotu za slovom Bearer bez medzery. Token je krátkodobé tajomstvo. Nikam ho neposielajte a nerobte snímky hlavičiek.
3. V druhej karte otvorte http://localhost:8080/developer/ a vyberte „hotel-api“. Kliknite na „Authorize“, v časti „HTTPBearer“ vložte token bez predpony, potvrďte „Authorize“ a zatvorte dialóg cez „Close“. Nepoužívajte kľúč X-Service.
4. Rozbaľte **GET /api/hotel-api/records/{module}/{key}**. Stlačte „Try it out“. Vyplňte „module“ = stay, „key“ = 101 a stlačte „Execute“. V časti „Server response“ očakávajte 200 a záznam vlastníka guest.
5. Zmeňte iba „key“ na 102 a znova stlačte „Execute“. Očakávajte 403 a identifikátor rozhodnutia bez údajov druhého hosťa. Pri 401 obnovte token podľa kroku 2. Chyba 422 znamená neplatný vstup, 503 nedostupnú závislosť.
6. V „Authorize“ použite „Logout“, zatvorte kartu a vymažte schránku. Bez prihlásenia chránená operácia vracia 401. Po vykonaní požiadavky môže Swagger zobrazovať token aj v príklade príkazu curl.

**Úspech.** Rovnaký token dostane 200 a 403 pri zmene jediného ID. Priama požiadavka obchádza ponuku rozhrania, server však cudzie údaje neposkytne. **Výsledok vývojára.** Obidva kódy overené tlačidlom „Execute“. Overených päť schém, 33/33 operácií v bežnom režime a 35/35 v ukážkovom. **Obnova.** Ide iba o čítanie. Interné operácie ostatných služieb sú zámerne neprístupné cez bránu.

![12 Parametre požiadavky pred vykonaním](docs/assets/demonstration/12-swagger.png)

## TC-06 – S2: koniec služby a dočasný prístup

**Cieľ a komponenty.** Preukázať zmenu rozhodnutia bez odhlásenia cez PIP, PAP, OPA a chránený režim Demo. **Účty, podmienky a údaje.** Tri profily – reception, demo, manager. DEMO=true, pôvodná politika, bez iných povolení na rezervácie. Hosťovské údaje sú syntetické.

1. Ako reception otvorte „Bookings“ v hoteli. Vidíte aspoň #101 a #102. Ako demo v AIS Access otvorte „Demo Mode“ a kliknite na „End shift“. Očakávajte „Completed“.
2. V pôvodnej relácii reception znova kliknite na „Bookings“. Zobrazí sa „No visible records“. Pri zozname je odmietnutie jednotlivých záznamov vyjadrené prázdnym zoznamom.
3. Ako reception kliknite na „AIS Access“ → „Requests“. Vyberte „Resource“ = „Bookings“, „Action“ = „Read“, „Record ID“ = 101, „Seconds“ = 300, „Justification“ = Cover booking 101. Stlačte „Request access“. V zozname nájdite „Pending“. Čas plynie už od podania.
4. Ako manager v AIS Access otvorte „Requests“. Podľa mena, dôvodu a čísla 101 nájdite svoju žiadosť a kliknite pri nej na „Approve“. Stav sa zmení na „Approved“.
5. Ako reception cez „AIS Hotel“ otvorte „Bookings“. Napriek ukončenej službe vidíte iba #101. Ako manager v „Requests“ stlačte „Revoke“ pri tom istom riadku. Po novom výbere „Bookings“ recepcia opäť nevidí žiadnu rezerváciu.
6. Voliteľne zopakujte s 60 sekundami, schváľte hneď a namiesto odvolania počkajte do konca intervalu. Po obnovení žiadostí sa zobrazí „Expired“. Ako demo vždy stlačte „On shift“ a pri reception skontrolujte návrat oboch rezervácií.

**Úspech.** Výsledok sa mení v poradí všetky dostupné → žiadne → iba 101 → žiadne → pôvodné. **Výsledok vývojára.** Celá postupnosť overená v UI, vypršanie aj s 12-sekundovým povolením cez API. **Obnova.** Odvolajte zostávajúce povolenia z pokusu a obnovte službu aj po prerušení testu.

![09 Žiadosť o čítanie rezervácie](docs/assets/demonstration/09-request.png)

## TC-07 – S1: návrh, simulácia, schválenie a návrat

**Cieľ a komponenty.** Overiť oddelenie autora a schvaľovateľa, vyhodnotenie v OPA a zmenu verzie PAP. **Účty, podmienky a údaje.** policy, manager a reception v samostatných profiloch, služba zapnutá. Počas skúšky sa všetkým recepčným dočasne zakáže čítanie rezervácií. Použite iba skúšobnú inštaláciu.

1. Ako policy v AIS Access → „Policies“ nájdite v „Version history“ verziu so stavom „Active“. Zapíšte si jej číslo V. Ako reception skontrolujte viditeľné rezervácie.
2. Ako policy hore kliknite na „＋ New policy“. Nastavte „Role“ = „Reception“, „Resource“ = „Bookings“, „Action“ = „Read“, „Condition“ = „Always“, „Effect“ = „Deny“. „Valid from“ a „Valid until“ nechajte prázdne. Ponechajte „On shift“ a „Assigned“ začiarknuté. Stlačte „Save“.
3. V spodnej časti „Version history“ poznačte číslo novej verzie N so stavom „Draft“. Rozbaľte „Compare with“ pri N a skontrolujte pridaný zákaz. Stlačte pri N „Simulate“. Očakávajte „Deny“ a „Explicit denial“. Kliknite na „Save expectation · Deny“. Zhoda očakávania je označená „Completed“. Simulácia používa zvolené vstupy, nemení prístup recepcie.
4. Pri N kliknite na „Submit“. Očakávajte „Pending“. V profile reception znova otvorte „Bookings“. Rezervácie zostanú viditeľné. Ak očakávanie nesedí, opravte vstupy a zaznamenajte správny očakávaný výsledok ešte pred odoslaním.
5. Ako manager znova kliknite na „Policies“. V „Version history“ pri správnom N stlačte „Approve“. Ako policy znova otvorte „Policies“. Verzia N má stav „Approved“, verzia V je stále aktívna.
6. Ako policy pri N stlačte „Publish“. V profile reception kliknite na „Bookings“. Očakávajte „No visible records“. V histórii je N „Active“ a V „Archived“.
7. Ako policy pri pôvodnej verzii V stlačte „Restore“. Vznikne nová aktívna verzia s pravidlami z V. V profile reception znova vyberte „Bookings“. Záznamy sa vrátia.

**Úspech.** Až publikovanie ovplyvní reálnu operáciu, obnova nezmaže históriu. **Výsledok vývojára.** Simulácia, očakávanie, schválenie, publikovanie a obnova prešli. Pri súbežnej zmene pravidla pre zápis izby bol zastavený rozpracovaný zápis a ďalší pokus bol zamietnutý. **Obnova.** Po publikovaní vždy vykonajte krok 7. Neobnovujte náhodnú verziu z obrázka.

![05 Vizuálny editor](docs/assets/demonstration/05-policy.png)
![06 Výsledok simulácie](docs/assets/demonstration/06-simulation.png)
![07 Schválenie vedúcim](docs/assets/demonstration/07-approval.png)
![08 Publikovanie správcom](docs/assets/demonstration/08-publish.png)

## TC-08 – S3: preskúmanie prístupu

**Cieľ a komponenty.** Porovnať roly z IAM, pridelenia z hotela a pravidlá aj povolenia z PAP. **Účet, podmienky a údaje.** manager, stabilná aktívna verzia, používateľ reception a rezervácie.

1. V AIS Access ako manager otvorte „Users“. Vyhľadajte reception a overte rolu „Reception“. V „Access reviews“ vyberte „Account“ = reception a „Resource“ = „Bookings“. Kliknite na „Create“.
2. Rozbaľte prvý nový riadok podľa mena, času a stavu „Pending“. Overte verziu, „On shift“, „Assigned“, pravidlá a obdobia prípadných povolení. Prázdne pridelenia recepcie sú možné, rezervácie patria hosťom. Ide o snímku pri otvorení, nie o trvalý zoznam efektívnych práv.
3. Kliknite na „Record review“, ponechajte „Keep“, zadajte „Justification“ = Shift confirmed a stlačte „Save“. Znova rozbaľte riadok. Má obsahovať rozhodnutie, čas, meno vedúceho a dôvod.
4. Voliteľné varianty vyžadujú vždy novú revíziu. „Request policy change“ s dôvodom Review shift rule zaznamená odporúčanie bez zmeny aktívnej politiky. Pre „Revoke“ najprv zopakujte kroky 1–4 TC-06, potom vytvorte revíziu. Zvoľte „Revoke“, vyberte číslo platného povolenia pre 101, zadajte Scope ended a stlačte „Save“. V „Requests“ skontrolujte „Revoked“.

**Úspech.** Rozhodnutie sa uloží s dôvodom a uzavretá revízia nemá tlačidlo na ďalšie rozhodnutie. **Výsledok vývojára.** „Keep“ overené cez UI, všetky tri možnosti, prázdny dôvod aj duplicitné uzavretie cez API. **Obnova.** „Keep“ nič nemení. Pri variante s odvolaním obnovte „On shift“ účtom demo. Históriu ponechajte.

![10 Rozhodnutie pri revízii](docs/assets/demonstration/10-review.png)

## TC-09 – S4: sledovanie rozhodnutia a audítorská správa

**Cieľ a komponenty.** Prepojiť rozhodnutie OPA s atribútmi, historickým pravidlom a výsledkom operácie cez audit-service a PAP. **Účet, podmienky a údaje.** auditor po TC-06 alebo TC-07. Použite odmietnutie pre reception.

1. V AIS Access otvorte „Audit logs“. Zadajte „User“ = reception, „Result“ = „Deny“, ostatné filtre nechajte prázdne alebo „All“. Stlačte „Search“. Vyberte riadok booking/collection. Prejdite aj na „Next“, ak je viac ako 25 zhôd. Horné počty patria zobrazenej strane, „Total matches“ celému výberu.
2. Rozbaľte rozhodnutie. Poznačte UUID pri „Decision trace“. Sledujte „Enforcement point“, „Request validation“, „Trusted attributes“, „Policy snapshot“, „Rule evaluation“ a „Audit write“. Pri zamietnutí očakávajte „Blocked“. „Unknown“ označuje chýbajúce potvrdenie, nie úspech. Kolekcia uvádza „Record list“. Podrobné pravidlá konkrétneho ID skúmajte napríklad pri odmietnutí guest zo skúšky TC-05.
3. Pod „Policy digest“ rozbaľte „Policies · v…“. Pri novej udalosti uvidíte uložené pravidlá. Ak archív starej udalosti chýba, „Service unavailable“ nie je dôvod nahradiť ho dnešnou politikou.
4. V tom istom detaile vyplňte „Finding“ = Denied booking read a „Recommendation“ = Verify reception shift. Vyberte „Access reviews“ a stlačte „Save“. Otvorte „Audit reports“. Porovnajte ID, text a odporúčanie so zaznamenanou udalosťou.
5. V „Audit logs“ vymažte ostatné filtre a vyhľadajte uložené UUID cez „Search“. Na potvrdenie povolenia zvoľte „Result“ = „Permit“ bez UUID. Pri dokončenej operácii očakávajte „Completed“.

**Úspech.** Zistenie odkazuje na správne rozhodnutie bez priamej zmeny práv. **Výsledok vývojára.** Overené vytvorenie správy, vyhľadanie a odporúčanie aj pre udalosť za prvými 100 záznamami, kontrola odtlačku a pri výpadku OPA aj „Error“ s neznámym výsledkom. Pri ručnej skúške služby nevypínajte. **Obnova.** Vymažte filtre, správu ponechajte ako dôkaz.

![11 Rozhodnutie a kontext](docs/assets/demonstration/11-trace.png)
![13 Uložená správa](docs/assets/demonstration/13-report.png)

## TC-10 – Aktivácia roly a zastupovanie pri upratovaní

**Cieľ a komponenty.** Overiť výber pridelenej roly, vlastníctvo úlohy a časovo obmedzené zastupovanie cez IAM, PIP a OPA. **Účty, podmienky a údaje.** Nová relácia duty, housekeeping, manager. Úloha 102 patrí housekeeping2, bez starších povolení na 102.

1. Prihláste duty do AIS Hotel. Na „Activate role“ vyberte „Reception“. Otvoria sa „Bookings“. V ľavom dolnom výbere „Activate role“ zvoľte „Housekeeping“. Zobrazí sa „Cleaning“ bez ponuky „Bookings“. Účet duty nepreberá cudzie pridelenia a zoznam môže byť prázdny.
2. V samostatnom profile housekeeping v „Cleaning“ skontrolujte #101, nie #102. Prepnite na „AIS Access“ → „Requests“. Vyberte „Resource“ = „Cleaning“, „Action“ = „Read“, „Record ID“ = 102, „Seconds“ = 300, „Justification“ = Cover second floor. Kliknite na „Request access“.
3. Ako manager otvorte „Requests“, pri žiadosti housekeeping pre 102 stlačte „Approve“. Ako housekeeping sa vráťte do „AIS Hotel“ → „Cleaning“. Zobrazí sa aj #102 „Towels“. Povolené je iba čítanie, úlohu nemeňte.
4. Ako manager stlačte „Revoke“ na príslušnom riadku. Ako housekeeping znova otvorte „Cleaning“. Úloha 102 zmizne a 101 zostane.

**Úspech.** Aktivácia inej roly obmedzí ponuku a zastupovanie neprepíše vlastníka. **Výsledok vývojára.** Prepnutie aj zastupovanie prešli v prehliadači, API odmietlo aktiváciu nepridelenej roly manager. **Obnova.** Odvolajte povolenie a odhláste duty.

## 4. Problémy, zastavenie a bezpečné opakovanie

- Ak Docker neodpovedá, spustite Docker Engine alebo Docker Desktop. Pri obsadenom porte pred prvým štartom zmeňte PORT napríklad na 8091 a rovnaké číslo použite vo všetkých adresách. Nemeňte port už inicializovaného prostredia.
- Pri 502 počkajte na Keycloak, overte `docker compose ps -a` a prípadne spustite `docker compose restart gateway`. Diagnostika – `docker compose logs --tail 30 gateway hotel-api pap-service`. Pred zdieľaním odstráňte citlivé údaje.
- Pri chýbajúcom „Demo Mode“ alebo 404 na dokumentácii skontrolujte prepínače a spustite `docker compose up -d`. Na ovládanie zmeny služby použite demo, nie manager.
- Pri problémoch s prihlásením overte pôvodný súbor .env a použite čistý profil. Import účtov sa pri existujúcej databáze neopakuje. Pri „Refresh and retry“ obnovte záznam a overte jeho aktuálnu verziu. Pri prázdnom zozname skontrolujte aktívnu rolu, službu, filtre, platnosť povolenia a explicitné zákazy.
- Bežný reštart bez straty údajov – `docker compose stop`, potom `docker compose up -d`. Na ukončenie použite `docker compose down` bez príznaku na odstránenie zväzkov.
- Pre čisté opakovanie zastavte skúšobný projekt, naklonujte vetvu do nového adresára s iným názvom, vytvorte nový .env a použite nový názov projektu, napríklad `docker compose -p ais-sk-test2 up --build -d`. Ďalšie príkazy pre túto kópiu vždy píšte s rovnakým `-p ais-sk-test2`. Pôvodný zväzok ani jeho .env nemažte. Na zdieľanej inštalácii nespúšťajte automatické testy výpadkov.

## 5. Záznam vyučujúceho

Výsledky uvedené pri scenároch patria vývojárskym skúškam. Vlastné hodnotenie zaznačte v jednom z troch stĺpcov. Pri odchýlke doplňte číslo verzie alebo rozhodnutia bez prihlasovacích údajov.

| ID | Scenár | Očakávanie | PASS | FAIL | NOT TESTED | Poznámky |
|---|---|---|---|---|---|---|
| TC-01 | Prihlásenie | Spoločná relácia, odhlásenie a zmena témy | | | | |
| TC-02 | Rezervácia | Obsadenie a uvoľnenie izby | | | | |
| TC-03 | Faktúra | Uložená a vrátená simulovaná úhrada | | | | |
| TC-04 | Údržba | Dokončenie a opätovné otvorenie poruchy | | | | |
| TC-05 | Pobyt | 200 pre vlastný a 403 pre cudzí pobyt | | | | |
| TC-06 | Služba a S2 | Povolenie iba pre 101 do odvolania | | | | |
| TC-07 | S1 | Zákaz po publikovaní a úspešná obnova | | | | |
| TC-08 | S3 | Uložené odôvodnené rozhodnutie | | | | |
| TC-09 | S4 | Zhoda ID rozhodnutia a správy | | | | |
| TC-10 | Roly a zastupovanie | Prístup k úlohe 102 iba počas zastupovania | | | | |

- [ ] Zrušil/a som skúšobné povolenia a obnovil/a službu recepcie.
- [ ] Overil/a som návrat k pôvodným pravidlám a odhlásil/a účty.
- [ ] Uložil/a som poznámky bez hesiel a tokenov.
