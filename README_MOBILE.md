# Nzina Market — Application mobile (Capacitor)

Le projet Nzina Market est une PWA web (FastAPI + HTML/Tailwind/JS) qui peut être transformée en application mobile native Android/iOS publiable sur le Play Store et l'App Store, tout en restant accessible comme site web et PWA.

## Structure

- `app/` — Backend FastAPI (inchangé, servi sur `http://127.0.0.1:8000`)
- `static/` — Frontend PWA autonome (index.html, app.js, style.css, manifest.json, sw.js)
- `capacitor.config.json` — Configuration Capacitor
- `package.json` — Dépendances Node.js / Capacitor

## Lien web ↔ mobile

Le dossier `static/` est partagé :
- **Web / PWA** : FastAPI sert `static/index.html` à l'adresse `http://127.0.0.1:8000/`
- **Mobile** : Capacitor copie le contenu de `static/` dans le projet natif et l'affiche dans une WebView

L'URL de l'API backend est configurable dans `static/app.js` via la variable `API_BASE_URL` (par défaut `http://127.0.0.1:8000`). Pour l'APK de production, modifiez cette valeur vers l'URL de votre serveur distant.

## Commandes d'installation (Windows)

### 1. Installer Node.js
Télécharger et installer Node.js LTS depuis https://nodejs.org/ (inclut npm).
Vérifier l'installation :
```powershell
node --version
npm --version
```

### 2. Installer les dépendances Capacitor
Dans le dossier `C:\Users\SONGTAMA JASON MIKE\Desktop\nzina_market\` :
```powershell
npm install
```

### 3. Ajouter la plateforme Android
```powershell
npm run cap:add:android
```

### 4. Synchroniser les fichiers web vers le projet natif
À chaque modification du frontend (`static/`) :
```powershell
npm run cap:sync
```

### 5. Ouvrir Android Studio
```powershell
npm run cap:open:android
```
Dans Android Studio :
- Compiler l'APK : `Build > Build Bundle(s) / APK(s) > Build APK(s)`
- Compiler l'AAB (Play Store) : `Build > Build Bundle(s) / APK(s) > Build Bundle(s) / AAB(s)`

## Configuration de l'application

### Icône et écran de démarrage
Placer les ressources dans `android/app/src/main/res/` :
- `mipmap-*/ic_launcher.png` — icône de l'app
- `drawable-*` — splash screen (ou utiliser le plugin `@capacitor/splash-screen`)

### Nom de l'app
Déjà défini dans `capacitor.config.json` (`appName: "Nzina Market"`). Il est aussi possible de le modifier dans `android/app/src/main/res/values/strings.xml`.

### URL de l'API pour l'APK
Modifier `static/app.js`, ligne :
```javascript
const API_BASE_URL = "http://127.0.0.1:8000";
```
Remplacer par l'URL de production (ex: `https://api.nzina-market.cm`) avant de générer l'APK de release.

## Déploiement web/PWA en parallèle

Le même dossier `static/` sert les deux cibles sans conflit :

| Cible | Comment y accéder | Dossier utilisé |
|-------|-------------------|-----------------|
| Site web / PWA | `http://127.0.0.1:8000/` (via FastAPI) | `static/` |
| App mobile (Capacitor) | WebView natif Android/iOS | `static/` (copié via `cap sync`) |

Pour garder le déploiement web actif :
1. Lancer le backend : `C:\Users\SONGTAMA JASON MIKE\venv\Scripts\python.exe -m uvicorn app.main:app --reload`
2. Accéder à `http://127.0.0.1:8000/` depuis un navigateur (PWA installable via `manifest.json` + `sw.js`)
3. Pour le mobile : exécuter `npm run cap:sync` puis ouvrir Android Studio

Aucun changement n'est nécessaire dans le backend FastAPI : il continue de servir le site web et l'API, tandis que Capacitor embarque les fichiers statiques pour l'application mobile.
