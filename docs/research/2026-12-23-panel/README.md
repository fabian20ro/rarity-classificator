# Panel independent · executor și fișă locală

[Protocol înghețat](../2026-12-23-independent-1500/README.md) ·
[Configurație propusă](config.json). Numai dezvoltarea de 1.000.
Lotul final nu este deschis de executor.

## Stare la 23 decembrie 2026

- GPT-6 Luna medium figurează în catalogul local Codex 0.179.0.
  Autentificare ChatGPT prezentă. Nicio atestare a versiunii din server.
- NVIDIA Nemotron 3.5 Decision 8B GGUF Q8_0 și Meta Muse Glimmer
  1.5 30B MLX 4bit instalate, neîncărcate. Muse configurat low.
- Înainte de colectare, probă tehnică în română pe exemple fictive.
  Verificăm memoria, versiunile, formatul și acceptarea parametrilor.
  Nicio descărcare, încărcare sau inferență în acest PR.

## Amendament v1.3 înainte de rezultate

GPT-6 Luna medium este singura opțiune GPT, fără fallback la Sol.
Nemotron Decision înlocuiește Qwen în ambele loturi. Păstrăm fișierele
v1, eșantionul, promptul și ordinea de selecție. Adaptorul transmite
același mesaj în state.prompt la /v1/systemone. Întrebarea ro_score
reia cele cinci criterii în ordine. Votul este primul nivel 1–5 la
care probabilitatea cumulată atinge 0,5. GPT și Muse dau cifra direct.

Nemotron a contribuit la clasificarea curentă. Raportăm întâi distanța
GPT–Muse și acoperirea acordului exact pe fiecare strat. Comparăm
scorul curent cu acest acord doar pe intersecție. Dezacordurile rămân
vizibile, fără arbitraj automat. Mediana celor trei rămâne utilă pentru
selecția fișelor, dar nu constituie validare independentă a lui Nemotron.
Adaptorul pentru selecția v1 folosește doar pozițiile celor trei voturi.
Exporturile indică modelele reale.

## Verificare

Din proiect, cu mediul Python 3.11 al proiectului și pack indicând
directorul local independent-1500-2026-12-23/frozen.

```sh
export PYTHONPATH=src
e=docs/research/2026-12-23-panel
python "$e/panel_cli.py" check
python -m pytest -q "$e/test_runner.py" docs/research/2026-12-23-independent-1500/test_protocol.py
python "$e/rehearse.py" "$pack"
python "$e/browser_test.py"
```

Check citește catalogul local și starea autentificării. Repetiția
folosește răspunsuri constante în director temporar, întrerupe la
apelul 1.002 și verifică reluarea și redeschiderea. Testul browser
cere Node cu Playwright și Chromium (opțional CHROME). Folosește
două fișe sintetice pe loopback la 360 × 640.

## Operare după validarea panelului

Comanda explicită de pornire și reluare este
`python "$e/panel_cli.py" collect --pack "$pack"`.
Rezultate private în panel-dev, lângă frozen. Nu porniți două
sesiuni. Lock comun utilizatorului și lock pe rezultate. GPT rulează
primul în sesiuni Codex efemere, fără context de proiect. Evenimentele
de instrumente sau avertismentele opresc rularea. Urmează Nemotron și
Muse, câte un model local încărcat explicit la un moment dat, cu
ID egal cu cheia din catalog, context 4096 și parallel 1. La schimbare
executorul se oprește dacă instanța așteptată lipsește. Reluați după
schimbarea modelului. Nu există încărcare automată în executor.
O modificare externă între verificarea LM Studio și POST nu poate fi
exclusă. Nu schimbați instanțele în timpul unei cereri.

Fiecare încercare se rezervă înainte de apel. Scriere atomică JSON
per item și arbitru. O întrerupere fără rezultat consumă o încercare.
O cerere plecată dar nesalvată poate fi repetată după reluare.
La timeout verificați că serverul a terminat înainte de reluare.
Maximum trei încercări per pereche, inclusiv după restart.
La epuizare se oprește fără completări. Voturile valide salvate sunt
reutilizate. Modificări ale configurației, mesajelor sau înregistrărilor
blochează reluarea. votes.csv, agreement.csv și cards.json apar numai după 3.000
de voturi valide. Nicio estimare în fișele de review.

Dacă există cazuri eligibile, rulați
`python "$e/review_server.py" "$(dirname "$pack")/panel-dev"`.
Deschideți http://127.0.0.1:8765/ pe același calculator. Alegerea
salvează automat în answers.json și avansează. Taste 1–5 sau clic,
săgeată stânga pentru corectare. Neclar rămâne separat. Nu expuneți
directorul campaniei printr-un server static. Această versiune nu
publică și nu sincronizează cu site-ul anterior.
