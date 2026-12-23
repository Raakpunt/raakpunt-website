# raakpunt.com

De bestanden van de website raakpunt.com.

## Indeling

- `site/` bevat alles wat online staat: de pagina's, `.htaccess`, de foto en de pdf's waar de site naar linkt.
- `.github/workflows/deploy.yml` zet de site live bij Vimexx.

## Werkwijze

1. Elke wijziging komt op een aparte tak en wordt een pull request, met een korte beschrijving: welke pagina, welk onderdeel en waarom.
2. Daan bekijkt het verschil en klikt op "Merge". Pas dan gaat het live.
3. GitHub Actions uploadt via FTPS alleen de gewijzigde bestanden naar `public_html` van raakpunt.com.
4. Terugdraaien kan met "Revert" op het pull request.

Op `main` komt niets rechtstreeks; die tak kan alleen via een pull request veranderen.

## Afspraken

- Schrijfregels voor sitetekst: geen gedachtestreepjes, geen tarieven, geen citaten met namen of functies, professioneel maar niet stijf Nederlands.
- Wettelijke claims eerst controleren tegen de officiële bron of de VP-kennisbank, met datum.
- `vertrouwenspersoon-verplicht.html`: werk bij elke controle van de wetstand de datum bij "Stand gecontroleerd op" bij, ook in de vraag "verplicht in 2027?" (zichtbare tekst en FAQ-gegevens). De titel noemt het jaar ("verplicht in 2027?"); pas die elk jaar in december aan.
- Nooit VP-dossiers, casussen of namen van melders in deze repository. Deze repository is openbaar.
- Op de server staat `.ftp-deploy-sync-state.json`. Dat bestand niet verwijderen; de upload houdt daarmee bij wat er al staat.

## Kennisbanken

- `site/kennisbank-vertrouwenswerk.html` en `site/kennisbank-aanbestedingsrecht.html` staan op raakpunt.com. Ze zijn te vinden via "Kennis" in het menu (`site/kennis.html`), via de dienstpagina's en via de homepage.
- De kennisbank vertrouwenswerk wordt gemaakt en bijgehouden in het project "Ik als vertrouwenspersoon". Pas de inhoud hier niet aan: bij een update wordt het bestand in zijn geheel vervangen onder dezelfde naam.
- Na elke vervanging draai je `python3 tools/kennisbank.py`. Dat zet de site-laag er weer op: titel en deelgegevens (voor de kennisbank vertrouwenswerk een eigen zoektitel, zie `KENNISBANKEN` in het script), de regel "Lees ook", de navigatie zoals op de rest van de site, de strook "Wat je hier vindt", GoatCounter en de link naar `site/kennisbank.css`, waarmee de kennisbank de stijl van de rest van de site krijgt. Daarnaast zet het alle onderwerpen en vragen als gewone HTML in de pagina, zodat zoekmachines en AI-zoekdiensten die geen JavaScript uitvoeren de hele kennisbank kunnen lezen. Het script is veilig om vaker te draaien.
- `python3 tools/kennisbank.py --check` controleert alleen; het stopt met een foutmelding als een kennisbank niet is bijgewerkt.
- Bijwerken: na een mail "ACTIE WEBSITE" het nieuwe bestand over het oude zetten, `python3 tools/kennisbank.py` draaien en beide samen als pull request indienen met de boodschap "Kennisbank vertrouwenswerk bijgewerkt <datum>".

## Toegang

De FTP-gegevens staan alleen in de geheimen van deze repository (Settings, Secrets and variables, Actions): `FTP_SERVER`, `FTP_USERNAME` en `FTP_PASSWORD`.

## Artikelen

De pagina's in `site/artikelen/` en het blok "Artikelen" op de homepage worden gemaakt door `tools/artikelen.py`. Pas ze niet met de hand aan.

Een artikel toevoegen:
1. Maak in `content/artikelen/` een bestand `JJJJ-MM-DD-slug.md` met bovenaan `slug`, `titel`, `datum`, `linkedin` (het nummer uit de link van de post), `rubriek` (Vertrouwenswerk, Tenderwerk of Mijn pad) en eventueel `reeks`. Daaronder elke alinea op een eigen regel; een link schrijf je als `[tekst](url)`. Een afbeelding zet je in `site/artikelen/img/` en op een eigen regel als `![beschrijving](img/bestand.jpg)`; de eerste afbeelding wordt ook het voorbeeldplaatje bij delen.
2. Draai `python3 tools/artikelen.py`.
3. Commit de bron en de gegenereerde pagina's samen in een pull request.

Het overzicht toont geen datums; de datum staat alleen in het artikel zelf.

Hetzelfde script schrijft `site/sitemap.xml`. Een nieuwe vaste pagina voeg je toe aan `VASTE_PAGINAS` in `tools/artikelen.py`.
