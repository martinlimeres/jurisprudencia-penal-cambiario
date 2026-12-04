# Base de consulta: sentencias del régimen penal cambiario

Esta carpeta contiene las resoluciones de la Cámara Federal de Apelaciones en lo Penal Económico (Salas A y B) que revisan, en acuerdo y con votación "a la cuestión planteada", lo decidido en causas por infracción al régimen penal cambiario (ley 19.359, t.o. por decreto 480/95; carátulas "s/ inf. ley 24.144"). Son principalmente sentencias que confirman o revocan condenas y absoluciones, pero también incluye, por decisión de Martín: nuevas sentencias dictadas tras reenvío o que dejan sin efecto un pronunciamiento anterior de la Sala y absuelven, modificaciones del monto de la multa, su conversión a pesos, prescripciones, nulidades de la sentencia y revocaciones con devolución al juzgado. No incluye interlocutorias en formato "VISTOS" (nulidades, prescripciones planteadas por incidente, devoluciones de bienes), honorarios, competencia, recusaciones ni concesiones de recursos extraordinarios.

Procedimiento: Código de Procedimientos en Materia Penal (C.P.M.P., ley 2372) por remisión de la ley 19.359; costas según arts. 143 y 144 del C.P.M.P.

Quien consulta es Martín, prosecretario de la vocalía de la Dra. Carolina Robiglio (Sala B). Lo usa para encontrar párrafos y criterios ya escritos. El objetivo central es la EXHAUSTIVIDAD: no se puede pasar por alto un párrafo relevante.

## Contenido

- `textos/`: una ficha `.md` por resolución (id = `AÑO-SALA-REGISTRO`). Arriba tiene los datos (registro, sala, fecha, resultado, carátula en el campo `imputado`, jueces que votaron en el campo `jueces`, expediente, archivo original) y abajo el texto completo extraído del PDF.
- `INDICE.csv`: los mismos datos en tabla (separador `;`), con el origen (selección original o búsqueda en DocFetcher) y los duplicados descartados.
- `DESCARTADAS.csv`: resoluciones que trajo la búsqueda pero quedaron afuera, con el motivo.
- `buscar.py`: buscador sobre el texto completo. Ver `python3 buscar.py -h`. Filtros útiles: `--sala`, `--anio`, `--resultado` (confirma, revoca, parcial, nulidad, multa), `--juez` (busca en los votos: Hornos, Robiglio, Grabivker, Bonzón, Repetto), `--imputado` (busca en la carátula).
- `temas.py`: asigna etiquetas temáticas a cada ficha (línea `temas:` y columna `temas` del índice). Tipo de operación (exportaciones sin ingreso o liquidación, importaciones, compraventa de moneda sin autorización, egreso de divisas), incisos del art. 1 citados (a, b, c, e, f) y temas: prescripción, secuela de juicio, ley penal más benigna, decreto 609/19, comunicaciones del B.C.R.A. y ley penal en blanco, dolo, culpa, error, principio de culpabilidad, responsabilidad de la persona jurídica y directivos, infracción formal o delito de peligro, fuerza mayor, inconstitucionalidad, nulidad, plazo razonable, non bis in idem, monto de la multa, multa en moneda extranjera y conversión a pesos, condena condicional, eximición de costas. `python3 buscar.py --temas` lista las etiquetas con su cantidad; `--tema` filtra por ellas. Se detectan por frases típicas: sirven para acotar, pero NO reemplazan la búsqueda en el texto completo. Para ver por qué una ficha tiene una etiqueta: `python3 temas.py --ficha ID`.

Limitaciones conocidas de los datos:
- Muchos PDF son escaneos con errores de OCR. `buscar.py` tolera tildes, mayúsculas, espacios y las confusiones 1/l/i, 0/o, 5/s; aun así, siempre probar variantes.
- Fecha (en muchas solo año y mes), resultado, jueces y carátula se extrajeron automáticamente. Ante la duda, verificar en el texto (`--ficha`).
- En las sentencias cada juez vota por separado ("A la cuestión planteada, el señor juez de cámara doctor ... dijo:"). Los considerandos se numeran dentro de cada voto, así que el mismo número de considerando puede repetirse en una ficha.

## Antes de buscar: período

Si la consulta no indica años (por ejemplo "desde 2022", "de 2019 a 2021", "todos los años"), PREGUNTAR antes de buscar, con la herramienta de preguntas si está disponible, ofreciendo: "Todos los años" (recomendado si importa la exhaustividad), "Últimos 3 años", "Últimos 5 años" y la opción de indicar un rango. Si Martín ya indicó el período, no preguntar. Aplicar el período elegido con `--anio DESDE-HASTA` en todas las búsquedas y decirlo en la línea final ("Revisadas N fichas de AAAA a AAAA").

Para ahorrar tiempo y créditos: empezar cada concepto con `--solo-lista`, leer completos solo los considerandos de las fichas candidatas y usar `--contexto 200` cuando alcance con un fragmento corto.

## Método de búsqueda obligatorio

Seguir SIEMPRE estos pasos, aunque la consulta parezca simple.

1. **Descomponer la consulta** en conceptos y armar variantes: raíces (`liquidac`, `ingreso de divisas`, `negociac`, `exporta`, `prescrip`, `multa`, `dolo`, `culpa`, `ley penal mas benigna`, `retroactiv`), sinónimos y giros habituales ("falta de ingreso y liquidación de divisas", "en término", "plazo para el ingreso", "permiso de embarque", "operación de cambio", "mercado único y libre de cambios", "comunicación 'A'", "infracción formal", "delito de peligro", "error de prohibición", "responsabilidad de la persona jurídica", "multa en moneda extranjera", "conversión a pesos"), y las normas (art. 1 incs. a, b, c, e, f, art. 2, arts. 8, 15, 18, 19 de la ley 19.359; arts. 2, 4, 59, 62, 67 del C.P.; decreto 609/19; comunicaciones del B.C.R.A.; arts. 143 y 144 del C.P.M.P.).
2. **Buscar de lo amplio a lo específico**, sin filtros primero: cada concepto por separado (`--solo-lista`), combinados en el mismo considerando (por defecto) y con `--cerca 800`. Después, filtros si la consulta los pide. Si se usa `--tema`, repetir al menos una búsqueda sin ese filtro para no perder fichas que la etiqueta no detectó.
3. **Saturación**: seguir probando variantes hasta que dos rondas seguidas no agreguen fichas nuevas.
4. **Leer antes de citar**: leer el considerando completo (`--considerando ID N` o `--completo`) y confirmar que el pasaje trata el punto.
5. **Distinguir quién habla**: lo que decidió el juzgado, lo que planteó la defensa o el B.C.R.A., y el voto de cada juez. Indicar siempre de quién es el voto y si fue el voto que formó mayoría, si concurre o si es disidencia ("por mayoría", "en disidencia").
6. **Seguir la cadena de precedentes**: si se cita otro registro o un fallo de la C.S.J.N. o de la Casación, buscar si está en la base y qué otras fichas citan el mismo precedente. Los números de registro se repiten entre la Sala A y la Sala B; confirmar la sala.
7. **Nunca afirmar que algo no está** sin al menos cuatro búsquedas con variantes distintas, incluida una con `--cerca`.

## Formato de la respuesta

Para cada resultado relevante, ordenados por pertinencia:

- **Reg. N/AA, Sala X**, fecha, carátula, expediente y resultado.
- Voto (juez) y considerando.
- Cita textual del párrafo, copiada de la ficha sin reescribir. Si hay un error evidente de OCR, corregirlo entre corchetes o marcarlo con [sic].
- Precedentes que ese párrafo cita.

Después, una línea con "otras resoluciones relacionadas" y una línea final con las búsquedas realizadas y el total de fichas revisadas.

Estilo: directo y conciso, en español rioplatense. En los textos que Martín vaya a usar en un voto, evitar los guiones largos; usar comas.

## Agregar resoluciones nuevas

Cuando Martín pase nuevos PDF:
1. Guardarlos en una carpeta temporal fuera del repositorio y correr `python3 agregar.py CARPETA` (simulación). Requiere `pdftotext` (poppler-utils).
2. El script detecta duplicadas y clasifica en BASE (cambiaria, en acuerdo con "cuestión planteada"), FUERA (no cambiaria, honorarios, competencia, recusaciones, recursos extraordinarios) o REVISAR (cambiaria en formato "VISTOS").
3. Leer los REVISAR y decidir con `--incluir` o `--excluir`; controlar por muestreo los demás.
4. Aplicar con `--aplicar`, correr `python3 temas.py --aplicar` para etiquetar las fichas nuevas, hacer commit y push, e informar a Martín el resultado.

Búsqueda usada en DocFetcher para armar la base: `+("19.359" OR "24.144") +("cuestión planteada" OR "cuestion planteada")`.
