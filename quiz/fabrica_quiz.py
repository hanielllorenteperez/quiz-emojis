# -*- coding: utf-8 -*-
"""Fábrica de «Emoji Quiz» — gratis, sin IAs de pago.

  python quiz/fabrica_quiz.py comprobar      -> revisa las listas
  python quiz/fabrica_quiz.py preparar 2     -> deja 2 recetas nuevas en quiz/hoy/*.json
Alterna «película», «país» y «serie». Lo ya usado se apunta en quiz/estado-bot.json (lo hace subir_quiz.py).
"""
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ESTADO = AQUI / "estado-bot.json"
HOY = AQUI / "hoy"
TEMAS = {"película": "peliculas.txt", "país": "paises.txt", "serie": "series.txt"}
# varias pistas por turno (13/12): la misma música en todos los vídeos cuenta como contenido repetitivo
# (archivo, nombre para el crédito, volumen para que suenen igual)
MUSICAS = [
    ("monkeys-spinning-monkeys.mp3", "Monkeys Spinning Monkeys", 1.0),
    ("gracia--mischief-maker.mp3", "Mischief Maker", 0.5),
    ("sneaky-snitch.mp3", "Sneaky Snitch", 0.88),
    ("investigations.mp3", "Investigations", 1.14),
]
DATOS = dict(l.strip().split("|", 1) for l in (AQUI / "datos.txt").read_text(encoding="utf-8").splitlines()
             if "|" in l and not l.startswith("#"))
DIFICULTADES = [1, 1, 2, 3, 4, 5]
PREGUNTAS = [["Esta es fácil."], ["¿Y esta?", "Otra sencilla."], ["Nivel medio.", "¿Y esta otra?"],
             ["Ahora se pone difícil.", "Piénsalo bien."], ["Solo para expertos.", "¿Te la sabes?"], ["¡La imposible!"]]


def cargar(tema):
    cosas = []
    for linea in (AQUI / TEMAS[tema]).read_text(encoding="utf-8").splitlines():
        if linea.strip() and not linea.startswith("#"):
            e, r, d = (x.strip() for x in linea.split("|"))
            cosas.append({"emojis": e.split(), "nombre": r, "dif": int(d)})
    return cosas


def leer_estado():
    if ESTADO.exists():
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    return {"ciclo": 1, "usadas": [], "shorts": []}


def guardar_estado(e):
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def elegir(cosas, usadas, tema, rnd, difs=None):
    elegidos = []
    for dif in (difs or DIFICULTADES):
        pool = [c for c in cosas if c["dif"] == dif and c not in elegidos]
        libres = [c for c in pool if f"{tema}:{c['nombre']}" not in usadas]
        if not libres:  # nivel gastado: otra vuelta
            usadas.difference_update(f"{tema}:{c['nombre']}" for c in pool)
            libres = pool
        c = rnd.choice(libres)
        elegidos.append(c)
        usadas.add(f"{tema}:{c['nombre']}")
    return elegidos


def sin_repetir(opciones, previos, rnd):
    """Un título que no se haya usado en los últimos 60 Shorts (ni en esta tanda)."""
    libres = [t for t in opciones if t not in previos]
    t = rnd.choice(libres or opciones)
    previos.add(t)
    return t


def receta(tema, elegidos, cosas, rnd, previos, n):
    rondas = []
    for i, c in enumerate(elegidos):
        falsas = rnd.sample([x["nombre"] for x in cosas if x["nombre"] != c["nombre"] and abs(x["dif"] - c["dif"]) <= 1], 2)
        ops = falsas + [c["nombre"]]
        rnd.shuffle(ops)
        rondas.append({"emojis": c["emojis"], "opciones": ops, "correcta": ops.index(c["nombre"]), "pais": c["nombre"], "dato": DATOS.get(c["nombre"], ""),
                       "pregunta": rnd.choice(PREGUNTAS[[0, 1, 2, 5][i] if len(elegidos) == 4 else i]), "respuesta": f"¡{c['nombre']}!"})
    art = {"película": "la película", "país": "el país", "serie": "la serie"}[tema]
    plural = {"película": "películas", "país": "países", "serie": "series"}[tema]
    escondidas = {"película": "escondidas", "país": "escondidos", "serie": "escondidas"}[tema]
    formato = "abierto" if n % 3 == 2 else "opciones"   # 1 de cada 3 sin opciones A/B/C
    intro = rnd.choice([f"¡Adivina {art} solo con emojis! ¿Llegas a la seis?",
                        f"Seis retos de emojis. ¿Adivinas {art}?",
                        f"Hay seis {plural} {escondidas} en estos emojis. ¡Vamos!",
                        f"A ver cuánto sabes de {plural}. ¡Tres segundos cada una!" if tema != "país" else "A ver cuánto sabes de países. ¡Tres segundos cada uno!",
                        f"Empieza fácil y termina imposible. ¿Adivinas {art}?",
                        f"Mira los emojis y piensa rápido. ¿Cuál es {art}?",
                        f"Reto de {plural} con emojis. ¡Apunta tus aciertos!"])
    if formato == "abierto":
        intro = rnd.choice([f"Hoy sin opciones. ¿Adivinas {art} solo con emojis?",
                            f"Modo difícil: seis {plural} y ninguna opción. ¡Vamos!"])
    outro = rnd.choice(["¿Cuántas acertaste? ¡Escríbelo en los comentarios y suscríbete!",
                        "¿Cuántas sabías? ¡Cuéntamelo y suscríbete para más!",
                        "¿Cuál te costó más? ¡Te leo en los comentarios!",
                        "Deja tu puntuación abajo y vuelve por el siguiente reto."])
    gancho = rnd.choice(["¿Llegas a la 6?", "¿Cuántas sacas?", "3 segundos cada una", "De fácil a imposible", "¿Puedes con la última?"])
    if formato == "abierto":
        gancho = "¡SIN opciones!"
    icono = {"película": "🎬", "país": "🌍", "serie": "📺"}[tema]
    e = ["".join(c["emojis"]) for c in elegidos]
    e = e + [e[-1]] * (6 - len(e))   # (variante corta: 4 retos)
    titulos = [f"Adivina {art} con emojis {icono} ¿Llegas a la 6?",
               f"{e[3]} ¿Qué {tema} es? 6 retos de emojis",
               f"{e[0]} Empieza fácil… y acaba en {e[5]}",
               f"¿Reconoces {art} en {e[2]}? {icono}",
               f"{e[4]} Esta es de nivel experto {icono}",
               f"{e[5]} ¿Puedes con la última? {icono}",
               f"6 {plural} {escondidas} en emojis {icono}",
               f"{e[1]} Tienes 3 segundos: adivina {art}",
               f"¿Cuánto sabes de {plural}? Pruébalo con emojis {icono}",
               f"{e[2]} + 5 {plural} más para adivinar {icono}",
               f"De {e[0]} a {e[5]}: reto de {plural} {icono}",
               f"Piensa rápido: ¿qué {tema} es {e[3]}?"]
    if formato == "abierto":
        titulos = [f"{e[3]} Sin opciones: ¿qué {tema} es? {icono}",
                   f"Modo difícil {icono}: adivina {art} sin ayuda",
                   f"6 {plural} {escondidas} y ninguna pista {e[4]}",
                   f"¿Te atreves sin opciones? {e[5]} {icono}"]
    titulo = sin_repetir(titulos, previos, rnd) + " #shorts"
    pregunta_abajo = rnd.choice(["¿Cuántas acertaste? 👇 Escríbelo en los comentarios.",
                                 "¿Cuál fue la más difícil? 👇 Cuéntamelo abajo.",
                                 "Deja tu puntuación del 0 al 6 👇"])
    pista = MUSICAS[n % len(MUSICAS)]
    lista = "\n".join(f"{i + 1}. {''.join(c['emojis'])} → {c['nombre']}" for i, c in enumerate(elegidos))
    descripcion = (f"{pregunta_abajo}\n\nRespuestas:\n{lista}\n\n"
                   f"#emojis #quiz #adivina #shorts\n\nMúsica: «{pista[1]}» Kevin MacLeod (incompetech.com), licencia CC BY 4.0.")
    corto = len(elegidos) == 4
    if corto:   # los textos hablan de «6»/«seis» retos: ajustarlos a 4
        ad = lambda x: re.sub(r"\b6\b", "4", x).replace("seis", "cuatro").replace("Seis", "Cuatro")
        titulo, gancho, pregunta_abajo, intro, outro, descripcion = (ad(x) for x in (titulo, gancho, pregunta_abajo, intro, outro, descripcion))
    return {
        "variante": "corto-directo" if corto else "largo-intro", "directo": corto,
        "modo": tema, "tema": tema, "voz": "es-MX-JorgeNeural", "ritmo": "+8%", "musica": pista[0], "vol": pista[2],
        "intro": intro, "outro": outro, "formato": formato, "gancho": gancho, "estilo": n % 3, "rondas": rondas, "claves": [f"{tema}:{c['nombre']}" for c in elegidos],
        "youtube": {"titulo": titulo[:100], "descripcion": descripcion,
                    "etiquetas": ["adivina con emojis", "quiz de emojis", "emojis", "adivina " + art, "quiz", "trivia", "reto"]},
    }


def preparar(cuantos):
    estado = leer_estado()
    usadas = set(estado["usadas"])
    HOY.mkdir(exist_ok=True)
    for viejo in HOY.glob("*.json"):
        viejo.unlink()
    ahora = datetime.now(timezone.utc)
    rnd = random.Random(ahora.timestamp())
    hechos = []
    previos = {s.get('titulo', '').replace(' #shorts', '') for s in estado['shorts'][-60:]}
    for k in range(1, cuantos + 1):
        tema = list(TEMAS)[(len(estado["shorts"]) + k - 1) % len(TEMAS)]
        cosas = cargar(tema)
        n = len(estado['shorts']) + k - 1
        corto = n % 2 == 1   # prueba 21/12: la mitad de los Shorts son «corto-directo» (4 retos, sin presentación) para comparar la retención
        r = receta(tema, elegir(cosas, usadas, tema, rnd, [1, 2, 3, 5] if corto else None), cosas, rnd, previos, n)
        nombre = f"e{ahora:%Y%m%d-%H%M}-{k}"
        (HOY / f"{nombre}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        hechos.append(nombre)
        print(f"  {nombre}: [{tema}] " + ", ".join(x["pais"] for x in r["rondas"]))
    print("LISTA=" + " ".join(hechos))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preparar":
        preparar(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    else:
        for t in TEMAS:
            c = cargar(t)
            print(t, len(c), {d: sum(x["dif"] == d for x in c) for d in range(1, 6)})
