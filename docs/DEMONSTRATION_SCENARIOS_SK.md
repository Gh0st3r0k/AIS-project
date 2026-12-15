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

## 3. Ako overiť dynamickú autorizáciu

**Prihlásenie (autentifikácia)** overuje totožnosť v Keycloak. **Autorizácia** rozhoduje pri každej požiadavke, či prihlásená osoba smie vykonať konkrétnu operáciu. V týchto skúškach zmeníme vždy jednu podmienku. Sledujte, ako sa zmení prístup toho istého účtu k tomu istému záznamu bez ďalšieho zadávania hesla.

**Pred každým testom** otvorte pre každý uvedený účet samostatný profil prehliadača. Názov pred každým krokom je presné prihlasovacie meno. Pri zmene osoby prejdite do jej profilu a pôvodný nechajte prihlásený. Používajte anglické rozhranie EN, prázdne vyhľadávanie a izolované skúšobné údaje. Všetky číselné ID platia pre pôvodné údaje. Pred ďalším testom vždy vykonajte obnovu, aj keď skúšku prerušíte.

| Kde pracovať | Adresa |
|---|---|
| Hotel | http://localhost:8080/hotel/ |
| Access | http://localhost:8080/admin/ |
| Swagger | http://localhost:8080/developer/ |

**Čo je dôkazom.** Samotná zmena ponuky nestačí. Zopakujte čítanie alebo zápis a porovnajte výsledky. Detail záznamu vracia 200 pri povolení, 403 pri zamietnutí a 401 pri neplatnom prihlásení. Zoznam môže vrátiť 200 aj s textom "No visible records", pretože obsahuje len povolené položky. Stará karta môže na obrazovke zostať až do ďalšej požiadavky. Kliknutím na príslušnú položku ponuky načítate aktuálne údaje. Chyba 409 označuje konflikt, 503 nedostupnosť služby. Ani jedna z nich nedokazuje očakávaný zákaz.

**Krátka ukážka (10–15 minút)** – TC-03 a TC-09 spolu, potom TC-06 a TC-07. Vopred otvorte profily finance, manager, auditor, reception, demo a policy. **Úplné overenie** – TC-01 až TC-10. V TC-03 si odložte identifikátor odmietnutia pre TC-09. Testy TC-04 a TC-07 menia pravidlá pre celú rolu, preto ich nevykonávajte súbežne.

### Pomôcka pre Swagger pri TC-01 a TC-05

1. **duty (TC-01) alebo guest (TC-05) · Hotel** – po prihlásení a prípadnej aktivácii roly stlačte F12 → "Network". Znova kliknite na "Bookings" alebo "My stays". Pri požiadavke GET s cestou /api/hotel-api/records/booking alebo /api/hotel-api/records/stay otvorte "Headers" → "Request Headers" → "Authorization". Skopírujte iba hodnotu za slovom Bearer bez medzery.
2. **Ten istý účet duty alebo guest · Swagger** – v druhej karte toho istého profilu otvorte "hotel-api" → "Authorize". Do "HTTPBearer" vložte token bez predpony, potvrďte "Authorize" a "Close". Nepoužívajte X-Service ani token z Access.
3. **duty alebo guest · Swagger** – rozbaľte **GET /api/hotel-api/records/{module}/{key}** → "Try it out". Vyplňte "module" a "key" podľa testu. Pri každom opakovaní stlačte "Execute" a čítajte skutočný kód v "Server response". Pri neočakávanom 401 obnovte token z Hotela a zopakujte porovnanie. Nezamieňajte vypršanie tokenu so zmenou práv.
4. **duty alebo guest · Swagger** – až po dokončení scenára zvoľte "Authorize" → "Logout", zatvorte kartu a vymažte schránku. Token je tajný. Neposielajte ho ani nefotografujte hlavičky či vygenerovaný príkaz curl.

![12 Vyplnenie parametrov pre účet guest pred vykonaním](assets/demonstration/12-swagger.png)

## TC-01 – Aktívna rola a platnosť relácie

**Prihláste sa:** `duty` → Hotel. Jeden účet, jeden profil, nová relácia.
**Cieľ a komponenty:** Keycloak, aktivácia pridelenej roly, PIP a OPA. Pri čítaní rezervácie 101 odlíšte zmenu roly od ukončenia relácie.

1. **duty · Hotel** – do "Username or email" zadajte duty, do "Password" lokálne heslo a stlačte "Sign In". Na obrazovke "Activate role" vyberte "Reception". Ak už je rola aktívna, použite výber vľavo dole.
2. **duty · Swagger** – podľa pomôcky nastavte "module" = booking a "key" = 101. "Execute" → **200**, údaje rezervácie.
3. **duty · Hotel → Swagger** – v dolnom výbere "Activate role" prepnite na "Housekeeping". V Hoteli sa zobrazí "Cleaning". V pôvodnej karte Swagger zopakujte tú istú požiadavku bez zmeny tokenu → **403**.
4. **duty · Hotel → Swagger** – prepnite späť na "Reception". Rovnaké "Execute" → **200**.
5. **duty · Hotel → Swagger** – kliknite na "Sign out" pri mene v Hoteli. Na stránke sa objaví prihlásenie. Ihneď zopakujte požiadavku so starým tokenom v Swaggeri → **401**.

**Úspech:** 200 → 403 → 200 počas jednej relácie, až po odhlásení 401. **Overenie vývojára:** prehliadač a priame API potvrdili túto postupnosť. **Obnova:** duty sa odhlási aj zo Swaggera podľa pomôcky.

![01 Prihlásenie](assets/demonstration/01-login.png)

## TC-02 – H1: rovnaká rola, rozdielna pracovná služba

**Prihláste sa:** `reception2` → Hotel, `manager` → Hotel, `reception` → Hotel v troch profiloch.
**Cieľ a komponenty:** PIP načíta službu konkrétneho zamestnanca, OPA vyhodnotí čítanie "Bookings". Pred skúškou je reception v službe a reception2 mimo služby. Oba účty majú rolu Reception a nemajú dočasné povolenie.

1. **reception · Hotel** – otvorte "Bookings". Vidíte #101 a #102. Cez "AIS Access" prejdite do "Requests" a cez "AIS Hotel" sa vráťte bez nového hesla. Tento profil ponechajte ako kontrolný.
2. **reception2 · Hotel** – kliknite na "Bookings". Očakávajte "No visible records".
3. **manager · Hotel** – otvorte "Staff shifts". Nájdite riadok **reception2** (#102) a kliknite na "On shift". Na karte sa zobrazí nový stav a tlačidlo "End shift".
4. **reception2 · Hotel** – bez odhlásenia znova kliknite na "Bookings". Teraz vidíte #101 a #102. Číslo smeny #102 neurčuje číslo povolenej rezervácie.
5. **manager · Hotel** – v "Staff shifts" pri reception2 stlačte "End shift".
6. **reception2 · Hotel** – po novom kliknutí na "Bookings" je zoznam opäť prázdny.
7. **reception · Hotel** – obnovte "Bookings". Obe rezervácie zostali viditeľné.

**Úspech:** zmenili sa práva iba zamestnanca reception2. **Overenie vývojára:** detail booking/101 pre reception2 vrátil 403 → 200 → 403. **Obnova:** manager ponechá reception2 mimo služby a reception v službe.

![02 Rezervácie účtu reception](assets/demonstration/02-hotel.png)
![03 Prepnutie do Access cez SSO](assets/demonstration/03-access.png)

## TC-03 – H2: pokus o platbu zo starej obrazovky

**Prihláste sa:** `finance` → Hotel a `manager` → Hotel.
**Cieľ a komponenty:** overiť, že hotelový PEP pred zápisom znova vyžiada rozhodnutie OPA. Faktúra #101 je "Unpaid", finance je v službe. Platba je simulovaná.

1. **finance · Hotel** – otvorte "Invoices". Na #101 nájdite tlačidlo "Paid". **Neobnovujte túto stránku** a zatiaľ na tlačidlo neklikajte.
2. **manager · Hotel** – v "Staff shifts" pri finance (#106) kliknite na "End shift".
3. **finance · Hotel** – na pôvodnej karte #101 stlačte "Paid". Očakávajte "Access denied" a identifikátor rozhodnutia. Zapíšte si jeho UUID pre TC-09. Potom kliknite na "Invoices". Zoznam má byť prázdny.
4. **manager · Hotel** – pri finance v "Staff shifts" kliknite na "On shift".
5. **finance · Hotel** – znova vyberte "Invoices". #101 musí byť stále "Unpaid". Stlačte "Paid" a overte, že rovnaká operácia už prešla a stav je "Paid".
6. **finance · Hotel** – pri #101 stlačte "Unpaid" a overte pôvodný stav.

**Úspech:** viditeľné tlačidlo neumožnilo zápis po skončení služby. **Overenie vývojára:** pôvodná obrazovka vrátila 403, po obnove služby oba zápisy prešli. **Obnova:** manager zapne službu finance a finance ponechá #101 neuhradenú.

![14 Rovnaké tlačidlo po ukončení služby a zamietnutie serverom](assets/demonstration/14-refused.png)

## TC-04 – H3: technik smie čítať poruchu, ale dočasne ju nesmie upraviť

**Prihláste sa:** `maintenance` → Hotel, `policy` → Access, `manager` → Access.
**Cieľ a komponenty:** PAP, OPA a PEP údržby oddelia čítanie od zápisu pri rovnakom priradení. Porucha #101 "Heating" je otvorená a pridelená maintenance. Pracujte na vlastnom skúšobnom prostredí.

1. **maintenance · Hotel** – otvorte "Incidents". Pri #101 overte "Open" a tlačidlo "Done". Ponechajte obrazovku otvorenú.
2. **policy · Access** – v "Policies" → "Version history" poznačte číslo verzie "Active" ako V. Kliknite na "＋ New policy". Nastavte "Role" = "Technician", "Resource" = "Incidents", "Action" = "Update", "Condition" = "Always", "Effect" = "Deny". Dátumy ponechajte prázdne. Stlačte "Save".
3. **policy · Access** – pri najnovšej verzii "Draft" N stlačte "Simulate". Overte "Deny" a stlačte "Submit". Verzia je "Pending".
4. **manager · Access** – znova otvorte "Policies" → "Version history". Pri N stlačte "Approve".
5. **policy · Access** – znova vyberte "Policies". Pri N so stavom "Approved" kliknite na "Publish".
6. **maintenance · Hotel** – na pôvodnej karte #101 stlačte "Done". Výsledok musí byť "Access denied". Znova otvorte "Incidents". Porucha je stále viditeľná a má stav "Open". Zákaz sa týka iba zápisu.
7. **policy · Access** – v "Version history" pri pôvodnej verzii V so stavom "Archived" kliknite na "Restore".
8. **maintenance · Hotel** – na tej istej poruche kliknite na "Done". Stav sa zmení na "Done". Stlačte "Open" na vrátenie pôvodného stavu.

**Úspech:** čítanie zostalo povolené, zápis bol zamietnutý iba počas účinnosti zákazu. **Overenie vývojára:** zápis vrátil 403, čítanie prešlo a po obnove prešiel zápis. **Obnova:** policy obnoví pravidlá V aj pri prerušení skúšky, maintenance ponechá poruchu otvorenú.

## TC-05 – H4: zmena vlastníka toho istého pobytu

**Prihláste sa:** `guest`, `guest2` a `reception` → Hotel v troch profiloch.
**Cieľ a komponenty:** PIP zistí aktuálneho vlastníka a OPA ochráni pobyt pred prístupom cez cudzie ID. Použite iba syntetickú rezerváciu #101 v stave "Reserved", "Guest ID" 101, účet reception v službe. DOCS=true. Nemeňte dátumy ani izbu.

1. **guest · Hotel → Swagger** – v "My stays" vidíte #101. Podľa pomôcky nastavte "module" = stay, "key" = 101 → **200**. Skontrolujte aj 102 → **403**, potom vráťte "key" na **101** a ďalej ho nemeňte.
2. **guest2 · Hotel** – v "My stays" je #102, nie #101.
3. **reception · Hotel** – "Bookings" → na karte **#101** kliknite na "Edit". Poznačte si pôvodné "Guest ID" 101. Zmeňte iba "Guest ID" na **102** a stlačte "Save". Na karte #101 je teraz guest2. Nevytvárajte novú rezerváciu.
4. **guest · Hotel → Swagger** – znova vyberte "My stays". #101 zmizla. Stlačte "Execute" pri rovnakom stay/101 → **403** bez údajov nového vlastníka.
5. **guest2 · Hotel** – znova otvorte "My stays". Vidíte aj #101.
6. **reception · Hotel** – v "Bookings" pri #101 cez "Edit" vráťte "Guest ID" na **101** a stlačte "Save".
7. **guest · Swagger** – zopakujte stay/101 → **200**. Odhláste sa zo Swaggera.
8. **guest2 · Hotel** – znova kliknite na "My stays". #101 už nevidíte.

**Úspech:** pri nezmenenom ID pobytu a nezmenených rolách sa prístup oboch hostí obrátil a potom vrátil. **Overenie vývojára:** API pre guest 200 → 403 → 200, pre guest2 403 → 200 → 403. Samostatne boli cez Swagger overené 200 a 403. **Obnova:** reception skontroluje pôvodného vlastníka #101. Ak "Edit" chýba, nepoužívajte už ukončený pobyt.

![04 Polia Guest ID a Room ID na ilustrácii vytvárania. V teste použite Edit pri #101.](assets/demonstration/04-booking.png)

## TC-06 – S2: prístup mimo služby iba na obmedzený čas

**Prihláste sa:** `reception` → Hotel, `demo` → Access, `manager` → Access.
**Cieľ a komponenty:** PIP poskytne stav služby, PAP eviduje žiadosť a OPA kontroluje rozsah a čas. DEMO=true, reception v službe, žiadna aktívna výnimka. Použite iba záznam 101.

1. **reception · Hotel** – otvorte "Bookings". Vidíte minimálne #101 a #102.
2. **demo · Access** – "Demo Mode" → "End shift". Počkajte na "Completed". Táto zmena sa týka účtu reception.
3. **reception · Hotel** – kliknite na "Bookings". Zobrazí sa "No visible records". Bez odhlásenia kliknite na "AIS Access" → "Requests".
4. **reception · Access** – vyplňte "Resource" = "Bookings", "Action" = "Read", "Record ID" = 101, "Seconds" = 300 a "Justification" = Cover booking 101. Stlačte "Request access". Stav je "Pending". Čas plynie od podania žiadosti.
5. **reception · Hotel** – cez "AIS Hotel" sa vráťte do "Bookings". Pred schválením ešte stále nevidíte #101.
6. **manager · Access** – vyberte "Requests", nájdite riadok reception s dôvodom Cover booking 101 a stlačte "Approve". Skontrolujte "Approved".
7. **reception · Hotel** – znova kliknite na "Bookings". Vidíte **iba #101**, nie #102. Služba zostáva vypnutá.
8. **manager · Access** – v "Requests" pri tom istom riadku kliknite na "Revoke". Očakávajte "Revoked".
9. **reception · Hotel** – znova otvorte "Bookings". #101 už nevidíte. Pre variant s vypršaním zopakujte kroky 4–7 so 60 sekundami. Vynechajte krok 8, počkajte do konca intervalu a znova otvorte zoznam. Po uplynutí času má byť prázdny.
10. **demo · Access** – "Demo Mode" → "On shift".
11. **reception · Hotel** – v "Bookings" znova vidíte #101 aj #102.

**Úspech:** bez nového prihlásenia sa výber zmení z oboch záznamov na žiadny, potom iba 101, žiadny a opäť oba. **Overenie vývojára:** schválenie a odvolanie overené v UI, vypršanie aj cez API s intervalom 12 sekúnd. **Obnova:** manager odvolá zostávajúce skúšobné povolenia a demo obnoví službu.

![09 Žiadosť účtu reception](assets/demonstration/09-request.png)

## TC-07 – S1: výslovný zákaz má prednosť pred platnou výnimkou

**Prihláste sa:** `reception` → Hotel, `demo`, `manager` a `policy` → Access v samostatných profiloch.
**Cieľ a komponenty:** rozlíšiť návrh, schválenie a publikovanie v PAP a preukázať prioritu zákazu v OPA. Počas porovnania musí zostať reception mimo služby a výnimka pre 101 musí byť stále platná.

1. **demo · Access** – v "Demo Mode" kliknite na "End shift".
2. **reception · Hotel → Access** – overte prázdne "Bookings". Prejdite na "AIS Access" → "Requests". Zadajte "Bookings", "Read", "Record ID" 101, "Seconds" **900**, "Justification" Test priority 101. Kliknite na "Request access".
3. **manager · Access** – v "Requests" pri Test priority 101 stlačte "Approve".
4. **reception · Hotel** – cez "AIS Hotel" otvorte "Bookings". Musí byť viditeľná iba #101. Ak ju nevidíte, najprv skontrolujte platnosť výnimky.
5. **policy · Access** – v "Policies" → "Version history" poznačte číslo aktuálnej verzie "Active" ako V. Kliknite na "＋ New policy". Vyberte "Role" = "Reception", "Resource" = "Bookings", "Action" = "Read", "Condition" = "Always", "Effect" = "Deny". Dátumy ponechajte prázdne. Stlačte "Save".
6. **policy · Access** – pri novom návrhu N v "Version history" rozbaľte "Compare with". Overte pridaný zákaz. Kliknite na "Simulate" → "Deny", potom na "Save expectation · Deny" → "Completed". Simulátor skúša vybrané vstupy návrhu bez živých výnimiek. Kliknite na "Submit" → "Pending".
7. **manager · Access** – otvorte "Policies" → "Version history". Pri N kliknite na "Approve". Politika je schválená, ale ešte neúčinkuje.
8. **reception · Hotel** – kliknite na "Bookings". #101 je stále prístupná.
9. **policy · Access** – znova otvorte "Policies". Pri N so stavom "Approved" kliknite na "Publish".
10. **reception · Hotel** – znova otvorte "Bookings". Očakávajte prázdny zoznam. V Access → "Requests" overte, že Test priority 101 má naďalej stav "Approved" a čas ešte neuplynul. Ak uplynul, výsledok je nejednoznačný a test treba po obnove zopakovať.
11. **policy · Access** – v "Version history" kliknite na "Restore" pri pôvodnej verzii V so stavom "Archived". Vznikne nová verzia s pôvodnými pravidlami.
12. **reception · Hotel** – vráťte sa do "Bookings". Bez novej žiadosti a stále mimo služby sa objaví iba #101.
13. **manager · Access** – pri Test priority 101 kliknite na "Revoke".
14. **demo · Access** – v "Demo Mode" kliknite na "On shift".

**Úspech:** pri rovnakej platnej výnimke je #101 dostupná pred publikovaním, nedostupná počas zákazu a opäť dostupná po obnove. **Overenie vývojára:** pri platnom povolení vrátil detail booking/101 pred publikovaním 200, po publikovaní 403 a po obnove 200. **Obnova:** aj pri prerušení policy obnoví V po publikovaní, manager odvolá výnimku a demo zapne službu.

![05 Účet policy nastavuje zákaz](assets/demonstration/05-policy.png)
![06 Simulácia návrhu](assets/demonstration/06-simulation.png)
![07 Účet manager schvaľuje konkrétnu verziu](assets/demonstration/07-approval.png)
![08 Účet policy publikuje schválenú verziu](assets/demonstration/08-publish.png)

## TC-08 – S3: odvolanie práva priamo pri revízii

**Prihláste sa:** `reception` → Hotel, `demo` a `manager` → Access.
**Cieľ a komponenty:** preukázať, že uzavretie revízie s rozhodnutím "Revoke" zmení živý prístup cez PAP a OPA. Začnite bez iného povolenia na 101, počas skúšky nemeňte verziu politiky.

1. **demo · Access** – "Demo Mode" → "End shift".
2. **reception · Hotel → Access** – skontrolujte prázdne "Bookings". Prejdite do "AIS Access" → "Requests". Vyberte "Bookings", "Read", zadajte "Record ID" 101, "Seconds" 300 a "Justification" Review 101. Kliknite na "Request access".
3. **manager · Access** – v "Requests" schváľte Review 101 cez "Approve". V tejto skúške na stránke žiadostí nepoužívajte "Revoke".
4. **reception · Hotel** – v "Bookings" skontrolujte, že čítate iba #101.
5. **manager · Access** – v "Users" skontrolujte účet reception a rolu "Reception". V "Access reviews" vyberte "Account" = reception, "Resource" = "Bookings" a kliknite na "Create". Revízia musí vzniknúť až po schválení výnimky.
6. **manager · Access** – rozbaľte najnovší riadok "Pending". Overte "On shift" = "No", kandidátske pravidlá a platnú výnimku pre 101. Číslo za # pri výnimke je číslo povolenia, nasledujúce 101 je ID rezervácie. Snímka pri otvorení revízie sama práva nemení.
7. **manager · Access** – kliknite na "Record review". Zmeňte predvolené "Keep" na **"Revoke"**, vyberte správne povolenie pre 101, do "Justification" zadajte Scope ended a stlačte "Save". V "Requests" overte "Revoked". Ak je ponuka prázdna, skontrolujte vypršanie a čas vytvorenia revízie.
8. **reception · Hotel** – znova kliknite na "Bookings". #101 musí okamžite zmiznúť, aj keď pôvodný čas platnosti ešte neuplynul.
9. **demo · Access** – zapnite "On shift".
10. **reception · Hotel** – po obnovení "Bookings" opäť čítate rezervácie na základe služby.

**Úspech:** prístup sa stratí po uzavretí revízie bez samostatného odvolania cez "Requests". **Overenie vývojára:** detail 101 prešiel sledom 403 → 200 → 403 → 200. "Keep" ponecháva práva, "Request policy change" iba odošle odporúčanie. **Obnova:** demo zapne službu, manager skontroluje ukončenie výnimky. Históriu ponechajte.

![10 Príklad snímky revízie, predvolená voľba Keep](assets/demonstration/10-review.png)
![16 Účet manager zvolil Revoke a konkrétne povolenie](assets/demonstration/16-review.png)

## TC-09 – S4: prečo tá istá platba raz neprešla a potom prešla

**Prihláste sa:** `auditor` → Access. Na vytvorenie dvojice udalostí potrebujete aj `finance` a `manager` → Hotel.
**Cieľ a komponenty:** porovnať dôkazy PIP, OPA, PEP a audit-service pre **finance / invoice/101 / Update**. Použite dvojicu udalostí z TC-03. Ak chýba, vykonajte najprv TC-03 vrátane obnovy. ID na obrázku je len príklad.

1. **auditor · Access** – v "Audit logs" vložte do "Search" UUID z odmietnutej platby TC-03 a stlačte "Search". Ak ste ID nezaznamenali, nastavte "User" = finance, "Action" = "Update", "Result" = "Deny" a vyhľadajte invoice/101 podľa času.
2. **auditor · Access** – rozbaľte riadok "Deny". V "Decision trace" overte "Blocked", "On shift" = "No", "Decision reason" = "Default denial" a zapíšte si "Version" a "Policy digest". Rozbaľte "Policies · v…" a nájdite pravidlo pre "Accountant", "Invoices", "Update" a "On shift". Chýbajúci historický archív nenahrádzajte súčasnou politikou.
3. **auditor · Access** – vymažte UUID, nastavte "User" = finance, "Action" = "Update", "Result" = "Permit", ostatné filtre na "All" alebo prázdne. Stlačte "Search". Nájdite prvý úspešný zápis invoice/101 po odmietnutí z TC-03 podľa času. Očakávajte "On shift" = "Yes", "Completed" a rovnakú verziu a odtlačok politiky. Rozhodnutia majú rozličné UUID. Ak sa líši verzia, zopakujte TC-03 bez súbežného publikovania.
4. **auditor · Access** – vráťte "Result" na "All", vyhľadajte pôvodné UUID odmietnutia a rozbaľte ho. Vyplňte "Finding" = Payment outside shift, "Recommendation" = Verify finance shift, vyberte "Access reviews" a kliknite na "Save".
5. **auditor · Access** – v "Audit reports" overte ID odmietnutia, účet finance, text a odporúčanie. Správa sama nemení oprávnenia. Pre "Unknown" chýba potvrdenie výsledku operácie, preto taký riadok nemožno započítať ako úspešnú platbu.

**Úspech:** pri totožnom účte, zdroji, akcii aj verzii sa líši stav služby a výsledok. Správa sa viaže na odmietnutie. **Overenie vývojára:** vyhľadanie podľa UUID, filtrovanie odmietnutej platby a uloženie správy prešli. **Obnova:** auditor vymaže filtre a ponechá správu. Manager skontroluje zapnutú službu finance.

![15 Vyhľadanie odmietnutia účtu finance podľa UUID](assets/demonstration/15-audit.png)
![17 Správa s rovnakým ID zamietnutej platby](assets/demonstration/17-report.png)

Pre porovnanie s TC-06 môže **auditor · Access** nastaviť "User" = reception a "Result" = "Deny", vymazať ostatné filtre a kliknúť na "Search". Pri booking/collection sa ukladá spoločné rozhodnutie o zozname. Nezamieňajte ho s detailom konkrétnej faktúry.

![11 Príklad rozhodnutia o zozname rezervácií](assets/demonstration/11-trace.png)
![13 Príklad správy o rezerváciách](assets/demonstration/13-report.png)

## TC-10 – H1: pridelenie úlohy verzus dočasné zastupovanie

**Prihláste sa:** `housekeeping` → Hotel, `housekeeping2` → Hotel, `manager` → Hotel a cez prepínač aj Access.
**Cieľ a komponenty:** rozlíšiť pridelenie pracovníka v PIP od výnimky v PAP. Úloha #102 "Towels" musí byť otvorená, pridelená housekeeping2 a bez platnej výnimky. Obaja pracovníci majú rovnakú rolu.

1. **housekeeping · Hotel** – vyberte "Cleaning". Úlohu #101 vidíte, #102 nie.
2. **housekeeping2 · Hotel** – v "Cleaning" potvrďte, že #102 vidíte.
3. **manager · Hotel** – v "Cleaning" pri #102 stlačte "Edit", zmeňte iba "Assigned employee" na housekeeping a kliknite na "Save".
4. **housekeeping · Hotel** – znova vyberte "Cleaning". #102 pribudla.
5. **housekeeping2 · Hotel** – znova vyberte "Cleaning". #102 zmizla.
6. **manager · Hotel** – pri #102 cez "Edit" vráťte "Assigned employee" na housekeeping2 a stlačte "Save".
7. **housekeeping · Hotel → Access** – skontrolujte, že #102 opäť nevidíte. Prejdite do "AIS Access" → "Requests". Vyberte "Resource" = "Cleaning", "Action" = "Read", "Record ID" = 102, "Seconds" = 300 a "Justification" = Cover second floor. Kliknite na "Request access".
8. **manager · Access** – cez prepínač "AIS Access" otvorte "Requests". Pri Cover second floor kliknite na "Approve".
9. **housekeeping · Hotel** – cez "AIS Hotel" sa vráťte do "Cleaning". Vidíte aj #102, no "Assigned employee" je stále housekeeping2. Výnimka sa týka iba čítania.
10. **housekeeping2 · Hotel** – v "Cleaning" overte, že #102 zostala dostupná aj pôvodnému pracovníkovi.
11. **manager · Access** – v "Requests" pri Cover second floor stlačte "Revoke".
12. **housekeeping · Hotel** – po novom výbere "Cleaning" musí #102 zmiznúť.
13. **housekeeping2 · Hotel** – znova otvorte "Cleaning". #102 je stále dostupná.

**Úspech:** pri preradení sa prístup presunul na druhého pracovníka. Pri výnimke čítali úlohu obaja iba do odvolania. **Overenie vývojára:** zmena priradenia bola overená z oboch účtov, dočasné čítanie a odvolanie cez UI aj API. **Obnova:** manager ponechá úlohu #102 pridelenú housekeeping2 a odvolá skúšobnú výnimku.

## 4. Problémy, zastavenie a bezpečné opakovanie

- Ak Docker neodpovedá, spustite Docker Engine alebo Docker Desktop. Pri obsadenom porte pred prvým štartom zmeňte PORT napríklad na 8091 a rovnaké číslo použite vo všetkých adresách. Nemeňte port už inicializovaného prostredia.
- Pri 502 počkajte na Keycloak, overte `docker compose ps -a` a prípadne spustite `docker compose restart gateway`. Diagnostika – `docker compose logs --tail 30 gateway hotel-api pap-service`. Pred zdieľaním odstráňte citlivé údaje.
- Pri chýbajúcom „Demo Mode“ alebo 404 na dokumentácii skontrolujte prepínače a spustite `docker compose up -d`. Na ovládanie zmeny služby použite demo, nie manager.
- Pri problémoch s prihlásením overte pôvodný súbor .env a použite čistý profil. Import účtov sa pri existujúcej databáze neopakuje. Pri „Refresh and retry“ obnovte záznam a overte jeho aktuálnu verziu. Pri prázdnom zozname skontrolujte aktívnu rolu, službu, filtre, platnosť povolenia a explicitné zákazy.
- Bežný reštart bez straty údajov – `docker compose stop`, potom `docker compose up -d`. Na ukončenie použite `docker compose down` bez príznaku na odstránenie zväzkov.
- Pre čisté opakovanie zastavte skúšobný projekt, naklonujte vetvu do nového adresára s iným názvom, vytvorte nový .env a použite nový názov projektu, napríklad `docker compose -p ais-sk-test2 up --build -d`. Ďalšie príkazy pre túto kópiu vždy píšte s rovnakým `-p ais-sk-test2`. Pôvodný zväzok ani jeho .env nemažte. Na zdieľanej inštalácii nespúšťajte automatické testy výpadkov.

## 5. Záznam vyučujúceho

Výsledky uvedené pri scenároch patria vývojárskym skúškam. Vlastné hodnotenie zaznačte v jednom z troch stĺpcov. Pri odchýlke doplňte číslo verzie alebo rozhodnutia bez prihlasovacích údajov.

| ID | Prihlasovacie účty | Čo musí test preukázať | PASS | FAIL | NOT TESTED | Poznámky |
|---|---|---|---|---|---|---|
| TC-01 | duty | Zmena roly 200 → 403 → 200, po odhlásení 401 | | | | |
| TC-02 | reception2, manager, reception | Zmena služby ovplyvní iba reception2 | | | | |
| TC-03 | finance, manager | Stará obrazovka nezaručí zápis mimo služby | | | | |
| TC-04 | maintenance, policy, manager | Zákaz zápisu ponechá poruchu čitateľnú | | | | |
| TC-05 | guest, guest2, reception | Zmena vlastníka obráti prístup k tomu istému ID | | | | |
| TC-06 | reception, demo, manager | Mimo služby iba 101 do odvolania alebo vypršania | | | | |
| TC-07 | reception, demo, manager, policy | Publikovaný zákaz má prednosť pred platnou výnimkou | | | | |
| TC-08 | reception, demo, manager | Odvolanie pri revízii sa prejaví pri ďalšom čítaní | | | | |
| TC-09 | auditor, finance, manager | Pri rovnakej politike rozhoduje stav služby, UUID súhlasí so správou | | | | |
| TC-10 | housekeeping, housekeeping2, manager | Preradenie presúva prístup, zastupovanie ho dočasne zdieľa | | | | |

- [ ] Manager ponechal finance a reception v službe a reception2 mimo služby. Skúšobné výnimky sú ukončené.
- [ ] Policy obnovil pôvodné pravidlá, reception vlastníka rezervácie a manager pridelenie úlohy.
- [ ] Faktúra je neuhradená, porucha otvorená a testovacie relácie odhlásené. Poznámky neobsahujú heslá ani tokeny.
