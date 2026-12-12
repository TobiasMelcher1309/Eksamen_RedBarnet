# Syntetiske demo-data

CSV-filerne indeholder 100 fiktive donorer og relaterede donationer, aftaler og interaktioner. E-mailadresser bruger det reserverede `example.test`-domæne. Oplysningerne er ikke virkelige donoroplysninger.

Importer med `docker compose exec api python -m scripts.import_synthetic_data`.


## Churn-labels til machine learning-demo

Aftalerne indeholder både `active` og `cancelled` som syntetiske statuslabels.
Mini-modellen bruger `cancelled` som churn-label og `active` som fortsat donor.
Der er 83 aktive og 17 opsagte eksempler i datasættet. Modellen bruger ikke
aftalestatus som inputfeature; status bruges kun som det svar, modellen skal lære
at forudsige. Alle mønstre er kunstigt konstruerede og er kun til demonstration.
