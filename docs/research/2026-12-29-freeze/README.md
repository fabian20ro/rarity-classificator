# LOC6 C v1 · 2026-12-29 · simulare blocată la upload

[Algoritm](policy.json) · [Prompt](template.json) · [Amprente](manifest.json) · [Loturi](batches.sha256)

87.111 ID-uri active în snapshotul local, 82.598 grafii după lowercase. Identitatea și revizia rămân pe ID. Nu transfera ID-uri între medii. Pregătirea rulează offline.

1. Excludem 391 de ID-uri cu cele 300 de grafii istorice și încă cinci confirmări. „A place” este inclus în ambele surse. 190 controale compatibile plus cinci confirmări suplimentare au scor la nivel de ID. Celelalte 201 sunt blocate, fără copierea scorului de formă pe omonime. protected.csv păstrează referința separat.
2. Nemotron Decision nativ, o cerere pe ID. C cu până la trei sensuri sau B cu aceeași instrucțiune când lipsesc. Proba gramaticală folosește LOC6. Fără plural sigur folosim doar un/o, fără afirmație de singular obligatoriu. 246 adjective fără feminin verificat și 10 substantive cu restricții compuse sunt blocate. Nu se inventează flexiuni. Sensurile sunt extrase automat, nu sunt adjudecate.
3. Minimizăm pentru fiecare k suma Pj × pierderea la distanța |k−j| plus ajustarea k din policy.json. La egalitate alegem nivelul inferior. Păstrăm coeficienții testați pe referința externă de 2.000 la ±25%. Nu impunem cote noi pe ID-uri, iar distribuția finală pe grafii trebuie reverificată separat. Verificarea reproduce cele 2.190 de predicții de risc.
4. Numai variantele stricte eligibile eliberate primesc minimum 4. Auditul pe ID are prioritate. competing.csv separă 23 mențineri, 59 amânări inclusiv piepten și văieta, plus 371 semnale neadjudecate. Filtru de triere propus pentru acestea din urmă — minimum două gazde FineWeb sau 319 ocurențe CoRoLa. Nu dovedește concurența și nu modifică scoruri. Alte 4.265 legături mixte sau neclare și ID-urile cu aceeași grafie și același cod POS sunt reținute, cu suprapuneri. Nu folosiți valorile simulate ca fișier de upload.
5. 2.463 răspunsuri reutilizabile după verificarea cheii ID + braț + cerere completă, integrității răspunsului, modelului, legendei și probabilităților. 1.972 din eșantionul de 2.000 și 491 din nemo640. Rularea veche pe 9.641 fără proba C este incompatibilă. Nu deduplicăm între ID-uri.
6. first.csv conține 78.096 cereri eligibile pentru simulare. deferred.csv are 5.900 cereri amânate. Cele două reconstruiesc pending.csv. Maximum 84.252 cereri noi dacă sunt rezolvate și cele 256 blocate, cu rezerva că schimbarea prompturilor invalidează cache-ul. Durată orientativă calculată din timpii reali ai celor două campanii, fără întreruperi. Campania pornește numai pe first.csv.

Reproducere din loc6-work cu arhivele locale, inclusiv dump-ul dexonline, CoRoLa Frequency Lists v1, Vasile Păiș (2022), DOI 10.5281/zenodo.7091535, CC BY-NC-ND 4.0, numai cercetare locală necomercială.

```sh
export PYTHONPATH=src
a=docs/research/2026-12-29-freeze
mkdir -p build/loc6-frozen-v1
.venv/bin/python "$a/gloss.py"
.venv/bin/python "$a/prepare.py"
.venv/bin/python "$a/check.py"
```

## Rulare și reluare

Arhivele de cercetare, inclusiv CSV-urile cu evaluări, audituri, cereri și răspunsuri, rămân locale. Un checkout public singur nu poate reconstrui datele. Pentru o coadă deja pregătită sunt suficiente first.csv, build/count compilat din ../2026-12-18-nemotron-strict/count.cpp, vocabularul GGUF Q8_0 și LM Studio local. Se păstrează fișierele în build/loc6-frozen-v1, cu excepția executabilului și a modelului.

Modelul Decision trebuie să fie încărcat la 127.0.0.1:1234 cu parallel=1, context_length=4096, eval_batch_size=4096 și physical_batch_size=4096.

```sh
export PYTHONPATH=src
a=docs/research/2026-12-29-freeze
.venv/bin/python "$a/budget.py"
.venv/bin/python "$a/campaign.py" pilot
.venv/bin/python "$a/campaign.py" check-pilot
.venv/bin/python "$a/campaign.py" run
.venv/bin/python "$a/campaign.py" verify
```

Pilotul formează prefixul de 20. După o întrerupere în pilot, repetați pilot. După pilot, repetați run. Verificarea prefixului respinge lipsuri, modificări de cerere, suprapuneri și răspunsuri corupte. Fiecare răspuns valid este persistat atomic în campaign/responses. CSV-ul intermediar scores.tmp este regenerabil. Coloana level reprezintă mediana nativă, iar politica înghețată se aplică ulterior celor cinci probabilități. Nu rulați check-pilot după extinderea prefixului.

Buget verificat pentru 78.096 de cereri, dintre care 71.030 C și 7.066 B. Între 317 și 564 tokeni serializați, cu rezervă de 512. Pilotul a inclus doar C. Prima cerere B a expus diferența de un token dintre ordinea istorică și cea sortată a câmpurilor. Test separat pentru ambele formate. Validarea exactă rămâne activă. Fără upload.
