"""Arma la presentación (HTML con gráficos SVG) a partir de los números de docs/02_diseno.md.

Uso:  python docs/presentacion/hacer_presentacion.py
Después se exporta a PDF con Edge o Chrome sin cabeceras (ver exportar_pdf.ps1).
"""
from html import escape
from pathlib import Path

AQUI = Path(__file__).parent

AZUL = "#2575e0"
NARANJA = "#f07432"
GRIS = "#a3a8b2"
TINTA = "#1b1f2a"
SUAVE = "#5b6475"
VERDE = "#1f9d6b"


def n(v, d=4, signo=False):
    s = f"{abs(v):.{d}f}".replace(".", ",")
    if v < 0:
        return "−" + s
    return ("+" if signo else "") + s


# ---------------------------------------------------------------- gráficos

def barras(filas, vmin, vmax, ancho=560, alto_fila=40, ancho_etiqueta=250,
           d=4, ref=None, ref_txt="", series=None):
    """filas: (etiqueta, [valores], negrita). series: colores por valor."""
    series = series or [AZUL]
    k = len(series)
    sub = (alto_fila - 12) / k
    zona = ancho - ancho_etiqueta - 70
    x = lambda v: ancho_etiqueta + (v - vmin) / (vmax - vmin) * zona
    alto = len(filas) * alto_fila + 30
    out = [f'<svg width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}" class="g">']
    for i, (et, vals, neg) in enumerate(filas):
        y0 = 10 + i * alto_fila
        peso = "700" if neg else "400"
        out.append(f'<text x="{ancho_etiqueta - 12}" y="{y0 + alto_fila / 2 - 2}" '
                   f'text-anchor="end" dominant-baseline="middle" font-size="16" '
                   f'font-weight="{peso}" fill="{TINTA}">{escape(et)}</text>')
        for j, v in enumerate(vals):
            if v is None:
                continue
            col = series[j] if not isinstance(series[j], (list, tuple)) else series[j][i]
            yb = y0 + 3 + j * sub
            w = max(x(v) - ancho_etiqueta, 1)
            out.append(f'<rect x="{ancho_etiqueta}" y="{yb}" width="{w}" height="{sub - 3}" '
                       f'rx="3" fill="{col}"/>')
            out.append(f'<text x="{ancho_etiqueta + w + 6}" y="{yb + (sub - 3) / 2}" '
                       f'dominant-baseline="middle" font-size="14" font-weight="{peso}" '
                       f'fill="{SUAVE}">{n(v, d)}</text>')
    if ref is not None:
        xr = x(ref)
        out.append(f'<line x1="{xr}" x2="{xr}" y1="4" y2="{alto - 22}" stroke="{TINTA}" '
                   f'stroke-dasharray="5 4" stroke-width="1.5"/>')
        out.append(f'<text x="{xr}" y="{alto - 6}" text-anchor="middle" font-size="13" '
                   f'fill="{TINTA}">{escape(ref_txt)}</text>')
    out.append("</svg>")
    return "".join(out)


def bosque(filas, vmin, vmax, ticks, ancho=560, alto_fila=38, ancho_etiqueta=250, d=4):
    """filas: (etiqueta, estimación, bajo, alto). Azul si el intervalo no toca el 0."""
    zona = ancho - ancho_etiqueta - 20
    x = lambda v: ancho_etiqueta + (v - vmin) / (vmax - vmin) * zona
    alto = len(filas) * alto_fila + 40
    out = [f'<svg width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}" class="g">']
    for t in ticks:
        out.append(f'<line x1="{x(t)}" x2="{x(t)}" y1="4" y2="{alto - 30}" stroke="#e3e5ea"/>')
        out.append(f'<text x="{x(t)}" y="{alto - 12}" text-anchor="middle" font-size="13" '
                   f'fill="{SUAVE}">{n(t, 3, True) if t else "0"}</text>')
    out.append(f'<line x1="{x(0)}" x2="{x(0)}" y1="4" y2="{alto - 30}" stroke="{TINTA}" stroke-width="1.5"/>')
    for i, (et, e, lo, hi) in enumerate(filas):
        y = 10 + i * alto_fila + alto_fila / 2
        col = AZUL if (lo > 0 or hi < 0) else GRIS
        out.append(f'<text x="{ancho_etiqueta - 12}" y="{y}" text-anchor="end" '
                   f'dominant-baseline="middle" font-size="15" fill="{TINTA}">{escape(et)}</text>')
        out.append(f'<line x1="{x(lo)}" x2="{x(hi)}" y1="{y}" y2="{y}" stroke="{col}" '
                   f'stroke-width="4" stroke-linecap="round"/>')
        out.append(f'<circle cx="{x(e)}" cy="{y}" r="6.5" fill="{col}" stroke="white" stroke-width="2"/>')
        out.append(f'<text x="{x(hi) + 8}" y="{y}" dominant-baseline="middle" font-size="13" '
                   f'fill="{SUAVE}">{n(e, d, True)}</text>')
    out.append("</svg>")
    return "".join(out)


def curva_beta(ancho=600, alto=380):
    pts = [(39.2, .1462, "beta 0 (elegido)"), (46.9, .1431, "0,1"), (55.5, .1358, "0,2"),
           (62.8, .1235, "0,3"), (69.5, .1041, "0,4"), (73.5, .0789, "0,5")]
    pop = (8.0, .0927)
    x0, x1, y0, y1 = 0, 80, .07, .155
    ml, mb, mt, mr = 60, 50, 10, 20
    X = lambda v: ml + (v - x0) / (x1 - x0) * (ancho - ml - mr)
    Y = lambda v: mt + (y1 - v) / (y1 - y0) * (alto - mt - mb)
    o = [f'<svg width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}" class="g">']
    for t in (0, 20, 40, 60, 80):
        o.append(f'<line x1="{X(t)}" x2="{X(t)}" y1="{mt}" y2="{alto - mb}" stroke="#e3e5ea"/>')
        o.append(f'<text x="{X(t)}" y="{alto - mb + 20}" text-anchor="middle" font-size="13" fill="{SUAVE}">{t}%</text>')
    for t in (.08, .10, .12, .14):
        o.append(f'<line x1="{ml}" x2="{ancho - mr}" y1="{Y(t)}" y2="{Y(t)}" stroke="#e3e5ea"/>')
        o.append(f'<text x="{ml - 8}" y="{Y(t)}" text-anchor="end" dominant-baseline="middle" font-size="13" fill="{SUAVE}">{n(t, 2)}</text>')
    o.append(f'<text x="{(ancho + ml) / 2}" y="{alto - 6}" text-anchor="middle" font-size="14" fill="{SUAVE}">cobertura del catálogo (más variedad →)</text>')
    o.append(f'<text x="14" y="{(alto - mb) / 2}" transform="rotate(-90 14 {(alto - mb) / 2})" text-anchor="middle" font-size="14" fill="{SUAVE}">NDCG@10 (2022)</text>')
    d = " ".join(f"{'M' if i == 0 else 'L'}{X(a)},{Y(b)}" for i, (a, b, _) in enumerate(pts))
    o.append(f'<path d="{d}" fill="none" stroke="{AZUL}" stroke-width="3"/>')
    for i, (a, b, t) in enumerate(pts):
        r = 8 if i == 0 else 5.5
        o.append(f'<circle cx="{X(a)}" cy="{Y(b)}" r="{r}" fill="{AZUL}" stroke="white" stroke-width="2"/>')
        if i == 0:
            o.append(f'<text x="{X(a) - 12}" y="{Y(b) + 5}" text-anchor="end" font-size="14" font-weight="700" fill="{TINTA}">{t}</text>')
        else:
            o.append(f'<text x="{X(a) + 10}" y="{Y(b) - 10}" font-size="14" fill="{TINTA}">{t}</text>')
    o.append(f'<circle cx="{X(pop[0])}" cy="{Y(pop[1])}" r="7" fill="{GRIS}"/>')
    o.append(f'<text x="{X(pop[0]) + 12}" y="{Y(pop[1]) + 4}" font-size="14" fill="{SUAVE}">Popularidad del último año</text>')
    o.append("</svg>")
    return "".join(o)


def leyenda(*items):
    return '<div class="leyenda">' + "".join(
        f'<span><i style="background:{c}"></i>{escape(t)}</span>' for c, t in items) + "</div>"


# ---------------------------------------------------------------- diapositivas

S = []


def slide(kicker, titulo, cuerpo, clase=""):
    S.append((kicker, titulo, cuerpo, clase))


# 1. Portada
slide("", "", f"""
<div class="portada">
  <div class="sobre">Taller de Resolución de Problemas 2 · Universidad Austral · Trabajo final, opción B</div>
  <h1>Un recomendador de películas<br>para Netflix Argentina<br><span>que le gana a «lo más popular»</span></h1>
  <div class="gran">
    <div><b>+34%</b><small>de NDCG@10 sobre lo más popular de los últimos 90 días,<br>en la prueba final con 2023, usada una sola vez</small></div>
    <div><b>39% <em>vs</em> 7%</b><small>del catálogo aparece en alguna lista:<br>acierta más y recomienda menos obvio</small></div>
  </div>
  <div class="fecha">Diciembre de 2026</div>
</div>""", "tapa")

# 2. El problema
slide("El problema", "Recomendar a cada persona 10 películas que le gusten más que «lo más popular»", f"""
<div class="cols">
  <div>
    <p>La fila de siempre es la misma para todos: lo más visto. Es un rival difícil, porque lo popular <b>suele gustar</b>.</p>
    <p>Nuestro objetivo: una lista de 10 películas <b>para cada usuario</b> que acierte más, con evidencia y no por intuición.</p>
    <div class="take">Método: <b>una decisión por vez</b>. Si un experimento puede responderla, se hace el prototipo más chico que alcance, se mira el número con su intervalo de confianza y se anota qué se descartó.</div>
  </div>
  <div>
    <table class="t">
      <tr><th>Punto de la consigna</th><th>Dónde</th></tr>
      <tr><td>1. Cruce MovieLens - IMDb - TMDB, con chequeos</td><td>Datos</td></tr>
      <tr><td>2. Modelo propio o mejora clara del de la clase</td><td>Decisiones 2 y 6</td></tr>
      <tr><td>3. Tabla: popularidad, precision, recall, NDCG, cobertura, novedad, intervalo</td><td>Tabla final y 2023</td></tr>
      <tr><td>4. Arranque en frío: títulos y usuarios nuevos</td><td>Decisión 7</td></tr>
      <tr><td>5. Diseño del A/B test</td><td>Decisión 8</td></tr>
      <tr><td>6. Limitaciones</td><td>Al final</td></tr>
    </table>
  </div>
</div>""")

# 3. Datos
slide("Datos · punto 1 de la consigna", "Cuatro fuentes unidas por código, con el cruce verificado", f"""
<div class="fuentes">
  <div><h3>MovieLens 32M</h3><b>32 millones de notas</b><span>200.948 usuarios · 1995 a oct. 2023</span><em>Qué le gustó a cada uno</em></div>
  <div><h3>IMDb</h3><b>13 millones de títulos</b><span>géneros, directores, nota media</span><em>De qué es cada película</em></div>
  <div><h3>TMDB</h3><b>Catálogo de Netflix AR</b><span>4.986 películas · sinopsis de 4.081</span><em>Qué se puede ver</em></div>
  <div><h3>Netflix Top 10</h3><b>Ranking semanal</b><span>Argentina</span><em>Qué es popular ahora</em></div>
</div>
<div class="cols" style="margin-top:26px">
  <table class="t chico">
    <tr><th>Chequeo del cruce</th><th>Resultado</th></tr>
    <tr><td>Las 4.000 películas del modelo, encontradas en IMDb</td><td><b>100%</b></td></tr>
    <tr><td>Mismo año (±1) en MovieLens, IMDb y TMDB</td><td><b>99,9%</b></td></tr>
    <tr><td>Correlación nota media MovieLens - IMDb</td><td><b>0,92</b></td></tr>
    <tr><td>Sospechosas revisadas a mano</td><td>9, todas bien unidas</td></tr>
    <tr><td>Top 10 unido al catálogo por título</td><td>62% (lo demás ya no está)</td></tr>
  </table>
  <div class="take naranja"><b>El dato que condiciona todo:</b> la mitad del catálogo argentino (49,5%) no tiene ninguna nota en MovieLens, y ninguna de las 1.368 películas estrenadas desde 2024 llega a 50 notas. Los estrenos son el problema central.</div>
</div>""")

# 4. Evaluación
slide("Decisión 4 · cómo se mide", "Se entrena con el pasado y se prueba con el futuro, con la misma fecha para todos", f"""
<div class="linea">
  <div class="fila"><span class="et">Validación</span><div class="barra"><i class="tr" style="width:72%">entrena hasta 2021</i><i class="pr" style="width:14%">mide 2022</i></div><span class="uso">elegir modelos y ajustes</span></div>
  <div class="fila"><span class="et">Repetición</span><div class="barra"><i class="tr" style="width:58%">entrena hasta 2020</i><i class="pr" style="width:14%">mide 2021</i></div><span class="uso">ver que no fue suerte</span></div>
  <div class="fila"><span class="et">Prueba final</span><div class="barra"><i class="tr" style="width:86%">entrena hasta 2022</i><i class="pr fin" style="width:14%">2023</i></div><span class="uso"><b>una sola vez</b> (18/12/2026)</span></div>
</div>
<div class="cols" style="margin-top:30px">
  <div>
    <h4>Por qué no «las últimas 5 notas», como en la clase</h4>
    <p>En el 93,2% de los usuarios, las 5 notas de prueba llegan a menos de 1 hora del entrenamiento (77,9%: menos de 1 minuto). No es el futuro: es la misma sesión. Y sin una fecha común <b>no existe «lo más popular ahora»</b> para comparar.</p>
  </div>
  <div>
    <h4>Qué se mide</h4>
    <p><b>NDCG@10</b> (principal): cuántas de las 10 le gustaron, premiando que estén arriba. «Le gustó» = nota de 4 o más.<br>
    Además precision, recall, cobertura y novedad. Intervalo de 95% por bootstrap de usuarios.<br>
    <span class="muted">Antes, el código se validó reproduciendo los números de la clase.</span></p>
  </div>
</div>""")

# 5. Rival
slide("Decisión 5 · el rival", "Elegimos el rival más difícil: lo más popular de los últimos 90 días",
      f"""<div class="cols c55">
<div>{barras([
    ("Popularidad histórica (la clase)", [.0594], False),
    ("Popularidad del último año", [.0927], False),
    ("Más vistas, últimos 180 días", [.1448], False),
    ("Gustos de los últimos 90 días", [.1500], True),
    ("EASE solo (nuestro modelo)", [.1462], True),
], 0, .17, ancho=600, alto_fila=52, ancho_etiqueta=270, series=[[GRIS, GRIS, GRIS, TINTA, AZUL]])}
<div class="nota">NDCG@10, validación 2022</div></div>
<div>
  <p>Contra la popularidad histórica, <b>cualquier modelo parece bueno</b>: está 2,5 veces por debajo.</p>
  <p>Con el rival de 90 días la vara sube: <b>nuestro modelo solo empata</b> (−0,004, intervalo [−0,012; +0,003]).</p>
  <div class="take">EASE aprende <b>qué películas van juntas</b>, pero no <b>cuáles son actuales</b>. Esto marcó el resto del diseño.</div>
</div></div>""")

# 6. Qué es gustar
slide("Decisión 2 · qué es «le gustó»", "El modelo aprende solo de las notas de 4 o más, no de todo lo visto",
      f"""<div class="cols c55">
<div>{barras([
    ("Todo lo visto (como en la clase)", [.1202], False),
    ("Todo, pesado por la nota", [.1404], False),
    ("Sobre el promedio del usuario", [.1445], False),
    ("Solo notas de 4 o más", [.1462], True),
], .10, .155, ancho=600, alto_fila=56, ancho_etiqueta=270, series=[[GRIS, GRIS, GRIS, AZUL]])}
<div class="nota">NDCG@10 de EASE, validación 2022, 5.830 usuarios</div></div>
<div>
  <p>«Todo lo visto» trata igual una película amada y una odiada.</p>
  <p>Quedarse con las de 4 o más suma <b>+0,026</b> [+0,023; +0,030], un 22% más.</p>
  <p class="muted">«Sobre el promedio del usuario» empata, pero es más difícil de explicar.</p>
  <div class="take">Probamos después lo opuesto, usar las notas bajas como «no me gustó» con peso negativo: <b>no suma</b> (+0,0001). Lo que importa es qué le gusta a cada uno.</div>
</div></div>""")

# 7. Acierto vs descubrimiento
slide("Decisión 3 · acierto o descubrimiento", "Sin perilla de «sorprendeme»: el modelo ya se adapta solo a cada usuario",
      f"""<div class="cols c55">
<div>{curva_beta()}</div>
<div>
  <p>Dividir el puntaje por popularidad<sup>beta</sup> da listas menos obvias, pero <b>cada paso cuesta acierto</b>.</p>
  <p>La intuición era buena: hay gente de gustos conocidos y gente de gustos raros, y el rasgo se mantiene (correlación 0,44).</p>
  <p>Pero EASE <b>ya lo hace solo</b>: la novedad de lo que recomienda sigue la del usuario (correlación 0,78).</p>
  <div class="take">Descartados: perilla para todos (−18% a quienes tienen gustos poco conocidos), perilla por usuario (+0,0001) y un selector en pantalla. <b>Una sola lista, «Automático».</b></div>
</div></div>""")

# 8. Modelo personal
slide("Decisión 6 · el modelo · punto 2", "Para la parte personal, EASE: acierta igual o más, en segundos",
      f"""<div class="cols c55">
<div>{barras([
    ("EASE · 3 segundos", [.1916, .1691], True),
    ("ALS 256 ejes · 7 minutos", [.1904, .1679], False),
    ("SVD de la clase · 1 segundo", [.1779, .1556], False),
], .14, .20, ancho=600, alto_fila=78, ancho_etiqueta=230, series=[AZUL, NARANJA], ref=.1500, ref_txt="rival 2022")}
{leyenda((AZUL, "2022"), (NARANJA, "2021"))}
<div class="nota">NDCG@10 de la lista completa (estrenos + modelo)</div></div>
<div>
  <p><b>EASE</b>: para cada película aprende cuánto sube a cada otra, a partir de a quiénes les gustaron las dos. Tiene <b>un solo ajuste</b> y una fórmula cerrada.</p>
  <p>SVD (el de la clase) queda <b>−0,014</b> abajo en los dos años, aun con su mejor ajuste.</p>
  <p>ALS empata, pero con 3 ajustes y punto de partida al azar. Con 512 ejes llega a <b>0,1916</b>, igual que EASE… en <b>56 minutos</b> contra 3 segundos.</p>
  <div class="take">Ante un empate, gana lo más simple.</div>
</div></div>""")

# 9. La lista
slide("Decisión 6 · la idea que hizo la diferencia", "De 1 a 4 lugares para estrenos, según cuánto le gustan los estrenos a cada uno",
      f"""<div class="cols c55">
<div>
  <div class="slots">{''.join(f'<i class="{"e" if k < 3 else "p"}">{k + 1}</i>' for k in range(10))}</div>
  <div class="leyenda" style="margin:6px 0 20px"><span><i style="background:{NARANJA}"></i>Estreno (hasta 2 años): EASE × popularidad²</span><span><i style="background:{AZUL}"></i>EASE solo</span></div>
  {barras([
    ("EASE solo", [.1462], False),
    ("EASE × popularidad²", [.1747], False),
    ("5 populares ahora + 5 EASE", [.1850], False),
    ("1 estreno para todos + 9 EASE", [.1890], False),
    ("1 a 4 estrenos según el historial", [.1916], True),
], .12, .20, ancho=600, alto_fila=44, ancho_etiqueta=270, ref=.1500, ref_txt="rival", series=[[GRIS, GRIS, GRIS, GRIS, AZUL]])}
  <div class="nota">NDCG@10, validación 2022</div>
</div>
<div>
  <p><b>La regla:</b> si 3 de sus últimos 20 gustos eran estrenos, recibe 3 lugares de estreno. Mínimo 1, máximo 4. El resto, EASE.</p>
  <p>Junta las dos cosas: EASE sabe <b>qué va con sus gustos</b>; los lugares de estreno saben <b>qué es actual</b>.</p>
  <p>Frente al rival: <b>+0,042</b> en 2022 y <b>+0,049</b> en 2021.</p>
  <div class="take naranja"><b>Una corrección en el camino:</b> los primeros «populares ahora» no eran estrenos: incluían Matrix y Sueños de libertad. Con estrenos de verdad, personalizar la cantidad sí suma.</div>
</div></div>""")

# 10. Lo que no sumó
slide("Decisión 6 · lo que se probó y se descartó", "Más complejidad no siempre suma: todo esto empató con EASE solo",
      f"""<div class="cols c55">
<div>{bosque([
    ("+ ALS mitad y mitad (2022)", .0011, .0002, .0020),
    ("+ ALS mitad y mitad (2021)", .0006, -.0003, .0014),
    ("+ sinopsis TF-IDF (2022)", .0009, .0003, .0015),
    ("+ sinopsis TF-IDF (2021)", -.0001, -.0007, .0005),
    ("+ embedding grande (2022)", .0001, -.0006, .0010),
    ("+ embedding grande (2021)", -.0004, -.0011, .0003),
    ("+ notas bajas en contra (2022)", .0001, -.0006, .0008),
    ("+ notas bajas en contra (2021)", -.0002, -.0009, .0005),
], -.0015, .0025, [-.001, 0, .001, .002], ancho=620, alto_fila=46, ancho_etiqueta=260)}
<div class="nota">Diferencia de NDCG@10 de la lista frente a EASE solo, IC 95%. Azul: el intervalo no toca el 0.</div></div>
<div>
  <p><b>Regla fijada antes de mirar:</b> si la mejora no es clara en los dos años, queda lo simple.</p>
  <p>Las dos mejoras «claras» son de 2022, el año en que se eligió el peso, y <b>desaparecen en 2021</b>.</p>
  <p>Las sinopsis solas aciertan muy poco (0,007 a 0,014 contra 0,146): saber <b>de qué trata</b> una película dice mucho menos que saber <b>a quién más le gustó</b>.</p>
  <div class="take">Lo único que entró: que EASE aprenda de <b>todos los usuarios</b> (193 mil, no 50 mil). Mismo acierto y <b>+5 puntos de cobertura</b>.</div>
</div></div>""")

# 11. Frío títulos
slide("Decisión 7 · arranque en frío · películas nuevas · punto 4", "Un estreno sin señal de popularidad espera: el contenido no alcanza",
      f"""<div class="cols c55">
<div>{barras([
    ("Con todas sus notas (referencia)", [.1916, .1691], False),
    ("Sin notas: no mostrar estrenos", [.1401, .1492], True),
    ("Sin notas: por géneros", [.1432, .1195], False),
    ("Sin notas: por sinopsis TF-IDF", [.1322, .1246], False),
    ("Sin notas: por embedding grande", [.1608, .1125], False),
    ("Sin notas: al azar", [.1102, .1126], False),
    ("Con 30 días de notas", [.1385, .1298], False),
], .10, .20, ancho=620, alto_fila=50, ancho_etiqueta=270, series=[AZUL, NARANJA])}
{leyenda((AZUL, "2022"), (NARANJA, "2021"))}
<div class="nota">NDCG@10 de la lista, borrando las notas de los estrenos</div></div>
<div>
  <p>El contenido elige <b>mejor que el azar</b>, pero en 2021 <b>todas</b> las formas aciertan menos que dejarle el lugar a EASE. El embedding grande gana en 2022 y empata con el azar en 2021.</p>
  <p>Ni un mes de notas alcanza: lo que vale es saber qué es <b>popular ahora</b>.</p>
  <div class="take"><b>Decidido:</b> un estreno entra en los lugares de estreno cuando tiene señal: <b>Top 10 de Argentina</b>, vistas en la plataforma o notas. Mientras, el lugar es de EASE.</div>
  <p class="muted">Lo que se pierde: no ayudamos a descubrir un estreno chico.</p>
</div></div>""")

# 12. Tinder
slide("Decisión 7 · arranque en frío · usuarios · punto 4", "Un «Tinder» de 5 tarjetas que se pueden saltear",
      f"""<div class="cols c45">
<div class="tinder">
  <div class="tarjeta"><div class="poster">Inception<small>2010</small></div>
  <div class="botones"><b class="b1">Me encanta <small>×2</small></b><b class="b2">Me gusta</b><b class="b3">No me gusta <small>sale</small></b><b class="b4">No la vi / no me acuerdo</b></div>
  <div class="saltear">Saltear →</div></div>
</div>
<div>
  <h4>Quien ya tiene historial, sin notas</h4>
  <p>5 películas que ya vio, las que <b>más sostienen su lista</b>, elegidas de a una. <b>+0,0038</b> (2022) y <b>+0,0048</b> (2021): lo mismo que antes costaba 40 tarjetas al azar.</p>
  <p class="muted">Hallazgo: preguntar por las más «dudosas» encuentra casi 4 «no me gusta» de 5… y no mejora nada. Importa que la película <b>pese en la lista</b>.</p>
  <h4>Usuario totalmente nuevo</h4>
  <p>5 fijas, elegidas con usuarios del pasado: <i>Inception, The Dark Knight, The Matrix, Fight Club, Interstellar</i>. <b>+0,009</b> y <b>+0,010</b> frente a no mostrar nada. Un árbol adaptativo no les gana.</p>
  <div class="take">Quien saltea recibe la lista sin tarjetas, que <b>ya le gana al rival</b>.</div>
</div></div>""")

# 13. Tabla final
slide("Tabla final · punto 3 · validación", "La lista elegida le gana al rival en todas las métricas y en los dos años", f"""
<table class="t grande">
<tr><th>Todas las películas · 2022</th><th>Precision@10</th><th>Recall@10</th><th>NDCG@10 [IC 95%]</th><th>Frente al rival</th><th>Cobertura</th><th>Novedad</th><th class="sep">NDCG@10 2021</th></tr>
<tr><td>Popularidad histórica (la clase)</td><td>0,045</td><td>0,038</td><td>0,0594 [0,056; 0,063]</td><td class="neg">−0,091</td><td>7,6%</td><td>1,61</td><td class="sep">0,0610</td></tr>
<tr class="rival"><td>Rival: populares de los últimos 90 días</td><td>0,085</td><td>0,118</td><td>0,1501 [0,144; 0,157]</td><td>—</td><td>6,8%</td><td>2,85</td><td class="sep">0,1197</td></tr>
<tr><td>SVD de la clase</td><td>0,091</td><td>0,085</td><td>0,1189 [0,114; 0,124]</td><td class="neg">−0,031</td><td>23,2%</td><td>2,82</td><td class="sep">0,1276</td></tr>
<tr><td>EASE solo</td><td>0,108</td><td>0,109</td><td>0,1454 [0,140; 0,151]</td><td>−0,005 (empata)</td><td>42,6%</td><td>3,15</td><td class="sep">0,1550</td></tr>
<tr class="elegida"><td>Lista elegida: estrenos según historial + EASE</td><td>0,122</td><td>0,156</td><td>0,1914 [0,186; 0,198]</td><td class="pos">+0,041 [+0,037; +0,046]</td><td>39,3%</td><td>3,53</td><td class="sep">0,1701 <small>(+0,050)</small></td></tr>
</table>
<div class="cols tres" style="margin-top:28px">
  <div class="dato"><b>+28%</b> de NDCG@10 en 2022 y <b>+42%</b> en 2021 frente al rival</div>
  <div class="dato"><b>1.570</b> películas distintas recomendadas, contra <b>270</b> de lo popular</div>
  <div class="dato">Frente al SVD de la clase: <b>+0,07</b> en 2022 y <b>+0,04</b> en 2021 (punto 2)</div>
</div>
<div class="nota">5.102 usuarios evaluados en 2022 y 5.483 en 2021; EASE aprende de unos 190 mil. Novedad: −log2 de la parte de usuarios que vio cada película recomendada.</div>""")

# 14. 2023
slide("Prueba final con 2023 · una sola vez", "Se confirma: +0,048 sobre el rival, sin tocar nada después de verlo",
      f"""<div class="cols c55">
<div>{bosque([
    ("2021 · repetición", .0504, .0461, .0549),
    ("2022 · donde se eligió", .0413, .0371, .0456),
    ("2023 · prueba final", .0481, .0434, .0533),
], 0, .06, [0, .02, .04, .06], ancho=600, alto_fila=70, ancho_etiqueta=220, d=3)}
<div class="nota">Diferencia de NDCG@10 de la lista frente al rival, IC 95%</div>
<p style="margin-top:22px">El NDCG@10 casi no baja de 2022 a 2023 (0,1914 → <b>0,1889</b>): lo elegido mirando 2022 <b>no quedó acomodado</b> a ese año.</p></div>
<div>
  <table class="t">
    <tr><th>2023 · 4.567 usuarios</th><th>Rival</th><th>Lista</th></tr>
    <tr><td>NDCG@10</td><td>0,1408</td><td><b>0,1889</b></td></tr>
    <tr><td>Precision@10</td><td>0,084</td><td><b>0,121</b></td></tr>
    <tr><td>Recall@10</td><td>0,124</td><td><b>0,165</b></td></tr>
    <tr><td>Cobertura</td><td>7,3%</td><td><b>39,0%</b></td></tr>
    <tr><td>Novedad</td><td>3,24</td><td><b>3,66</b></td></tr>
  </table>
  <div class="take" style="margin-top:22px"><b>+34%</b> de NDCG@10. Acierta más <b>y</b> recomienda menos obvio.</div>
</div></div>""")

# 15. Lo que no se confirmó
slide("Prueba final con 2023 · lo que no salió", "En el catálogo argentino de 2023, los lugares de estreno restaron",
      f"""<div class="cols c55">
<div>{barras([
    ("Rival", [.2515], False),
    ("Lista elegida", [.2848], True),
    ("EASE solo", [.3280], True),
], .20, .35, ancho=600, alto_fila=64, ancho_etiqueta=170, series=[[GRIS, AZUL, VERDE]])}
<div class="nota">NDCG@10, solo el catálogo de Netflix Argentina, 2023 (267 películas, 2.137 usuarios)</div>
<table class="t chico" style="margin-top:18px"><tr><th>Estrenos candidatos en el catálogo</th><th>2021</th><th>2022</th><th>2023</th></tr><tr><td>Cantidad</td><td>15</td><td>15</td><td class="neg"><b>5</b></td></tr></table>
</div>
<div>
  <p>La lista le gana al rival (+0,033), pero <b>EASE solo acierta más</b>. En 2021 y 2022 pasaba lo contrario.</p>
  <p><b>Causa probable</b>, visible sin mirar las notas: con 1 a 4 lugares y solo 5 candidatos, casi todos reciben los mismos estrenos, les vayan o no.</p>
  <div class="take naranja"><b>No se cambia nada:</b> ajustar ahora haría que 2023 deje de ser una prueba limpia. Queda como mejora a probar con datos nuevos: <b>no dar más lugares de estreno que estrenos con señal</b>.</div>
  <p class="muted">En Netflix el problema debería ser menor: el Top 10 trae estrenos todas las semanas. No está medido.</p>
</div></div>""")

# 16. Cómo se ve
slide("Cómo se ve para una persona", "Recomendaciones con sentido, y más aciertos para casi un tercio de los usuarios", f"""
<div class="cols tres">
  <div class="sim"><h4>Si te gustó <i>Toy Story</i></h4><ol><li>Toy Story 2</li><li>Toy Story 3</li><li>Aladdin</li><li>The Lion King</li><li>Monsters, Inc.</li></ol></div>
  <div class="sim"><h4>Si te gustó <i>The Matrix</i></h4><ol><li>Fight Club</li><li>Inception</li><li>The Shawshank Redemption</li><li>Terminator 2</li><li>Saving Private Ryan</li></ol></div>
  <div class="sim"><h4>Si te gustó <i>The Notebook</i></h4><ol><li>Titanic</li><li>Love Actually</li><li>Pride &amp; Prejudice</li><li>The Blind Side</li><li>Mean Girls</li></ol></div>
</div>
<p class="nota" style="margin:6px 0 26px">Las películas que EASE más sube a partir de una que te gustó. Nadie le dijo los géneros: lo aprende de quién calificó qué.</p>
<h4>Aciertos por usuario frente al rival, 2022</h4>
<div class="apilada"><i style="width:29%;background:{AZUL}">Gana · 29%</i><i style="width:61%;background:{GRIS}">Empata · 61%</i><i style="width:10%;background:{NARANJA}">Pierde · 10%</i></div>
<p class="muted" style="margin-top:12px">Empatar suele ser 0 contra 0: muchos usuarios califican pocas películas por año.</p>""")

# 17. A/B
slide("Decisión 8 · A/B test · punto 5", "Dos grupos, 28 días, 60 mil cuentas por grupo", f"""
<div class="cols c45">
<div>
  <div class="grupos">
    <div class="gA"><small>Grupo A · control</small><b>Lo más popular<br>de 90 días</b></div>
    <div class="gB"><small>Grupo B · prueba</small><b>Nuestra lista<br>+ Tinder de 5</b></div>
  </div>
  <p class="muted" style="margin-top:12px">Sorteo <b>por cuenta</b>, no por perfil: comparten el televisor y se cancela por cuenta.</p>
  <h4>Métrica principal</h4>
  <p>Películas de la fila que <b>termina de ver</b> sin marcar «no me gusta». Es lo más parecido a «nota de 4 o más».</p>
  <h4>Guardrails: no pueden empeorar</h4>
  <ul><li>Horas totales vistas (películas y series)</li><li>Cancelaciones</li><li>Cuentas que cierran la app sin ver nada</li><li>«No me gusta» sobre lo recomendado</li></ul>
</div>
<div>
  <table class="t">
    <tr><th>Cuentas por grupo, 28 días</th><th>2022</th><th>2021</th></tr>
    <tr><td>Para ver +5%</td><td>58 mil</td><td>80 mil</td></tr>
    <tr class="elegida"><td>Para ver +10% (elegido)</td><td>14 mil</td><td>20 mil</td></tr>
    <tr><td>Para ver +25%</td><td>2,3 mil</td><td>3,2 mil</td></tr>
  </table>
  <p style="margin-top:16px">Sin conexión la mejora es de +47%, pero en el producto suele ser menor: se diseña para <b>+10%</b>. 20 mil, ×3 de margen porque en Netflix se ven menos películas que en MovieLens = <b>60 mil</b>, cerca del 1% de las cuentas.</p>
  <div class="take"><b>Regla:</b> se lanza si la métrica principal mejora con claridad y ningún guardrail empeora. Se analiza <b>una sola vez, al día 28</b>; el tamaño se revisa en la semana 1 sin mirar quién gana.</div>
</div></div>""")

# 18. Limitaciones
slide("Limitaciones · punto 6", "Lo que estos datos no pueden decir", f"""
<div class="cols cuatro">
  <div class="lim"><h4>Datos</h4><ul>
    <li>Los usuarios de MovieLens son cinéfilos (unas 400 notas cada uno), no el público de Netflix.</li>
    <li>«Le gustó» es una nota, no una reproducción.</li>
    <li>MovieLens termina en oct. 2023: la mitad del catálogo no tiene notas.</li>
    <li>Solo películas: sin series.</li></ul></div>
  <div class="lim"><h4>Evaluación</h4><ul>
    <li>Los ajustes se eligieron mirando 2022: puede ser algo optimista. Por eso 2021 y 2023.</li>
    <li>En el catálogo argentino la evidencia es más débil: hay pocos estrenos para elegir.</li>
    <li>El catálogo es de 2026 aplicado a años anteriores.</li></ul></div>
  <div class="lim"><h4>Arranque en frío</h4><ul>
    <li>Los estrenos chicos no reciben ayuda: lo popular se vuelve más popular.</li>
    <li>Que el Top 10 reemplace a la popularidad de 90 días es una suposición sin probar.</li>
    <li>El Tinder se simuló con notas viejas.</li></ul></div>
  <div class="lim"><h4>A/B test</h4><ul>
    <li>El tamaño sale de una aproximación; el margen ×3 es un supuesto.</li>
    <li>Las cuentas en Argentina son una estimación de prensa.</li>
    <li>28 días no muestran el largo plazo.</li>
    <li>Con dos grupos no se separa el aporte del Tinder.</li></ul></div>
</div>
<div class="take" style="margin-top:26px">La suposición más grande, <b>que lo aprendido en MovieLens vale para Netflix Argentina</b>, es justamente lo que pone a prueba el A/B test.</div>""")

# 19. Resumen de decisiones
slide("Resumen", "Ocho decisiones, cada una con su evidencia y lo que se descartó", f"""
<table class="t resumen">
<tr><th>#</th><th>Decisión</th><th>Elegido</th><th>Descartado</th><th>Por qué</th></tr>
<tr><td>1</td><td>Para quién</td><td>Usuario con historial</td><td>Foco en usuario nuevo o en un autor</td><td>Más para personalizar y miles de casos</td></tr>
<tr><td>2</td><td>Qué es «le gustó»</td><td>Notas de 4 o más</td><td>Todo lo visto; notas bajas en contra</td><td>+0,026; lo otro no suma</td></tr>
<tr><td>3</td><td>Acierto o descubrimiento</td><td>Una lista, «Automático»</td><td>Perilla, perilla por usuario, selector</td><td>Cuestan acierto; EASE ya se adapta</td></tr>
<tr><td>4</td><td>Cómo se mide</td><td>Misma fecha de corte; 2022, 2021 y 2023 una vez</td><td>Últimas 5 notas, al azar</td><td>Es el futuro de verdad y permite «popular ahora»</td></tr>
<tr><td>5</td><td>Rival</td><td>Populares de 90 días</td><td>Histórica, último año</td><td>Contra rivales débiles todo parece bueno</td></tr>
<tr><td>6</td><td>Modelo</td><td>1 a 4 estrenos + EASE (todos los usuarios)</td><td>SVD, ALS, combinaciones, sinopsis</td><td>+0,041 / +0,050; lo demás empata</td></tr>
<tr><td>7</td><td>Arranque en frío</td><td>Estrenos esperan señal; Tinder de 5</td><td>Elegir por contenido; 10 tarjetas; árbol</td><td>El contenido no le gana a EASE</td></tr>
<tr><td>8</td><td>A/B test</td><td>2 grupos, 28 días, 60 mil cuentas, +10%</td><td>Tercer grupo sin Tinder; +5% o +25%</td><td>Tamaño razonable y efecto realista</td></tr>
</table>""")

# 20. Cierre
slide("Cierre", "Tres ideas para llevarse", f"""
<div class="cols tres ideas">
  <div><b>1</b><h4>Un rival honesto</h4><p>Con la popularidad de la clase, cualquier modelo gana. Con la de 90 días, nuestro modelo solo empataba: eso obligó a buscar la mejora real.</p></div>
  <div><b>2</b><h4>Personal + actual</h4><p>EASE sabe qué va con tus gustos; los lugares de estreno saben qué es actual. Juntos: <b>+34%</b> en una prueba que se usó una sola vez.</p></div>
  <div><b>3</b><h4>Simple cuando empata</h4><p>ALS, sinopsis, embeddings, notas bajas y combinaciones no sumaron de forma repetible. Queda lo que se puede explicar.</p></div>
</div>
<div class="take" style="margin-top:34px"><b>Lo que sigue:</b> el A/B test en Netflix Argentina; no dar más lugares de estreno que estrenos con señal; usar el Top 10 como señal de «popular ahora»; y algún día, series.</div>""")


# ---------------------------------------------------------------- HTML

CSS = f"""
@page {{ size: 1280px 720px; margin: 0 }}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact }}
html, body {{ margin: 0; background: #ddd }}
body {{ font-family: "Segoe UI", system-ui, sans-serif; color: {TINTA} }}
.slide {{ width: 1280px; height: 720px; padding: 46px 70px 50px; position: relative; overflow: hidden;
  background: #fbfaf7; page-break-after: always; break-after: page; margin: 0 auto }}
@media screen {{ .slide {{ margin: 20px auto; box-shadow: 0 2px 12px #0002 }} }}
.kicker {{ font-size: 14px; letter-spacing: .09em; text-transform: uppercase; color: {AZUL}; font-weight: 700 }}
h2 {{ font-size: 34px; margin: 6px 0 24px; font-weight: 650; line-height: 1.15; letter-spacing: -.01em }}
h3 {{ margin: 0 0 6px; font-size: 22px }}
h4 {{ margin: 14px 0 6px; font-size: 19px; font-weight: 650 }}
p {{ font-size: 18px; line-height: 1.45; margin: 0 0 12px }}
ul {{ margin: 4px 0 0; padding-left: 20px }} li {{ font-size: 17px; line-height: 1.4; margin-bottom: 6px }}
.muted {{ color: {SUAVE} }}
.nota {{ font-size: 13px; color: {SUAVE}; margin-top: 4px }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 44px; align-items: start }}
.c55 {{ grid-template-columns: 620px 1fr }} .c45 {{ grid-template-columns: 460px 1fr }}
.tres {{ grid-template-columns: 1fr 1fr 1fr; gap: 30px }} .cuatro {{ grid-template-columns: repeat(4, 1fr); gap: 24px }}
.take {{ border-left: 5px solid {AZUL}; background: #eaf2fd; padding: 12px 18px; font-size: 18px; line-height: 1.45; border-radius: 0 6px 6px 0; margin: 10px 0 12px }}
.take.naranja {{ border-color: {NARANJA}; background: #fdf0e8 }}
.foot {{ position: absolute; bottom: 18px; left: 70px; right: 70px; font-size: 12px; color: #9aa0ab; display: flex; justify-content: space-between }}
svg.g {{ font-family: "Segoe UI", system-ui, sans-serif; display: block }}
.leyenda {{ display: flex; gap: 20px; font-size: 14px; color: {SUAVE}; margin-top: 4px; flex-wrap: wrap }}
.leyenda i {{ display: inline-block; width: 14px; height: 14px; border-radius: 3px; margin-right: 6px; vertical-align: -2px }}
table.t {{ border-collapse: collapse; width: 100%; font-size: 16px }}
.t th {{ text-align: left; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: {SUAVE}; border-bottom: 2px solid {TINTA}; padding: 7px 10px }}
.t td {{ padding: 8px 10px; border-bottom: 1px solid #e3e5ea; vertical-align: top }}
.t.chico td {{ font-size: 15px; padding: 6px 10px }}
.t.grande td {{ font-size: 15px; padding: 11px 8px; white-space: nowrap }} .t.grande th {{ padding: 7px 8px }}
.t.grande td:first-child {{ white-space: normal }}
.t tr.elegida td {{ background: #eaf2fd; font-weight: 650 }}
.t tr.rival td {{ background: #f1f2f4 }}
.t .pos {{ color: {AZUL}; font-weight: 700 }} .t .neg {{ color: {NARANJA} }}
.t .sep {{ border-left: 2px solid #d5d8de }}
.t.resumen td {{ font-size: 15px; padding: 9px 10px }} .t.resumen td:nth-child(3) {{ font-weight: 650 }}
/* portada */
.tapa {{ background: linear-gradient(135deg, #0f1a2e 0%, #17305a 100%); color: white }}
.tapa .foot {{ color: #8ea0c0 }}
.portada {{ padding-top: 34px }}
.portada .sobre {{ font-size: 15px; letter-spacing: .08em; text-transform: uppercase; color: #8fb6f2 }}
.portada h1 {{ font-size: 58px; line-height: 1.06; margin: 22px 0 40px; font-weight: 700; letter-spacing: -.02em }}
.portada h1 span {{ color: #8fb6f2; font-weight: 600 }}
.portada .gran {{ display: flex; gap: 70px }}
.portada .gran b {{ display: block; font-size: 50px; color: white }} .portada .gran em {{ font-size: 28px; font-style: normal; color: #8fb6f2 }}
.portada .gran small {{ font-size: 16px; color: #c3d2ea; line-height: 1.4 }}
.portada .fecha {{ position: absolute; bottom: 50px; right: 70px; color: #8ea0c0; font-size: 15px }}
/* fuentes */
.fuentes {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px }}
.fuentes div {{ background: white; border: 1px solid #e3e5ea; border-top: 5px solid {AZUL}; border-radius: 8px; padding: 16px 18px }}
.fuentes b {{ display: block; font-size: 19px }} .fuentes span {{ display: block; font-size: 14px; color: {SUAVE}; margin: 4px 0 10px }}
.fuentes em {{ font-style: normal; font-size: 15px; color: {AZUL}; font-weight: 650 }}
/* línea de tiempo */
.linea .fila {{ display: grid; grid-template-columns: 140px 1fr 230px; align-items: center; gap: 16px; margin-bottom: 12px }}
.linea .et {{ font-weight: 650; font-size: 17px }} .linea .uso {{ font-size: 16px; color: {SUAVE} }}
.linea .barra {{ display: flex; height: 38px }}
.linea .barra i {{ font-style: normal; color: white; font-size: 14px; display: flex; align-items: center; padding-left: 12px; white-space: nowrap }}
.linea .tr {{ background: #9fb7d9; border-radius: 6px 0 0 6px }} .linea .pr {{ background: {AZUL}; border-radius: 0 6px 6px 0 }}
.linea .pr.fin {{ background: {NARANJA} }}
/* lista */
.slots {{ display: flex; gap: 6px }}
.slots i {{ flex: 1; height: 62px; border-radius: 6px; display: flex; align-items: center; justify-content: center; color: white; font-weight: 700; font-style: normal; font-size: 18px }}
.slots .e {{ background: {NARANJA} }} .slots .p {{ background: {AZUL} }}
/* tinder */
.tinder {{ display: flex; justify-content: center; padding-top: 4px }}
.tarjeta {{ width: 340px; background: white; border-radius: 18px; box-shadow: 0 8px 28px #0002; padding: 16px }}
.poster {{ height: 250px; border-radius: 12px; background: linear-gradient(160deg, #23395e, #0e1626 70%); color: white; display: flex; flex-direction: column; justify-content: flex-end; padding: 18px; font-size: 30px; font-weight: 700 }}
.poster small {{ font-size: 16px; font-weight: 400; color: #b9c6dd }}
.botones {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 14px }}
.botones b {{ border-radius: 10px; padding: 10px 8px; text-align: center; font-size: 15px; color: white }}
.botones small {{ font-weight: 400; opacity: .85 }}
.b1 {{ background: {VERDE} }} .b2 {{ background: #5fbf95 }} .b3 {{ background: {NARANJA} }} .b4 {{ background: {GRIS} }}
.saltear {{ text-align: right; margin-top: 10px; font-size: 14px; color: {SUAVE} }}
/* datos sueltos */
.dato {{ background: white; border: 1px solid #e3e5ea; border-radius: 8px; padding: 14px 18px; font-size: 17px; line-height: 1.4 }}
.dato b {{ color: {AZUL}; font-size: 22px }}
.sim {{ background: white; border: 1px solid #e3e5ea; border-radius: 8px; padding: 6px 20px 10px }}
.sim ol {{ margin: 4px 0 0; padding-left: 22px }} .sim li {{ font-size: 16px; margin-bottom: 3px }}
.apilada {{ display: flex; height: 52px; border-radius: 8px; overflow: hidden }}
.apilada i {{ display: flex; align-items: center; justify-content: center; color: white; font-style: normal; font-weight: 650; font-size: 17px }}
.grupos {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px }}
.grupos div {{ border-radius: 10px; padding: 14px 16px; color: white }}
.grupos small {{ display: block; font-size: 13px; opacity: .85; margin-bottom: 4px }} .grupos b {{ font-size: 19px; line-height: 1.25 }}
.gA {{ background: #8b929e }} .gB {{ background: {AZUL} }}
.lim {{ background: white; border: 1px solid #e3e5ea; border-top: 5px solid {NARANJA}; border-radius: 8px; padding: 6px 16px 10px }}
.lim li {{ font-size: 15px }}
.ideas div {{ background: white; border: 1px solid #e3e5ea; border-radius: 10px; padding: 20px 22px }}
.ideas div > b {{ display: inline-flex; width: 40px; height: 40px; border-radius: 50%; background: {AZUL}; color: white; align-items: center; justify-content: center; font-size: 20px }}
"""


def html():
    total = len(S)
    partes = []
    for i, (kick, tit, cuerpo, clase) in enumerate(S, 1):
        cab = ""
        if tit:
            cab = f'<div class="kicker">{escape(kick)}</div><h2>{escape(tit)}</h2>'
        partes.append(
            f'<section class="slide {clase}">{cab}{cuerpo}'
            f'<div class="foot"><span>Recomendador de películas · Netflix Argentina · TRP2, Universidad Austral</span>'
            f'<span>{i} / {total}</span></div></section>')
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
            f'<title>Recomendador de películas para Netflix Argentina</title>'
            f'<style>{CSS}</style></head><body>{"".join(partes)}</body></html>')


if __name__ == "__main__":
    (AQUI / "presentacion.html").write_text(html(), encoding="utf-8")
    print(f"{len(S)} diapositivas -> {AQUI / 'presentacion.html'}")
