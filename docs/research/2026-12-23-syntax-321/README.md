# Filtre sintactice pe 321 de fragmente auditate

Comparație retrospectivă cu [regulile existente](../2026-12-23-agreement/README.md).
Unitatea este fragmentul, nu forma sau scorul de raritate. Din 150 de
forme, 125 au fragmente. Din 50, au 41. Nicio etichetă nouă.

| Lot | Fragmente | Eligibile / respinse / neclare | Acceptate de baza prose în aceeași ordine |
|---|---:|---:|---:|
| 150 | 242 | 141 / 67 / 34 | 58 / 9 / 20 |
| 50 | 79 | 12 / 30 / 37 | 5 / 8 / 23 |

Fiecare celulă arată **false eliminate / corecte pierdute / neclare eliminate**
față de aceeași bază. Rândurile nu se adună. Un fragment acceptat este
fals dacă era respins în audit, corect dacă era eligibil. Cele 71 de
fragmente neclare rămân separate.

| Filtru | 150 | 50 |
|---|---:|---:|
| Doar conflicte de acord | 0 / 0 / 0 | 1 / 0 / 0 |
| Doar enumerări cu virgule | 0 / 2 / 1 | 1 / 1 / 2 |
| Ambele (screen) | 0 / 2 / 1 | 2 / 1 / 2 |
| Screen + excluderea coordonărilor | 0 / 10 / 4 | 3 / 2 / 4 |
| Strict (+ acord adjectival explicit sau rol nominal) | 2 / 13 / 7 | 6 / 3 / 10 |
| Strict fără interdicția coordonărilor | 2 / 13 / 7 | 6 / 3 / 10 |
| Strict cu verbele admise după excluderea coordonărilor | 2 / 12 / 7 | 5 / 2 / 6 |

- Singurul conflict eliminat este la „utilizabil” pe 50. Un exemplu
  nu justifică blocarea automată.
- După screen, interdicția coordonărilor pierde încă opt exemple corecte
  pe 150 (inclusiv două pentru „lăcuire”) fără câștig. Pe 50 elimină
  „rănire” fals, dar pierde „ierarhiza” corect.
- După excluderea coordonărilor, cerința de dovadă explicită elimină
  încă 2 false pentru 3 corecte pierdute pe 150 și 3 pentru 1 pe 50.
  Eliminarea interdicției din regula strictă lasă toate cele 321 de
  decizii identice. Lipsa dovezii explicite blochează deja coordonările
  respective. Verbele nu au o cale pozitivă în această regulă.
- Strict rămân 45 corecte și 7 false pe 150, respectiv 2 corecte și
  2 false pe 50. Doar cinci acceptări corecte la baza lotului 50.
  Nu extrapolăm proporțiile la inventar.

## Metodă și reproducere

335 de ocurențe. Aliniere exactă la poziția salvată, spaCy ro_core_news_sm
3.7.0 cu parser local. Verificăm POS, lemă și morfologie față de arhivă.
Baza prose cere grafie exactă, română local și global, calitate, lemă,
candidat lexical compatibil la același offset, filtre de participiu,
supin și proză. text_ok descrie doar euristica de proză.
Un fragment trece dacă o singură ocurență îndeplinește toate condițiile.
Abia apoi asociem auditul după formă și hash de document, verificând textul.
Fișierele sursă sunt verificate prin SHA-256.

[Ocurențe](results/occurrences.csv) · [Fragmente](results/fragments.csv) ·
[Bilanț](results/metrics.csv). Din proiect, cu archive setat la calea
absolută a directorului privat build/d1, fără transfer de date.

```sh
set -e
base=docs/research/2026-12-23
d=$base-syntax-321
dest=$(mktemp -d)
export PYTHONPATH=src:$base-agreement:$base-fineweb-five:$base-recover-761
"$archive/spacy-pos-env/bin/python" "$d/run.py" "$archive" "$dest"
diff -qr "$d/results" "$dest"
```
