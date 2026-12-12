# -*- coding: utf-8 -*-
"""Fábrica de «Emoji Quiz» — gratis, sin IAs de pago.

  python quiz/fabrica_quiz.py comprobar      -> revisa las listas
  python quiz/fabrica_quiz.py preparar 2     -> deja 2 recetas nuevas en quiz/hoy/*.json
Alterna «película», «país» y «serie». Lo ya usado se apunta en quiz/estado-bot.json (lo hace subir_quiz.py).
"""
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ESTADO = AQUI / "estado-bot.json"
HOY = AQUI / "hoy"
TEMAS = {"película": "peliculas.txt", "país": "paises.txt", "serie": "series.txt"}
MUSICA = ("monkeys-spinning-monkeys.mp3", "Monkeys Spinning Monkeys")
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


def elegir(cosas, usadas, tema, rnd):
    elegidos = []
    for dif in DIFICULTADES:
        pool = [c for c in cosas if c["dif"] == dif and c not in elegidos]
        libres = [c for c in pool if f"{tema}:{c['nombre']}" not in usadas]
        if not libres:  # nivel gastado: otra vuelta
            usadas.difference_update(f"{tema}:{c['nombre']}" for c in pool)
            libres = pool
        c = rnd.choice(libres)
        elegidos.append(c)
        usadas.add(f"{tema}:{c['nombre']}")
    return elegidos


def receta(tema, elegidos, cosas, rnd):
    rondas = []
    for i, c in enumerate(elegidos):
        falsas = rnd.sample([x["nombre"] for x in cosas if x["nombre"] != c["nombre"] and abs(x["dif"] - c["dif"]) <= 1], 2)
        ops = falsas + [c["nombre"]]
        rnd.shuffle(ops)
        rondas.append({"emojis": c["emojis"], "opciones": ops, "correcta": ops.index(c["nombre"]), "pais": c["nombre"],
                       "pregunta": rnd.choice(PREGUNTAS[i]), "respuesta": f"¡{c['nombre']}!"})
    art = {"película": "la película", "país": "el país", "serie": "la serie"}[tema]
    intro = rnd.choice([f"¡Adivina {art} solo con emojis! ¿Llegas a la seis?",
                        f"Seis retos de emojis. ¿Adivinas {art}?",
                        f"Solo el diez por ciento acierta las seis. ¡Adivina {art}!"])
    outro = rnd.choice(["¿Cuántas acertaste? ¡Escríbelo en los comentarios y suscríbete!",
                        "¿Cuántas sabías? ¡Cuéntamelo y suscríbete para más!"])
    icono = {"película": "🎬", "país": "🌍", "serie": "📺"}[tema]
    titulo = rnd.choice([f"Adivina {art} con emojis {icono} ¿Llegas a la 6?",
                         f"{''.join(elegidos[3]['emojis'])} ¿Qué {tema} es? Solo el 10% acierta las 6",
                         f"Quiz de emojis: adivina {art} {icono}"]) + " #shorts"
    lista = "\n".join(f"{i + 1}. {''.join(c['emojis'])} → {c['nombre']}" for i, c in enumerate(elegidos))
    descripcion = (f"¿Cuántas acertaste? 👇 Escríbelo en los comentarios.\n\nRespuestas:\n{lista}\n\n"
                   f"#emojis #quiz #adivina #shorts\n\nMúsica: «{MUSICA[1]}» Kevin MacLeod (incompetech.com), licencia CC BY 4.0.")
    return {
        "modo": tema, "tema": tema, "voz": "es-MX-JorgeNeural", "ritmo": "+8%", "musica": MUSICA[0],
        "intro": intro, "outro": outro, "rondas": rondas, "claves": [f"{tema}:{c['nombre']}" for c in elegidos],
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
    for k in range(1, cuantos + 1):
        tema = list(TEMAS)[(len(estado["shorts"]) + k - 1) % len(TEMAS)]
        cosas = cargar(tema)
        r = receta(tema, elegir(cosas, usadas, tema, rnd), cosas, rnd)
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
