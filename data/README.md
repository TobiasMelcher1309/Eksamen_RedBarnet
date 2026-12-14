# Syntetiske demo-data

Datasættet indeholder 200 fiktive donorer med tilhørende donationer, aftaler og interaktioner. E-mailadresser bruger det reserverede `example.test`-domæne. Oplysningerne er ikke virkelige donoroplysninger.

Importer med `docker compose exec api python -m scripts.import_synthetic_data`. Importen tilføjer nye donorer og synkroniserer manglende donations- og interaktionshændelser uden at gentage allerede importerede rækker.

## Machine Learning-træningsdata

`churn_training.csv` indeholder 500 uafhængige, syntetiske historiske donorforløb med overlappende adfærdsmønstre og en vis tilfældig variation i churn-labels. Datasættet indeholder både fortsat aktive og opsagte donorforløb og bruges til modeltræning og hold-out-evaluering. Det er adskilt fra de 200 aktuelle donorprofiler i MySQL.

Træningsdataene er bevidst ikke konstrueret med én fast regel, der altid giver samme label. Derfor forventes en realistisk model ikke at opnå 100 % accuracy på holdout-data. Modellen bruger blandt andet donationshistorik, ændringer i donationsbeløb, udviklingen i de seneste donationer, afviste betalinger, ændringer i donationsaftaler, både beregnet ud fra historiske aftaler og registreret via interaktioner, klager og betalingspåmindelser. I de aktuelle demodata har en gruppe aktive donorer bevidst fået syntetiske faresignaler (faldende beløb, afviste betalinger og aftaleændringer), så dashboardet kan demonstrere høj risiko før opsigelse.

Alle data og mønstre er kunstigt konstruerede. De demonstrerer teknikken og er ikke dokumentation for faktisk donoradfærd hos Red Barnet.
