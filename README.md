<p align="center"><img src="documentation/banner.png" alt="Tipografía México: fuente variable con ejes de peso y ancho, con letras nuevas (Ő Ʒ ẞ Ⱥ Ơ ₲ Ĵ ₿) y cifras en los colores de la señalización" width="100%"></p>

# Tipografía México · versión variable

La tipografía de la **señalización carretera de México**, ahora en una sola fuente variable con dos ejes: **peso** (400 → 700) y **ancho** (90.8 → 109.1). Un solo archivo, todas las series, y cualquier punto intermedio.

Es el trabajo de diseño de **Sergio Núñez Guzmán ([uevo](https://uevo.mx))** para la **SICT** y la **SEDATU**, convertido a fuente variable, corregido y ampliado para que sirva también en texto corrido, mapas, interfaces y todas las lenguas de México.

## ¿Por qué una fuente variable?

* **Un solo archivo en lugar de diez.** Las series 1, 1.5, 2, 2.5, 3 (negrita) y 4PA–4PE (regular) caben en `Mexico[wdth,wght].ttf`; la web carga una sola descarga.
* **Cualquier peso y ancho entre las series.** ¿Un rótulo que no cabe en su tablero? Comprime el ancho un poco, sin salirte del diseño original. ¿Peso 550? También existe.
* **Ancho que se adapta al espacio.** Sirve para nombres largos de poblaciones en una señal de dimensiones fijas, o para que un texto llene su columna sin deformar las letras.
* **Una sola tipografía para todo.** Negrita para destinos y regular para leyendas secundarias, de la misma familia y con las mismas proporciones.
* **Fuentes abiertas y editables.** Las fuentes están en UFO 3 + designspace y se editan con [Fontra](https://fontra.xyz) o con cualquier editor moderno; todo lo que se agregó está dibujado en los masters, no generado al vuelo.

```css
@font-face {
  font-family: "Mexico";
  src: url("Mexico[wdth,wght].ttf") format("truetype");
  font-weight: 400 700;
  font-stretch: 90.8% 109.1%;
}
h1 { font-family: "Mexico"; font-weight: 700; font-stretch: 95%; }
.leyenda { font-family: "Mexico"; font-weight: 400; font-stretch: 109%; }
```

También hay seis instancias estáticas listas para usar (Condensed, Regular y Extended, en Regular y Bold) en `fonts/ttf` y `fonts/otf`.

## Qué se corrigió

Las fuentes originales tenían detalles que sólo se notan al usarlas en serio. Esto es lo que se arregló:

* **Cifras parejas.** El 5 y el 7 eran más bajos que el resto (698 contra 718 de las mayúsculas) y las redondas no tenían el ajuste óptico correcto. Ahora todas las cifras planas llegan a la altura de mayúscula y las redondas sobresalen lo mismo que la `O`. Además se corrigieron sus márgenes laterales y los pares que chocaban en negrita (`01`, `12`, `71`, `1.5`).
* **Acentos y puntos centrados.** Los puntos de `i`, `j` y de los acentos eran cuadrados en negrita; ahora son los mismos cuadrados redondeados en todos los pesos. La diéresis de las letras ya dibujadas (ä, ë, ï, ö, ü) se centra sobre la letra, y el acento de Ĵ ĵ ǰ se centra sobre el trazo.
* **`á` en negrita:** la `a` base se había encogido y desplazado en las series intermedias; se reparó.
* **Glifos rotos en series intermedias:** `minus`, guiones, `macron` y `fraction` estaban sesgados o desalineados, y `Ô`, `ª` y `№` estaban vacíos. Todo corregido.
* **Regular más condensado:** en «MÉXICO» la X era demasiado estrecha frente a las demás letras y la pareja C–O quedaba floja. La X de las series 4PD y 4PE recupera su proporción (1.05 veces la H, con el mismo grosor de trazo) y C–O lleva un kerning que crece con la condensación.
* **Ʒ ʒ Ƹ ƹ ẞ:** el trazo horizontal superior abarca todo el ancho del bowl, y la ẞ en negrita se dimensiona a partir de su bowl para no ensancharse.
* **Okina ʻ (U+02BB):** es la ʼ girada 180°, a la misma altura que ella y que las letras modificadoras.
* **El 5 equilibrado:** tenía la cabeza grande y la panza chica; ahora la panza es mayor y la barra superior más corta (`scripts/fix_five_balance.py`).
* **Cedillas iguales en toda la familia:** Ç ç Ş ş Ţ ţ Ȩ ȩ Ḑ ḑ Ḩ ḩ y la cedilla suelta comparten un solo dibujo, con la misma profundidad (las de letras redondas ya no bajaban más) y un trazo que sigue el peso de cada master.
* **Corchetes angulares ⟨ ⟩:** modulados como los paréntesis (finos en los extremos, gruesos al centro) y con su peso, en lugar de dos rectas de grosor uniforme.
* **Saltillos Ꞌ ꞌ** dibujados con el cuerpo del signo `!` sin su punto, no como una comilla; **ɨ** con su punto.
* **Métricas unificadas:** una sola altura de ascendente, descendente y mayúscula en todos los masters, y espacio vertical suficiente para que los acentos apilados no se recorten.
* **Compatibilidad entre masters verificada:** la interpolación no reporta ningún problema estructural y las instancias intermedias no se salen del rango de las esquinas.

## Más caracteres: de 322 a 960

La fuente original cubría lo básico del español. Ahora cubre:

* **Todos los conjuntos latinos de Google Fonts al 95–100 %** (núcleo, vietnamita y africano básico al 100 %) y **102 de los 185 caracteres** de la especificación [tm-Latin-MX](https://github.com/Typemade/tm-Latin-MX) para las lenguas indígenas de México.
* **Letras con acento apilado** (`ccmp` + anclas): se pueden escribir, por ejemplo, vocales con tilde y punto inferior, y acentos dobles agudo y grave construidos con los acentos propios de la familia.
* **Asturiano** (ḥ ḷ y *lletres volaes* ᵃ ᵉ ᵒ ʳ ˢ ᵘ, con compensación óptica medida por master).
* **Letras especiales:** Ʒ ʒ, ẞ, Ơ ơ Ư ư, Ⱥ Ⱦ Ȼ, ð þ ŋ ə ƀ, letras barradas y de IPA.
* **Símbolos:** flechas (tomadas de las propias de la familia), fracciones, superíndices y subíndices, formas geométricas y monedas (₲ ฿ ₿ con las muescas del signo de dólar).

Detalles, métodos y lo que falta: [`documentation/latin-coverage.md`](documentation/latin-coverage.md), [`documentation/latin-coverage-table.md`](documentation/latin-coverage-table.md) y [`documentation/tm-Latin-MX-coverage.md`](documentation/tm-Latin-MX-coverage.md).

## Espacio de diseño

| Master | peso | ancho | | Master | peso | ancho |
|---|---|---|---|---|---|---|
| Serie1 | 700 | 109.1 | | Serie4PA | 400 | 109.1 |
| Serie1.5 | 700 | 104.6 | | Serie4PB | 400 | 104.6 |
| Serie2 | 700 | 100 | | **Serie4PC (por omisión)** | **400** | **100** |
| Serie2.5 | 700 | 95.4 | | Serie4PD | 400 | 95.4 |
| Serie3 | 700 | 90.8 | | Serie4PE | 400 | 90.8 |

La **Serie1 es la más ancha y la Serie3 la más condensada**. Los valores de `wdth` salen de medir el avance medio de A–Z a–z 0–9 de cada master, no de suponerlo.

## Estructura del repositorio

```
sources/        Mexico.designspace, config.yaml, 10 masters Mexico-Serie*.ufo, original/ (archivos originales intactos)
fonts/          variable/Mexico[wdth,wght].ttf · ttf/ y otf/ (6 instancias)
scripts/        el proceso completo, reproducible
documentation/  banner, informes de cobertura y de compensación óptica
```

Para reconstruir: `bash scripts/build.sh` (necesita `gftools`, `fontmake` y `ufoLib2`). Los scripts de comprobación son `scripts/test_latin_coverage.py`, `test_asturian.py` y `test_digits.py`. El banner se regenera con `scripts/render_banner.py`.

## Pendientes

1. De la especificación tm-Latin-MX faltan sobre todo versalitas, letras de origen griego, ligaduras de africadas y diacríticos de anillo y de "tachuela". Tampoco están ₪ ₹ ₼ ₾ ℮ ɤ Ɤ Ʝ Ꞵ ꞵ Ꞷ ꞷ ᶿ ᶶ. No hay alternos por idioma (`locl`).
2. Quedaron fuera de la exportación las flechas `arrowD2–D5`, `estimate` y `Ѳ ѳ`, que sólo existían en un peso.
3. Los acentos tienen una no linealidad máxima de 22 unidades entre masters ([`documentation/residual-deviations.txt`](documentation/residual-deviations.txt)); es una revisión de diseño, no un error de compilación.
4. No se ha corrido `fontbakery`.

## Créditos

* **Diseño original de la tipografía:** Sergio Núñez Guzmán ([uevo](https://uevo.mx)), para la **Secretaría de Infraestructura, Comunicaciones y Transportes (SICT)** y la **Secretaría de Desarrollo Agrario, Territorial y Urbano (SEDATU)**. Repositorio de partida: [tooclassyforthisworld/TipografiaMexico](https://github.com/tooclassyforthisworld/TipografiaMexico).
* **Referencia normativa y de uso:** el [*Manual de señalización y dispositivos para el control del tránsito en calles y carreteras*](https://micrs.sct.gob.mx/images/DireccionesGrales/DGST/Manuales/Manual_de_se%C3%B1alizaci%C3%B3n_y_dispositivos_para_el_control_de_transito/Manual_se%C3%B1alizacion.pdf) (SICT, Dirección General de Servicios Técnicos). Es la referencia de uso de esta tipografía en señales; el banner se inspira en la paleta de sus placas.
* **Conjunto de caracteres de referencia:** [Typemade/tm-Latin-MX](https://github.com/Typemade/tm-Latin-MX) (MIT).
* **Conversión a fuente variable, correcciones y ampliación de cobertura:** Adolfo ([tooclassyforthisworld](https://github.com/tooclassyforthisworld)), con Claude (Anthropic), diciembre de 2026.
