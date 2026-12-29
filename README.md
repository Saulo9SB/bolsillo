# Bolsillo: finanzas y tareas

App personal instalable (PWA) que funciona sin internet y guarda los datos en el teléfono (IndexedDB).

## Publicarla en GitHub Pages

1. Crea un repositorio nuevo en GitHub, por ejemplo `bolsillo`. Puede ser privado si tu plan permite Pages en repos privados; si no, usa uno público (la app no lleva tus datos: estos viven en tu teléfono).
2. Sube **todos** los archivos de esta carpeta a la raíz del repo: `index.html`, `sw.js`, `manifest.webmanifest`, los íconos `.png` y `.nojekyll`.
3. En el repo ve a **Settings → Pages → Build and deployment**, elige **Deploy from a branch**, rama `main` y carpeta `/ (root)`, y guarda.
4. En uno o dos minutos queda en `https://TU-USUARIO.github.io/bolsillo/`.

## Instalarla en Android

1. Abre la dirección en **Chrome**.
2. Toca **⋮ → Instalar app** (o "Agregar a pantalla principal").
3. Ábrela desde su ícono: se ve a pantalla completa, sin barra del navegador.

## Páginas (accesos directos)

**Catálogos → Páginas** guarda ligas a tus sitios: tócalas para abrirlas, **Agregar** para sumar otra (liga, nombre, Guardar). También aparecen en **Inicio → Mis Páginas** para abrirlas con un toque. Para llegar directo, mantén presionado el ícono de Bolsillo y elige **Mis páginas**; también puedes arrastrar esa opción a la pantalla principal.

## Pasar tus datos desde la versión en Claude

1. En Bolsillo dentro de Claude: **Catálogos → Ajustes → Respaldo → Descargar**.
2. En la app instalada: **Catálogos → Ajustes → Respaldo → Restaurar** y elige el archivo.

## Sacar un APK (opcional)

1. Entra a https://www.pwabuilder.com y pega la dirección de GitHub Pages.
2. Elige **Package for stores → Android** y descarga el paquete.
3. Instala el `.apk` de prueba en tu teléfono (permite "instalar apps desconocidas"), o sube el `.aab` a Google Play.

## Checklist de despliegue

**Antes**
- [ ] Pruebas E2E en verde (`python3 tests/e2e.py`: 18/18).
- [ ] Respaldo descargado de la versión actual antes de cambiar de versión.
- [ ] `sw.js` lleva una versión nueva (el build la genera con el hash de `index.html`), así los teléfonos reciben la actualización.

**Al publicar**
- [ ] La dirección abre por **HTTPS** (Pages lo da por defecto; sin HTTPS no hay instalación, huella ni avisos).
- [ ] Chrome ofrece **Instalar app**.
- [ ] Prueba rápida: registrar un movimiento, cerrar, volver a abrir: el movimiento sigue ahí.
- [ ] Modo avión: la app abre y muestra tus datos.

**Después**
- [ ] Activar en **Ajustes**: PIN, huella y avisos.
- [ ] Restaurar el respaldo si vienes de la versión en Claude.

**Cuándo regresar a la versión anterior**
- La app no abre, se queda en blanco o un flujo de dinero calcula mal.
- Cómo: en GitHub, revierte el último commit; la versión anterior vuelve en minutos. Tus datos no se tocan, porque viven en el teléfono y no en el repo. Si la versión a la que regresas abre la base con un número menor (`indexedDB.open('bolsillo', N)`), súbelo al más reciente (hoy 4) o no podrá leer los datos.

## Límites conocidos
- Los avisos en segundo plano dependen de Chrome (sincronización periódica para apps instaladas). Si el teléfono no los da, el aviso llega al abrir la app.
- Si borras los datos de Chrome o desinstalas la app, se borra lo guardado: descarga un respaldo de vez en cuando.
