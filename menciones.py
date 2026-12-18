"""Detecta QUÉ juego nombra la voz y CUÁNDO (para sincronizar clips con la locución)."""
import re
import unicodedata

ARTICULOS = {"the", "a", "el", "la", "los", "las"}
NUMEROS_TOP = {"tres": 3, "3": 3, "dos": 2, "2": 2, "uno": 1, "1": 1}


def norm(texto):
    s = unicodedata.normalize("NFD", texto.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)


def tokens(palabras):
    """[(índice_en_palabras, token_normalizado)] sin los vacíos."""
    return [(i, norm(p)) for i, p in enumerate(palabras) if norm(p)]


def claves(juego):
    """Prefijos con los que se reconoce un juego: 'Resident Evil 7' -> [resident, evil, 7] o [resident, evil]."""
    toks = [norm(p) for p in re.split(r"[\s\-:]+", juego) if norm(p)]
    if len(toks) > 1 and toks[0] in ARTICULOS:
        toks = toks[1:]
    es_num = lambda t: t.isdigit() or re.fullmatch(r"[ivx]+", t) is not None
    k3 = toks[:3] if len(toks) >= 3 and es_num(toks[2]) else None
    return [k for k in (k3, toks[:2]) if k]


def buscar_juego(toks, juego, desde=0, hasta=None):
    """Índice de palabra (en la lista original) de la primera mención, o None."""
    hasta = len(toks) if hasta is None else hasta
    for clave in claves(juego):
        for pos in range(len(toks) - len(clave) + 1):
            idx = toks[pos][0]
            if idx < desde or idx >= hasta:
                continue
            if all(toks[pos + j][1] == clave[j] for j in range(len(clave))):
                return idx
    return None


def menciones(palabras, juegos):
    toks = tokens(palabras)
    salida = {}
    for j in juegos:
        idx = buscar_juego(toks, j)
        if idx is not None:
            salida[j] = idx
    return salida


def bloques_top(palabras):
    """[(índice de 'Número', 3|2|1)] para guiones Top 3."""
    toks = tokens(palabras)
    salida = []
    for (i, a), (_, b) in zip(toks, toks[1:]):
        if a == "numero" and b in NUMEROS_TOP:
            salida.append((i, NUMEROS_TOP[b]))
    return salida


def juegos_por_bloque(palabras, juegos):
    """[(índice, número, juego|None)]: el primer juego nombrado dentro de cada 'Número X'."""
    toks = tokens(palabras)
    bloques = bloques_top(palabras)
    salida = []
    for k, (idx, n) in enumerate(bloques):
        fin = bloques[k + 1][0] if k + 1 < len(bloques) else len(palabras)
        hallados = [(buscar_juego(toks, j, idx, fin), j) for j in juegos]
        hallados = [(i, j) for i, j in hallados if i is not None]
        salida.append((idx, n, min(hallados)[1] if hallados else None))
    return salida


def ordenar_por_mencion(juegos, palabras):
    m = menciones(palabras, juegos)
    return sorted(juegos, key=lambda j: (m.get(j, 10**6), juegos.index(j)))
