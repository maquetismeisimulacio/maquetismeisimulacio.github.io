# Maquetisme i Simulació — web del club

Nova web del club **Maquetisme i Simulació (MiS)**, feta amb [Hugo](https://gohugo.io/) (site estàtic) i [Sveltia CMS](https://sveltiacms.app/) (CMS git-based, successor de Netlify/Decap CMS). Substitueix el Google Sites antic (`sites.google.com/view/maquetismeisimulacio`).

Seccions migrades del site antic: **Inici + Calendari**, **Sobre MiS** (FAQ), **Instagram**, **X/Twitter** (pàgines accessibles des del peu, ja no són al menú) i **Arxius** (repositori de recursos, inclou el PDF de regles de Twilight Imperium 4 que hi havia al Drive). Seccions noves per als socis: **Reviews** i **AARs** (After Action Reports).

## Multiidioma (ca / es / en)

La web està en **català** (arrel, `/`), **castellà** (`/es/`) i **anglès** (`/en/`), amb un selector d'idioma a la capçalera. Les pàgines i seccions estàtiques tenen variants `*.es.md` / `*.en.md`; el calendari es genera directament en els 3 idiomes (`scripts/sync_calendar.py --locales ca,es,en`). Al CMS (Sveltia) s'ha activat `i18n: multiple_files`, de manera que cada entrada nova es pot crear/tradiruir per idioma.

## Estructura

```
mis-blog/
├── config.toml              # Configuració de Hugo (títol, menús, permalinks)
├── content/                 # Contingut en Markdown (el que edita el CMS)
│   ├── _index.md (+ .es.md / .en.md)   # Portada, textos per idioma (editable des del CMS)
│   ├── sobre-mis.md        # FAQ del club (migrat del Google Sites, traduït)
│   ├── instagram.md / twitter.md       # (fora del menú; accessibles des del peu de pàgina)
│   ├── calendari/           # Esdeveniments en 3 idiomes (sync del Google Calendar + nous via CMS)
│   ├── arxius/              # Repositori de recursos digitals
│   ├── reviews/             # Reviews dels socis (nova)
│   └── aars/                # AARs dels socis (nova)
├── i18n/
│   └── ca.toml / es.toml / en.toml   # Textos de la interfície (capçalera, peu, botons)
├── data/
│   └── club.yaml            # Contacte, xarxes, calendari, Drive (editable des del CMS)
├── layouts/                 # Plantilles Hugo (tema propi, sense dependències)
├── assets/css/style.css
├── static/
│   ├── admin/               # Sveltia CMS: index.html + config.yml  → /admin/
│   ├── images/              # Imatges pujades des del CMS (media_folder)
│   ├── arxius/              # Fitxers descarregables (PDF, etc.)
│   └── favicon.svg, images/logo.svg, robots.txt
├── archetypes/              # Plantilles per a `hugo new`
├── scripts/
│   ├── serve.sh             # hugo server (dev local)
│   ├── build.sh             # hugo --minify → ./public
│   └── sync_calendar.py     # baixa el calendari públic (ICS) i genera content/calendari/
└── .github/workflows/hugo-pages.yml  # Deploy automàtic a GitHub Pages
```

## desenvolupament local

Cal tenir [Hugo](https://gohugo.io/install/) (versió extended no必需; val la standard) al PATH.

```bash
cd ~/GIT/mis-blog
./scripts/serve.sh            # → http://localhost:1313  (CMS a http://localhost:1313/admin/)
./scripts/build.sh            # genera ./public
./scripts/sync_calendar.sh    # torna a sincronitzar el calendari de Google (opcional)
```

Per crear contingut a mà (sense CMS):

```bash
hugo new reviews/la-meva-review.md
hugo new aars/la-meva-partida.md
hugo new calendari/nou-esdeveniment.md
hugo new arxius/nou-recurs.md
```

## El CMS (Sveltia) a /admin/

El CMS es serveix des de `static/admin/` i es configura a `static/admin/config.yml`.

1. Crea un repositori a GitHub (ex. `el-teu-usuari/mis-blog`) i puja-hi aquest projecte:

   ```bash
   git remote add origin https://github.com/EL-TEU-USUARI/mis-blog.git
   git push -u origin main
   ```

2. Edita `static/admin/config.yml` i posa el teu repo:

   ```yaml
   backend:
     name: github
     repo: EL-TEU-USUARI/mis-blog
     branch: main
   ```

3. Trieu **un** dels mètodes d'autenticació:

   - **Token personal (recomanat per a pocs socis amb coneixements tècnics):** a `/admin/` trieu "Sign In with Token", genereu un token a GitHub (Settings → Developer settings → Personal access tokens → Fine-grained) amb permisos de `Contents: Read and write` i `Pull requests: Read and write` sobre aquest repositori, i enganxeu-lo.
   - **Sveltia CMS Authenticator (recomanat per a més socis):** desplegueu gratuïtament el [Sveltia CMS Authenticator](https://github.com/sveltia/sveltia-cms-auth) a Cloudflare Workers amb una GitHub App, i afegiu `base_url: https://EL-VOSTRE-AUTHENTICATOR.workers.dev` al `backend` del `config.yml`.

4. Des del CMS els socis poden editar: portada, dades del club, pàgines, calendari, arxius, **reviews** i **AARs**. Les imatges i fitxers es pugen a `static/images/` i `static/arxius/`.

## Desplegar a GitHub Pages

El workflow `.github/workflows/hugo-pages.yml` builda amb Hugo i publica a GitHub Pages en cada push a `main`.

1. Al repositori de GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. `git push` → la web queda a `https://EL-TEU-USUARI.github.io/mis-blog/`.
3. Si voleu domini propi, afegiu un fitxer `static/CNAME` amb el domini i configureu-lo a Settings → Pages.

## Calendari

- La portada embedeix el calendari públic de Google Calendar del club (igual que el Google Sites) i llista els propers esdeveniments.
- `scripts/sync_calendar.py` descarrega el feed ICS públic (`data/club.yaml` → `calendari_ics`) i genera entrades a `content/calendari/`. **No sobreescriu** fitxers existents, així que els esdeveniments creats/editats des del CMS es conserven.
- També es poden crear esdeveniments nous directament des del CMS (col·lecció "Calendari").

## Notes de la migració des del Google Sites

- S'han migrat les pàgines: Portada i Calendari, Sobre MiS (FAQ completa), Instagram, Twitter/X i Arxius.
- El calendari públic de Google es conserva (embed + ICS) i s'ha sincronitzat al contingut.
- El recurs de la secció Arxius (manual de Twilight Imperium 4 al Drive, carpeta "Regles/Manuals") s'ha descarregat a `static/arxius/` i s'enllaça també a la carpeta de Drive original.
