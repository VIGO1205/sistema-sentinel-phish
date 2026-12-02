# Marca Sentinel

Logo creado para la plataforma de concientización y simulaciones educativas de phishing.

## Archivos

- `sentinel-logo-horizontal.png`: símbolo y nombre, fondo transparente; útil para documentos y presentaciones con fondo claro.
- `sentinel-mark.png`: símbolo maestro de 1024 × 1024 con transparencia.
- `sentinel-favicon.ico`: icono multirresolución de 16, 32, 48, 64, 128 y 256 px.
- `sentinel-icon-16.png`, `sentinel-icon-32.png`, `sentinel-icon-48.png`: iconos pequeños transparentes.
- `sentinel-icon-192.png` y `sentinel-icon-512.png`: versiones para aplicaciones.
- `sentinel-apple-touch-icon.png`: icono de 180 × 180 para dispositivos Apple.
- `PROMPTS.md`: especificaciones utilizadas para la generación.
- `assets.json`: colores y procedencia de los activos.

## Diseño y uso

El símbolo combina un escudo y una S, con verde bosque y verde claro. Conserva sus proporciones y deja espacio alrededor. En tamaños pequeños usa el símbolo sin texto. El logo horizontal contiene texto oscuro y está pensado para fondos claros. En el sistema, el símbolo se acompaña de texto HTML para conservar legibilidad y accesibilidad tanto en el panel oscuro como en el acceso claro.

Los archivos de ejecución se encuentran en `frontend/src/assets/brand/`; Vite los publica con nombres que contienen una huella de contenido en `/assets/`. Los enlaces de favicon e icono Apple están en `frontend/index.html` y el componente común de marca está en `frontend/src/App.tsx`.

## Procedencia y verificación

Los dos diseños se generaron con la herramienta integrada `image_gen`, sin usar la CLI ni una clave API del proyecto. Se conservaron los canales alfa originales y se prepararon los tamaños de distribución e ICO. Se comprobó la legibilidad del símbolo a 16, 32, 48, 96 y 180 px sobre fondos claros y oscuros, la carga de los archivos publicados y la marca visible en el formulario de acceso.
