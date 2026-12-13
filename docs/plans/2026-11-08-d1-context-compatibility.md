# D1: compatibilitate formă/sens/POS în contexte

2026-11-08. TDD; interfețele CSV/transport/raport deja convenite.

## Protocol înainte de inferență

- Toate321 contextele existente,166 forme din loturile150/50. Ordine context_id;
  fără selecție după etichetă. Referință: auditul anterior al asistentului,
  nu gold uman independent. Scorurile umane nu sunt necesare acestui experiment.
- Native Choice, trei clase: compatible/incompatible/unclear. Compatibilitatea
  privește forma exactă și sens/POS susținute de pachetul lexical furnizat.
  POS absent din setul înghețat = în afara contractului, nu imposibil în română.
  Definiție lipsă ≠ incompatibilitate; fără contradicție clară, răspuns neclar.
- Nume proprii, grafie cu alte diacritice, altă flexiune, restricții încălcate,
  text evident incoerent nu sunt mărturii valide. Registrul rar/tehnic/vechi/vulgar
  nu implică incompatibilitate. Majusculele s-au pierdut prin normalizare;
  fragmentele sunt scurte, uneori trunchiate; incertitudinea rămâne explicită.
- Prompt: numai word, lexical integral, context brut. Fără decision,
  review_decision, reason, observed_pos, exclusion, frecvențe sau scoruri.
  Maparea audit eligible/rejected/unresolved → compatible/incompatible/unclear
  se face numai după inferență. Nu folosim doar contextele eligibile din packet.
- Decoder: Choice argmax; egalități → unclear. Fără prag ajustat pe rezultate.
  Probabilitățile nu sunt estimări calibrate ale corectitudinii. Eroare transport
  sau schemă → oprire și checkpoint, niciodată unclear.
- Maximum321 apeluri, secvențiale, runtime16384/parallel1. Lifecycle existent:
  verificare RAM, generator, Qwen autorizat; descărcare numai instanță D1 proprie.
  Hash-uri surse/cod/model și buget context înghețate înainte. Fără trunchiere.
- CSV predicții + receipts locale durabile; reluare doar cu aceleași intrări/config.
  Nicio evaluare nouă, modificare DB, scor, etichetă ori extrapolare la counts.

## Măsurare și decizie

Matrice3×3, acord/balanced agreement, precizie și recall pentru acceptare,
rejected→compatible și unresolved→compatible, abstention și acord pe subsetul
cu decizii ferme; separat150/50 și lipsuri definiții/POS. Referință constantă
pe fiecare clasă. Numărul de contexte și de forme ambele raportate; nu presupunem
că două contexte ale aceleiași forme sunt observații independente.

Pilot diagnostic: nicio promovare automată, prag reglat retrospectiv sau
rescriere a auditului. Analizăm manual dovezile deja existente în divergențe,
fără a cere utilizatorului alte evaluări. Eventuala regulă de acceptare trebuie
înghețată și verificată separat; două snippets/formă nu curăță frecvența corpusului.

## Pași

- [x] TDD proiecție fără etichete, Choice3, neclar distinct, checkpoint/resume,
  rezultate invalide, proveniență surse/model, raport offline, buget context.
- [x] Înghețare; verificare RAM; rulare321; audit resurse/receipts/inputuri.
- [x] Comparație, exemple divergente, recomandare; teste complete și jurnal.

## Executat și concluzie

- [x]321/321 cereri secvențiale, zero retries/eșecuri; niciun câmp de audit în
  payload. Max6090 tokeni, bound10522, context16384; RAM21,85GiB înainte/min13,16GiB.
  Qwen descărcat3 ori; D1 propriu descărcat;403 inputuri protejate intacte.
- [x]14 teste noi;1149passed,78skipped,479subtests. Ruff PASS; replay comparator
  identic byte-for-byte; matrice verificată independent din receipts.
- [x][Raport, exemple și reproducere](../research/2026-11-08-d1-context-compatibility.md).

D1:48 compatibile,13 incompatibile,260 neclare. Acord118/321=36,8%; acceptări
confirmate40/48=83,3%, recall40/153=26,1%. Patru acceptări contrazic respingeri
(otel×2,pag,dorian), alte4 depășesc audituri neclare. Două respingeri contrazic
sensuri susținute (sex,rahat). Abținere81%; fără definiții93/93 neclare, dar și
167/228 cu definiții rămân neclare. Nu promovăm semantic sau numeric.

**Următorul pas propus, neexecutat:** întrebări separate pentru grafie/tip de
apariție, POS, sens/restricții, coerență; da/nu/neclar pe fiecare axă și agregare
predeclarată. Aceleași contexte, fără scoruri/audit în prompt, fără word-specific
exceptions. Control: pilotul curent. Nu confundăm scăderea abținerii cu validarea;
urmărim separat acceptările greșite. Dataset inspectat = dezvoltare, nu holdout.

Leftovers: surse fără definiții/POS complete; sensibilitatea la rubrică; lipsa
unei validări independente pentru acceptare automată; imposibilitatea de a
curăța counts corpus din două fragmente. Fără evaluări noi solicitate utilizatorului.

### Continuare: cele trei axe,2026-11-08

[Experimentul separat grafie/POS/sens a fost implementat și rulat](2026-11-08-d1-context-axes.md):
963 apeluri. Neclar260→27, dar eligibile respinse2→101; acceptări eligibile40→38.
POS este axa dominantă în respingerile greșite. Fără promovare; următorul diagnostic
propus identifică POS-ul observat înaintea unei comparații deterministe.
