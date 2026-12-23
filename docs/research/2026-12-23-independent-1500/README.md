# Protocol independent RO v1 · 23 decembrie 2026

**Înghețat înaintea predicțiilor noi.** Unitatea este grafia exactă
Scrabble prin sensul valid cel mai familiar, pe toate POS-urile LOC.
Scopul este detectarea diferențelor de cel puțin două niveluri.
Acest protocol nu autorizează inferență, încărcarea modelelor sau
modificarea scorurilor. Pachetele nominale rămân locale.

## Eșantion și limite

[Straturi](results/strata.csv) · [Suprapuneri](results/overlap.csv) ·
[Manifest SHA-256](results/manifest.json)

Din snapshotul verificat la 22 decembrie, 77.698 ID-uri corespund
la 75.147 de forme. **Toate au fost clasificate istoric**, inclusiv
în rularea GPT-OSS din februarie. Independența privește evaluările noi,
separarea loturilor și lipsa accesului arbitrilor la rezultate. Nu putem
garanta absența din preantrenare, din surse generale sau din arhive
necunoscute. Sursele de frecvență și indexarea globală acoperă inventarul.

Excludem integral familiile din sursele marcate exclude în overlap.csv,
inclusiv cele 200 protejate, pilotul rezervat, ancorele, cele 40
nefolosite, vechiul lot de 1.000, auditurile individuale și reținerile.
Rămân 72.365 de grafii. Familie înseamnă aceeași cheie după casefold,
NFD și eliminarea semnelor combinante. Nu implică rudenie etimologică.
O singură grafie pe familie în toate cele 1.500 de poziții.

Ordine de extragere fixă în freeze_packs.py. Clasăm formele eligibile
după SHA-256 cu sămânța ro-independent-20261223-v1 și numele stratului,
sărind familiile deja selectate. Atribuirea stratului este exclusivă,
indicatorii de risc se pot suprapune. Eșantionul aleator este din
inventarul eligibil, cu limită de o grafie pe familie.

- **Dezvoltare, 1.000.** Întâi 300 aleatorii, apoi rezervăm lotul final.
  Urmează 100 cu diferență ≥2 față de Nemotron minimal, 150 de nivel
  1–2 cu grafii concurente sau intrări/POS multiple, 100 cu aceleași
  indicii de ambiguitate indiferent de scor, 200 din selecția FineWeb
  de 1.605 și 150 de nivel 5. Ambiguitatea este un indicator aproximativ.
  Aceste straturi folosesc deliberat rezultate automate anterioare.
  324 au deja minimal, 269 au campania parțială și 209 sunt în selecția
  FineWeb. Nu le prezentăm drept predicții complet noi.
- **Test final, 500.** După excluderea inclusiv a tuturor familiilor
  development_only și screen rămân 24.967 de forme, toate de nivel 4.
  Rezervăm 350. Separat, 50 din fiecare nivel 1, 2, 3 cu filtrare
  automată screen anterioară, fără celelalte experimente recente.
  Niciun nivel 5 automat nu poate trece excluderea Nemotron. Testul
  final nu certifică performanța pe nivelul 5 sau pe inventarul complet.
  Nivelurile de selecție sunt predicții actuale, nu adevăr de referință.
  Lotul final nu intră în reglaje, selecția manuală sau exemple.

## Arbitri și orbire

Panel propus GPT, Qwen și, provizoriu, Muse prin LM Studio. Înainte
de prima cerere se fixează într-un manifest separat identificatorii
exacți, versiunile, cuantizarea, setările, suportul pentru română și
proveniența familiilor. Dacă Muse nu este disponibil sau dublează o
familie, suspendăm lansarea până la o revizie explicită înainte de
rezultate. Același panel și aceeași configurare pe ambele loturi.
Sesiune nouă per formă, fără instrumente, temperatură 0 dacă este
acceptată, fără istoric, un singur apel activ global. Jurnal per
item și arbitru, reluare fără repetarea răspunsurilor valide.
Maximum două reîncercări identice după eroare tehnică sau format
invalid. Orice lipsă rămasă blochează raportul final.

Doar word și valid_pos din blind.csv intră în mesaj. Expandăm în
ordinea din fișier A adjectiv, N substantiv, V verb, I interjecție,
P pronume, separate prin virgulă. item este cheia locală. Nu furnizăm
stratul, frecvențele, definițiile, contexte, ID-uri, scoruri sau alte
voturi. Același mesaj pentru fiecare arbitru, fără exemple.

> Estimează familiaritatea pentru un adult vorbitor nativ de română
> din România de azi. Evaluează grafia exactă „{word}”, cu părțile de
> vorbire admise {valid_pos}. Nu adăuga și nu elimina diacritice.
> Alege sensul valid cel mai familiar al acestei forme. Nu transfera
> familiaritatea de la altă flexiune, omonim neadmis sau nume propriu.
> 1 = vocabular cotidian de bază, 2 = comun, 3 = familiaritate moderată,
> 4 = rar, specializat, regional sau literar, 5 = foarte obscur sau
> puternic arhaic. Răspunde exclusiv cu o cifră de la 1 la 5.

## Maximum 100 de evaluări umane

După închiderea celor 3.000 de răspunsuri de dezvoltare, [review.py](review.py)
folosește cele trei predicții, fără ponderi, și scorul actual. Definim
D ca amplitudinea voturilor și G ca distanța medianei de scorul actual.
Eligibil dacă max(D,G) ≥2. Sortare descrescătoare după max(D,G), G,
numărul de voturi la ≥2 de scorul actual și D, apoi hash determinist.
Primele 100, fără completare cu dezacorduri mici. Ordine de afișare
separată, o fișă per grafie cu POS, aceeași scală și opțiunea neclar.
Fără scoruri, indicii de selecție sau preselectare. Neclar rămâne separat,
fără înlocuire ori imputare. Nu cerem alte evaluări. Nicio fișă acum.

## Analiză preînregistrată

1. Comparăm pereche cu pereche snapshotul curent, wordfreq înghețat
   cu fallback și varianta curentă cu 4→3 la FineWeb ≥1/milion,
   minimum 5 apariții, 3 documente și 2 gazde. Nicio altă modificare.
   Nemotron minimal și hibridul minimal=4 plus dictionary=5 se raportează
   separat doar pe intersecția disponibilă, cu acoperire explicită.
   Orice candidat ulterior trebuie înghețat înainte de deschiderea finalului.
2. Referință automată provizorie = mediana celor trei. Raportăm separat
   unanimitate, amplitudine 1 și ≥2. Referința umană înlocuiește mediana
   numai în analiza separată pe fișele rezolvate. Comparăm și mediana
   cu omul. Dezacordul față de panel nu dovedește o eroare umană.
3. Metrică principală |predicție − referință| ≥2, apoi ≥3, acord exact,
   matrice 1–5, inclusiv 2↔4, 1↔5 și 4↔5, cazuri evitate și introduse
   față de scorul curent. Numărător și numitor per strat, separat pe
   cele 300 aleatorii, riscuri, selecția umană și cele patru straturi
   finale. Interval Wilson 95% descriptiv pe rate. Nu agregăm grupurile
   selectate ca estimare de populație. Cerem acoperire 100% pentru
   panel și candidații principali, fără completări silențioase.
4. După înghețarea candidaților, deschidem final/blind.csv o singură
   dată pentru evaluare, fără reglaje ulterioare pe acest lot. Păstrăm
   audit.csv separat până la închiderea predicțiilor. Recomandăm
   investigarea unei schimbări doar dacă reduce diferențele ≥2 pe
   final, nu crește numărul de diferențe ≥3 și nu crește erorile ≥2
   pe cazurile umane rezolvate. Fără verdict dacă lipsesc datele.
   Fără promovare automată. Un corpus suplimentar trebuie rezervat
   independent înainte de utilizare. FineWeb și CoRoLa nu sunt independente.

## Reproducere

Din proiect, archive indică directorul local build/d1. Destinația trebuie
să fie nouă. Modificarea surselor, codului, protocolului sau rezultatelor
oprește publicarea. Se păstrează local fișierele nominale și cheia de audit.
Separarea este procedurală, fără criptare.

```sh
u=docs/research/2026-12-23-independent-1500
python3 "$u/freeze_packs.py" "$archive" "$archive/independent-1500-replay"
python3 -m pytest -q "$u/test_protocol.py"
```
