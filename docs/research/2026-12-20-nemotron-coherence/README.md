# Coerența fragmentelor · 2026-12-20

Protocol exploratoriu stabilit după #136, înaintea calculului pe lot.
Folosim doar textul celor 156 de contexte. Separăm trei indicii simple.

- Repetiție locală. O pereche de cuvinte consecutive se repetă cel puțin
  o dată în fragment.
- Discontinuitate. Două propoziții vecine cu minimum trei cuvinte de
  cel puțin patru litere fiecare, fără niciun prefix comun de patru litere
  între aceste cuvinte. Separare la punct, semne de întrebare sau
  exclamare și linii noi. Ignorăm diferențele de majuscule.
- Fragmentare. Două sau mai multe segmente interioare de cel mult trei
  cuvinte, delimitate la fel. Marginile decupate nu contează.

Comparăm fiecare indiciu, reuniunea și prezența a cel puțin două indicii.
Fără ajustarea pragurilor. Evaluăm atât toate alegerile de sens cât și
subsetul la minimum 90%. Raportăm separat cele 120 fără site-uri comune
cu pilotul și lotul de 156 după scoaterea site-ului dominant din #136.
Identitatea sursei și deciziile existente intervin doar la raportare.
