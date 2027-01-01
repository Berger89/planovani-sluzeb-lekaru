# Plánování směn v malé nemocnici – Technická a uživatelská dokumentace

---

## 1. Základní údaje o projektu

| Položka | Hodnota |
| :--- | :--- |
| **Název projektu** | I. Plánování směn v malé nemocnici (`planovani_sluzeb`) |
| **Autor** | Michael Berger |
| **Kontakt** | berger@spsejecna.cz |
| **Datum vypracování** | 28. 12. 2026 |
| **Škola** | Střední průmyslová škola elektrotechnická, Ječná 517/30, Praha 2 |
| **Předmět / Typ** | Programové vybavení (PV) – **školní projekt** |
| **Verze dokumentace** | 1.0 |

> **Upozornění:** Tato aplikace byla vytvořena jako **školní projekt** v rámci předmětu Programové vybavení (PV) na SPŠE Ječná.

---

## 2. Specifikace požadavků

### 2.1 Business a funkční požadavky (FR)
Cílem aplikace je generovat a vyhledávat **všechna přípustná řešení rozpisů 12hodinových služeb** (denní a noční směny) pro lékaře v nemocnici s využitím **skutečného fyzického paralelismu** (více procesorových jader).

| ID | Požadavek | Stav |
| :--- | :--- | :--- |
| **FR-01** | Aplikace využívá skutečný fyzický paralelismus (`multiprocessing`) pro rozdělení prohledávacího prostoru mezi více procesů. | Splněno |
| **FR-02** | Aplikace je univerzální – podporuje libovolný počet lékařů, dnů, kvalifikací, individuálních omezení i pravidel plánování. | Splněno |
| **FR-03** | Konfigurace všech vstupních parametrů, pravidel a počtu pracovních procesů probíhá **před spuštěním** výpočtu (`Data/config.json`). | Splněno |
| **FR-04** | Podpora tří provozních režimů: `UNLIMITED` (hledá všechna řešení), `LIMIT` (zastaví po $N$ řešeních), `TIMEOUT` (zastaví po $T$ sekundách). | Splněno |
| **FR-05** | Po spuštění programu se výpočet nespustí automaticky; uživatel jej ovládá přes příkazy `start`, `status`, `pause`, `resume`, `restart`, `export`, `stop`. | Splněno |
| **FR-06** | Aplikaci lze spustit a ovládat jako samostatný program **bez spuštěného IDE** (pomocí `bin/run.bat`). | Splněno |
| **FR-07** | Aplikace zaznamenává průběh výpočtu a uživatelské akce do logovacích souborů ve složce `logs/`. | Splněno |
| **FR-08** | Funkce „něco navíc“: přehledný export nalezených rozpisů do formátovaného souboru `rozpis_pro_lekare.html`. | Splněno |

### 2.2 UML Use Case diagram

```mermaid
flowchart LR
    User(["Uživatel (Správce rozpisů)"])
    subgraph App["Aplikace: Plánovač směn"]
        UC1(("Upravit konfiguraci (config.json)"))
        UC2(("Spustit výpočet (start)"))
        UC3(("Zobrazit stav (status)"))
        UC4(("Pozastavit / Obnovit (pause / resume)"))
        UC5(("Restartovat výpočet (restart)"))
        UC6(("Exportovat rozpis do HTML (export)"))
        UC7(("Ukončit aplikaci (stop)"))
    end
    User --> UC1
    User --> UC2
    User --> UC3
    User --> UC4
    User --> UC5
    User --> UC6
    User --> UC7
```

---

## 3. Architektura aplikace

Aplikace je navržena modulárně s využitím principů objektově orientovaného programování (OOP) a návrhového vzoru **Producer–Consumer** (řídicí proces `SchedulerApp` generuje počáteční větve do fronty `task_queue` a paralelní pracovní procesy `worker_process` je odebírají a prohledávají).

### 3.1 Struktura projektu
```text
planovani_sluzeb/
├── bin/
│   └── run.bat                 # Spouštěcí skript pro Windows (bez IDE)
├── Data/
│   └── config.json             # Vstupní konfigurace nemocnice a pravidel
├── logs/
│   └── run_<cas>_<pid>.log     # Logy z běhu aplikace
├── src/
│   ├── main.py                 # Vstupní bod aplikace a inicializace logování
│   ├── config.py               # Načítání a přístup ke konfiguraci (třída Config)
│   ├── rules.py                # Vyhodnocování omezení a pravidel (třída RuleChecker)
│   ├── worker.py               # Paralelní výpočetní proces (funkce worker_process)
│   ├── exporter.py             # Export rozpisů do HTML (třída HtmlExporter)
│   └── scheduler.py            # Řízení procesů, monitor a CLI (třída SchedulerApp)
└── rozpis_pro_lekare.html      # Výstupní soubor generovaný příkazem export
```

### 3.2 UML Class diagram (strukturální pohled)

```mermaid
classDiagram
    class Config {
        +int days
        +list doctors
        +int workers
        +str mode
        +int limit
        +int timeout
        +required_count(day, shift) int
    }

    class RuleChecker {
        -Config cfg
        +is_team_valid(team) bool
        +can_assign(schedule, team, day, shift, doc) bool
        +is_schedule_complete_valid(schedule) bool
    }

    class SchedulerApp {
        -Config cfg
        -Event pause_ev
        -Event stop_ev
        -Queue task_queue
        -Queue sol_queue
        -Value found_count
        -list processes
        -list solutions
        +start() void
        +run_cli() void
        -_monitor() void
    }

    class HtmlExporter {
        <<static>>
        +export(solutions, days, filename) void
    }

    class worker_process {
        <<module function>>
        +worker_process(task_queue, cfg, pause_ev, stop_ev, sol_queue, stats, worker_id) void
    }

    SchedulerApp --> Config : používá
    SchedulerApp --> RuleChecker : inicializuje větve
    SchedulerApp --> HtmlExporter : volá při export
    SchedulerApp ..> worker_process : spouští N procesů
    worker_process --> RuleChecker : kontroluje pravidla
    RuleChecker --> Config : čte parametry
```

> **Poznámka k `worker_process`:** Výpočetní worker je záměrně implementován jako samostatná funkce (nikoli metoda třídy `SchedulerApp`). Důvodem je bezproblémová serializace (`pickle`) při vytváření nových procesů na operačním systému Windows.

---

## 4. Popis běhu aplikace (behaviorální diagramy)

### 4.1 Stavový diagram (State Diagram) výpočtu

```mermaid
stateDiagram-v2
    [*] --> PRIPRAVENO : Spuštění aplikace
    PRIPRAVENO --> BEZI : příkaz start
    BEZI --> PAUZA : příkaz pause (pause_ev.clear)
    PAUZA --> BEZI : příkaz resume (pause_ev.set)
    BEZI --> HOTOVO : fronta prázdná / LIMIT / TIMEOUT
    BEZI --> PRIPRAVENO : příkaz restart
    PAUZA --> PRIPRAVENO : příkaz restart
    HOTOVO --> BEZI : příkaz start
    BEZI --> [*] : příkaz stop / Ctrl+C
    PAUZA --> [*] : příkaz stop / Ctrl+C
    HOTOVO --> [*] : příkaz stop / Ctrl+C
```

### 4.2 Sekvenční diagram typického běhu (`start` → `pause` → `resume` → `export` → `stop`)

```mermaid
sequenceDiagram
    actor U as Uživatel
    participant S as SchedulerApp
    participant Q as task_queue / sol_queue
    participant W as worker_process (1..N)
    participant E as HtmlExporter

    U->>S: start
    S->>Q: Vložení počátečních kombinací pro den 0, směna 0
    S->>W: mp.Process.start()
    loop Prohledávání stavového prostoru
        W->>Q: get() počáteční tým
        W->>Q: put() nalezené řešení
    end
    U->>S: pause
    S->>W: pause_ev.clear() (procesy čekají se sleep(0.1))
    U->>S: resume
    S->>W: pause_ev.set() (procesy pokračují)
    U->>S: export
    S->>E: export(solutions, days)
    E-->>U: rozpis_pro_lekare.html
    U->>S: stop
    S->>W: stop_ev.set() + terminate()
```

---

## 5. Rozhraní, protokoly a závislosti

* **Programovací jazyk:** Python 3.10 nebo novější.
* **Knihovny třetích stran:** **Žádné (0 externích závislostí).** Aplikace využívá výhradně standardní knihovnu Pythonu:
  * `multiprocessing` – paralelní procesy a synchronizační primitiva (`Event`, `Queue`, `Value`),
  * `threading` – monitorovací vlákno (`_monitor`) pro sběr výsledků a hlídání `LIMIT`/`TIMEOUT`,
  * `itertools` – generování kombinací (`combinations`),
  * `json` – načítání konfigurace,
  * `logging` – zápis běhu aplikace do souborů v `logs/`,
  * `os`, `time` – práce se souborovým systémem, PID a časováním.
* **Synchronizační mechanismy:**
  * `mp.Event` (`pause_ev`, `stop_ev`) – bezpečné řízení pauzy, obnovení a zastavení napříč procesy.
  * `mp.Queue` (`task_queue`, `sol_queue`) – procesně bezpečná distribuce práce a sběr výsledků.
  * `mp.Value` se zámkem (`get_lock()`) – atomické počítání nalezených řešení.
* **Databáze a síťová komunikace:** Aplikace **nevyužívá žádnou databázi, síťovou komunikaci ani externí služby** (vše běží lokálně v operační paměti a nad lokálními soubory).

---

## 6. Právní a licenční aspekty

* Projekt je vytvořen pro výukové a hodnoticí účely jako **školní projekt** na SPŠE Ječná.
* Zdrojový kód je poskytován bez záruky („as-is“) pod podmínkami obdobnými **MIT License** pro studijní účely – uživatel smí kód prohlížet, testovat a upravovat pro vlastní nekomerční potřebu s uvedením původního autora.
* Protože projekt nepoužívá žádné knihovny třetích stran, nepodléhá žádným dodatečným licenčním omezením kromě standardní licence samotného interpretru Python (PSF License).

---

## 7. Konfigurace aplikace (`Data/config.json`)

Veškeré nastavení se provádí před spuštěním výpočtu v souboru `Data/config.json` (kódování UTF-8):

| Klíč | Datový typ | Popis a přípustné hodnoty |
| :--- | :--- | :--- |
| `days` | `int` | Počet plánovaných dnů (např. `2`, `5`, `7`). |
| `doctors` | `list[str]` | Seznam jmen/identifikátorů lékařů (např. `["Adam", "Barbora"]`). |
| `workers` | `int` | Počet paralelních pracovních procesů (`>= 1`, doporučeno dle počtu jader CPU). |
| `mode` | `str` | Provozní režim: `"UNLIMITED"`, `"LIMIT"` nebo `"TIMEOUT"`. |
| `limit` | `int` | Maximální počet nalezených řešení (použije se při `mode == "LIMIT"`). |
| `timeout` | `int` / `float` | Maximální doba běhu v sekundách (použije se při `mode == "TIMEOUT"`). |
| `required` | `dict` / `int` | Požadovaný počet lékařů na denní/noční směny. |
| `qualifications` | `dict` | Kvalifikace jednotlivých lékařů (pokud je vyžadována). |
| `unavailability` | `dict` | Dny nebo směny, kdy konkrétní lékař nemůže sloužit (dovolená, konference). |

---

## 8. Import a export dat

### 8.1 Vstupní data (Import)
* **Formát:** JSON (`Data/config.json`, UTF-8).
* **Pravidla:** Soubor musí být validní JSON a musí obsahovat základní klíče pro počet dnů, seznam lékařů a provozní režim. Cesty jsou řešeny relativně vůči kořenovému adresáři projektu, takže aplikace funguje nezávisle na aktuálním pracovním adresáři.

### 8.2 Výstupní data (Export)
* **Formát:** HTML5 (`rozpis_pro_lekare.html`, UTF-8) s vloženým CSS pro přehledné zobrazení a tisk v prohlížeči.
* **Struktura:** Obsahuje hlavičku, případnou informaci o 0 nalezených řešeních nebo očíslované tabulky (`Řešení č. X`) se sloupci *Den*, *Denní směna* a *Noční směna*. Soubor je formátován na více řádků s odsazením pro dobrou čitelnost i v textovém editoru.
* **Logy:** Textové soubory `logs/run_<timestamp>_<pid>.log` v kódování UTF-8 obsahující čas, úroveň logu a popis události.

---

## 9. Instalace, spuštění a návod k použití

### 9.1 Požadavky a instalace
1. Nainstalovaný **Python 3.10+** dostupný v systémové proměnné `PATH`.
2. Rozbalení nebo nakopírování celé složky `planovani_sluzeb` na disk (žádná instalace přes `pip` není potřeba).

### 9.2 Spuštění (bez IDE)
1. *(Volitelně)* Upravte soubor `Data/config.json` v Poznámkovém bloku.
2. Zavřete případná vývojová prostředí (PyCharm, VS Code apod.).
3. Dvojklikem spusťte soubor **`bin\run.bat`**.

### 9.3 Základní příkazy v konzoli
| Příkaz | Funkce |
| :--- | :--- |
| `start` | Vymaže předchozí výsledky a spustí nový paralelní výpočet od nuly. |
| `status` | Zobrazí počet aktivních procesů, počet nalezených řešení a stav (`BĚŽÍ` / `PAUZA` / `HOTOVO`). |
| `pause` | Dočasně pozastaví všechny výpočetní procesy bez ztráty rozpracovaného stavu. |
| `resume` | Obnoví pozastavený výpočet přesně v místě přerušení. |
| `restart` | Ukončí aktuální výpočet a ihned jej spustí znovu od začátku. |
| `export` | Vygeneruje přehledný HTML soubor `rozpis_pro_lekare.html`. |
| `stop` | Bezpečně ukončí všechny běžící procesy a zavře aplikaci. |

---

## 10. Chybové stavy a jejich řešení

| Chybový stav / kód | Příčina | Řešení |
| :--- | :--- | :--- |
| `Neznámý příkaz.` | Překlep uživatele v příkazovém řádku (např. `stauts`). | Zadejte jeden z platných příkazů z nápovědy. |
| `Výpočet už běží!` | Zadání `start` v době, kdy jsou pracovní procesy stále aktivní. | Použijte `status`, `pause`, nebo `restart` / `stop`. |
| `exit code -1073741510` / `KeyboardInterrupt` | Násilné ukončení aplikace přes `Ctrl+C` nebo tlačítko Stop v IDE. | Ošetřeno blokem `try ... except (KeyboardInterrupt, EOFError)`, který korektně ukončí podprocesy. Pro běžné ukončení používejte příkaz `stop`. |
| `exit code 0` | Standardní, bezchybné ukončení programu. | Nejedná se o chybu – program skončil v pořádku. |
| Prázdné logovací soubory | Starší spuštění před přidáním volání `logging.info(...)`. | V aktuální verzi jsou všechny klíčové akce logovány; staré prázdné soubory lze smazat. |
| `FileNotFoundError` (`config.json`) | Chybějící nebo přejmenovaný soubor `Data/config.json`. | Zkontrolujte, zda složka `Data/` obsahuje platný `config.json`. |

---

## 11. Ověření, testování a validace

Aplikace byla ověřena na všech scénářích ze školního zadání (**VO1, VT2, VU3, O4V, R5X**):

| Test / Scénář | Popis testu | Očekávaný výsledek | Skutečný výsledek | Stav |
| :--- | :--- | :--- | :--- | :--- |
| **VO1 – VU3** | Základní a pokročilé plánování s pravidly a kvalifikacemi. | Nalezení všech přípustných rozpisů. | Odpovídá zadání, ověřeno přes `status` i `export`. | OK |
| **O4V** | Testování režimů `LIMIT` a `TIMEOUT`. | Zastavení po dosažení limitu / vypršení času. | Monitorovací vlákno korektně nastavilo `stop_ev`. | OK |
| **R5X** | Nedostatek personálu (v pátek 4 pozice, k dispozici jen 2 lékaři). | `0` přípustných řešení. | Nalezeno `0` řešení, čisté ukončení. | OK |
| **CLI ovládání** | `start` → `pause` → `status` → `resume` → `export` → `stop`. | Plynulé řízení bez zamrznutí a bez duplicit. | Všechny příkazy fungují správně. | OK |
| **Spuštění bez IDE** | Spuštění přes `bin/run.bat` bez PyCharmu. | Funkční aplikace i relativní cesty. | Proběhlo bez chyb (`exit code 0`). | OK |

---

## 12. Přehled verzí a známé problémy

### Přehled verzí (Changelog)
* **v1.0 (aktuální)** – Kompletní modulární OOP architektura (`src/`), spouštěcí skript `bin/run.bat`, ošetření `KeyboardInterrupt`/`EOFError`, formátovaný HTML export, aktivní logování událostí do `logs/`.
* **v0.9** – Refaktoring původního monolitického skriptu do samostatných modulů (`config`, `rules`, `worker`, `exporter`, `scheduler`, `main`).

### Známé problémy / Omezení (Known Issues)
* Při velmi velkém počtu řešení (řádově desítky tisíc a více) může uložení všech rozpisů do jediného HTML souboru výrazně zpomalit prohlížeč. Pro velké scénáře se doporučuje používat režim `LIMIT` nebo `TIMEOUT`.
* Při násilném ukončení přes červené tlačítko v IDE může samotné prostředí vypsat svůj interní návratový kód `0xC000013A`, přestože aplikace podprocesy korektně ukončí.