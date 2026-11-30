# -*- coding: utf-8 -*-
"""Gera o workbook digital do encontro extra de missão e visão · Workshop EI · ONS (30/11/2026).
   python3 build.py            -> site do participante em docs/
   python3 build.py professor  -> arquivo único da versão do professor em professor/
"""
import sys, os, base64, html, json, shutil

RAIZ0 = os.path.dirname(os.path.abspath(__file__))
_c = json.load(open(os.path.join(RAIZ0, "conteudo.json"), encoding="utf-8"))
ENCONTROS, CAMINHO, PREP = _c["encontros"], _c["caminho"], _c.get("preparacao")
_n = os.path.join(RAIZ0, "professor_notas.json")
if os.path.exists(_n):
    _notas = json.load(open(_n, encoding="utf-8"))
    for _e in ENCONTROS + ([PREP] if PREP else []):
        for _b in _e["blocos"]:
            for _i in _b["itens"]:
                _i.update(_notas.get(_i.get("id"), {}))

PROF = len(sys.argv) > 1 and sys.argv[1] == "professor"
REPO = "https://github.com/ginoterentimjr/ons-ei-workbook"
TITULO = "Encontro extra EI"
RAIZ = os.path.dirname(os.path.abspath(__file__))
CSS = open(os.path.join(RAIZ, "src", "estilo.css"), encoding="utf-8").read()
JS = "\n".join(open(os.path.join(RAIZ, "src", f), encoding="utf-8").read() for f in ("app.js", "conta.js", "duvidas.js", "imagem.js", "voz.js"))
PAINEL_JS = open(os.path.join(RAIZ, "src", "painel.js"), encoding="utf-8").read()
API = open(os.path.join(RAIZ, "api.txt"), encoding="utf-8").read().strip() if os.path.exists(os.path.join(RAIZ, "api.txt")) else ""
ICON_DIR = os.path.join(RAIZ, "src", "icons")

def img_url(nome):
    """Endereço da imagem: arquivo no site, embutida na versão do professor."""
    if PROF:
        return "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(RAIZ, "src", "img", nome), "rb").read()).decode()
    return f"img/{nome}"


def icone(nome, cor="#FFFFFF", tam=28, sw=1.8):
    import re as _re
    t = open(os.path.join(ICON_DIR, nome + ".svg"), encoding="utf-8").read()
    t = _re.sub(r"<!--.*?-->", "", t, flags=_re.S)
    t = t.replace('width="24"', f'width="{tam}"', 1).replace('height="24"', f'height="{tam}"', 1)
    return t.replace('stroke="currentColor"', f'stroke="{cor}"').replace('stroke-width="2"', f'stroke-width="{sw}"').replace("\n", "")

IC_BLOCO = {"Abertura e resgate": "door-open", "Propósito e missão": "compass", "Decisão por consentimento": "split",
            "Missão da EI": "feather", "Visão 2028": "sunrise", "Fechamento": "handshake", "Antes do encontro": "sunrise"}
IC_ENC = {1: "door-open", 2: "users", 3: "sunrise"}
FOTO_ENC = {3: "e3.jpg"}
e = html.escape


def voz(k, v):
    """Microfone (a fala vira texto) e, quando houver, o botão que organiza a história nos itens do norte."""
    org = v.get("organizar", True)
    if PROF:
        return ('<p class="dica">Na página do participante, este campo traz o microfone, que transforma a fala em texto'
                + (', e o botão “Organizar no norte”, que propõe os itens do norte com as palavras da pessoa, só nos campos vazios.'
                   if org else '; o relator dita a história comum em voz alta, e o grupo acompanha pelo Zoom.') + '</p>')
    roteiro = "".join(f"<li><b>{e(r)}</b> · {e(ph)}</li>" for _, r, ph in v["norte"])
    intro = v.get("intro", "Fale no presente, como quem já está em 2028. Um roteiro, se ajudar:")
    bt_org = (f'<button type="button" class="btn btn--sec" data-voz-organizar>{icone("list-checks", "#2A211C", 20, 2)} Organizar no norte</button>'
              if org else "")
    return (f'<div class="voz" data-voz="{k}" data-norte="{e(json.dumps(v["norte"], ensure_ascii=False))}">'
            f'<p class="voz__acoes"><button type="button" class="btn" data-voz-gravar>{icone("mic", "#FFFFFF", 20, 2)} Contar falando</button>'
            f'{bt_org}<span class="voz__tempo" data-voz-tempo></span></p>'
            f'<div class="voz__roteiro" data-voz-roteiro hidden><p>{e(intro)}</p><ol>{roteiro}</ol></div>'
            f'<p class="voz__msg" data-voz-msg aria-live="polite"></p>'
            f'<p class="dica">{e(v["aviso"])}</p></div>')


def campo(c):
    """c = dict(k, rotulo, tipo, dica, ...) -> html do campo."""
    k, tipo = c.get("k", ""), c.get("tipo", "area")
    rot = f'<label for="{k}"><b>{e(c["rotulo"])}</b></label>' if c.get("rotulo") else ""
    dica = f'<p class="dica">{e(c["dica"])}</p>' if c.get("dica") else ""
    if tipo == "area":
        corpo = f'<textarea id="{k}" data-k="{k}" rows="{c.get("linhas", 3)}" placeholder="{e(c.get("ph", ""))}"></textarea>'
        if c.get("voz"):
            corpo += voz(k, c["voz"])
    elif tipo == "texto":
        corpo = f'<input type="text" id="{k}" data-k="{k}" placeholder="{e(c.get("ph", ""))}">'
    elif tipo == "escolha":
        ops = "".join(f"<option>{e(o)}</option>" for o in [""] + c["opcoes"])
        corpo = f'<select id="{k}" data-k="{k}">{ops}</select>'
    elif tipo == "espelho":
        vz = c.get("vazio", "Ainda sem registro no Encontro 1.")
        return f'<div class="campo espelho">{rot}{dica}<div class="espelho__v" data-espelho="{c["de"]}" data-vazio="{e(vz)}">{e(vz)}</div></div>'
    elif tipo == "notas":  # cinco dimensões, nota de 1 a 5
        cels = "".join(
            f'<div class="nota"><label for="{k}.{d}"><b>{e(n)}</b></label><select id="{k}.{d}" data-k="{k}.{d}">'
            + "".join(f"<option>{o}</option>" for o in ["", "1", "2", "3", "4", "5"]) + "</select></div>"
            for d, n in c["dims"])
        corpo = f'<div class="notas">{cels}</div>'
    elif tipo == "lacunas":  # frases com lacuna e banco de números
        linhas = "".join(
            f'<li><input class="lacuna" type="text" inputmode="numeric" data-k="{k}.{i}" data-gab="{e(g)}" aria-label="lacuna {i + 1}"> <span>{e(fr)}</span></li>'
            for i, (g, fr) in enumerate(c["frases"]))
        corpo = (f'<p class="banco"><b>Banco de Números:</b> {e(c["banco"])}. Cada número entra uma vez, e três sobram.</p>'
                 f'<ol class="lacunas">{linhas}</ol>'
                 f'<button type="button" class="btn btn--sec" data-conferir>Conferir as respostas</button>')
    elif tipo == "associar":
        linhas = "".join(
            f'<li><span>{e(s)}</span><select data-k="{k}.{i}" data-gab="{e(g)}">'
            + "".join(f"<option>{e(o)}</option>" for o in [""] + c["opcoes"]) + "</select></li>"
            for i, (s, g) in enumerate(c["pares"]))
        corpo = f'<ol class="associar">{linhas}</ol><button type="button" class="btn btn--sec" data-conferir>Conferir as respostas</button>'
    elif tipo == "detalhes":  # campos agrupados, recolhíveis
        return (f'<details class="campo campo--det"><summary>{e(c["rotulo"])}</summary>' + "".join(campo(x) for x in c["campos"])
                + "</details>")
    elif tipo == "imagem":  # a história em imagem: o serviço chama o Claude e o modelo de imagem
        if PROF:
            return (f'<div class="campo">{rot}<p class="dica">Na página do participante, o botão “{e(c["botao"])}” envia o texto '
                    f'ao serviço, que devolve a imagem da cena (até três versões).</p></div>')
        return (f'<div class="campo imagem" data-imagem="{e(c["img"])}" data-de="{e(" ".join(c["de"]))}" data-rotulos="{e("|".join(c["rot"]))}">'
                f'{rot}<p class="dica">{e(c["aviso"])}</p>'
                f'<label class="imagem__aj"><span>Ajuste, se quiser (opcional)</span><input type="text" data-img-ajuste maxlength="300" placeholder="Por exemplo: à noite, na sala de controle, com mais pessoas"></label>'
                f'<p class="imagem__acoes"><button type="button" class="btn" data-img-pedir>{icone("image", "#FFFFFF", 20, 2)} {e(c["botao"])}</button>'
                f'<span class="imagem__rest" data-img-rest></span></p><p class="imagem__msg" data-img-msg aria-live="polite"></p>'
                f'<figure class="imagem__fig" data-img-fig hidden><img alt="A imagem gerada a partir do texto"><figcaption data-img-cena></figcaption>'
                f'<a class="btn btn--sec" data-img-baixar download="historia-do-futuro.jpg" href="#">Baixar a imagem</a></figure></div>')
    elif tipo == "tabela":
        cab = "".join(f"<th>{e(h['t'])}</th>" for h in c["colunas"])
        lin = ""
        for r in range(c["n"]):
            tds = ""
            for j, h in enumerate(c["colunas"]):
                kk = f"{k}.{r}.{j}"
                if h.get("opcoes"):
                    inp = f'<select data-k="{kk}" aria-label="{e(h["t"])}">' + "".join(f"<option>{e(o)}</option>" for o in [""] + h["opcoes"]) + "</select>"
                else:
                    inp = f'<textarea data-k="{kk}" rows="2" aria-label="{e(h["t"])}" placeholder="{e(h.get("ph", ""))}"></textarea>'
                tds += f'<td data-th="{e(h["t"])}">{inp}</td>'
            lin += f"<tr>{tds}</tr>"
        extra = ('<div class="mapa" data-mapa="' + k + '"></div>' if c.get("mapa") else "") + ('<div class="curva" data-curva="' + k + '"></div>' if c.get("curva") else "")
        corpo = f'<div class="tabela-w"><table class="tabela" data-tabela="{k}"><thead><tr>{cab}</tr></thead><tbody>{lin}</tbody></table></div>{extra}'
    return f'<div class="campo">{rot}{dica}{corpo}</div>'


def bloco_html(b, enc):
    tom = b["tom"]
    o = f'<section class="bloco" id="{b["id"]}" style="--tom:{tom}">'
    rot = f'{e(b["num"])} · {e(b["nome"].upper())}' if b.get("num") else e(b["nome"].upper())
    o += f'<div class="eyebrow"><span>{rot}</span><i></i></div>'
    ic = IC_BLOCO.get(b["nome"])
    o += (f'<div class="bloco__t"><span class="disco">{icone(ic)}</span><h2>{b["titulo"]}</h2></div>' if ic else f'<h2>{b["titulo"]}</h2>')
    if b.get("aviso"):
        o += f'<p class="caminho-aviso">{e(b["aviso"])}</p>'
    if b.get("pergunta"):
        o += f'<p class="pergunta">{e(b["pergunta"])}</p>'
    if b.get("capaz"):
        o += '<div class="capaz"><b>Ao término deste bloco, você será capaz de:</b><ol>' + "".join(f"<li>{e(x)}</li>" for x in b["capaz"]) + "</ol></div>"
    for it in b["itens"]:
        t = it["t"]
        if t == "conceito":
            o += f'<article class="conceito"><h3>{e(it["titulo"])}</h3>{it["html"]}'
            if it.get("fonte"):
                o += f'<p class="fonte">Fonte: {e(it["fonte"])}</p>'
            o += "</article>"
        elif t == "regua":
            o += f'<article class="regua"><h3>{e(it["titulo"])}</h3>{it["html"]}</article>'
        elif t == "atividade":
            meta = "".join(f"<div><span>{e(a)}</span><b>{e(v)}</b></div>" for a, v in it["meta"])
            passos = "".join(f"<li>{p}</li>" for p in it["passos"])
            titq = it["titulo"].replace('"', "")
            o += f'<article class="atividade" id="{it["id"]}">'
            o += f'<div class="atividade__cab"><span class="selo">ATIVIDADE · {e(it["tempo"])}</span>'
            if it.get("area"):
                o += f'<a class="selo selo--miro" href="{enc["miro"]}" target="_blank" rel="noopener">Miro · {e(it["area"])}</a>'
            o += f'</div><h3>{e(it["titulo"])}</h3>'
            if it.get("aviso_at"):
                o += f'<p class="caminho-aviso">{e(it["aviso_at"])}</p>'
            if it.get("perg"):
                o += f'<p class="pergunta pergunta--at">{e(it["perg"])}</p>'
            if it.get("pergs"):
                o += '<ol class="pergs">' + "".join(f"<li>{e(x)}</li>" for x in it["pergs"]) + "</ol>"
            o += f'<ol class="passos">{passos}</ol><div class="meta">{meta}</div>'
            if it.get("nota_at"):
                o += f'<p class="caminho-aviso caminho-aviso--neutro">{it["nota_at"]}</p>'
            if it.get("pontos") and it.get("pontos_aberto"):
                o += (f'<details class="pontos" open><summary>{e(it.get("pontos_titulo", "Os pontos que não podem faltar"))}'
                      '</summary><ul>' + "".join(f"<li>{p}</li>" for p in it["pontos"]) + "</ul></details>")
            if it.get("exemplo"):
                o += f'<div class="exemplo"><span>EXEMPLO, APENAS ILUSTRATIVO</span>{it["exemplo"]}</div>'
            if it.get("mentor") and not PROF:
                o += (f'<div class="pede-mentor"><span class="disco" style="--tom:#B04A1C">{icone("compass", tam=22)}</span>'
                      f'<span><b>Mentor da missão e da visão.</b> Peça: {e(it["mentor"])}</span>'
                      '<a class="btn btn--mentor" href="mentor.html" target="_blank" rel="noopener">Abrir o mentor</a></div>')
            if it["campos"]:
                o += '<div class="registro"><span class="registro__t">O SEU REGISTRO</span>' + "".join(campo(c) for c in it["campos"]) + "</div>"
            if it.get("aviso"):
                o += f'<p class="caminho-aviso caminho-aviso--neutro">{e(it["aviso"])}</p>'
            if it.get("pontos") and not it.get("pontos_aberto"):
                o += '<details class="pontos"><summary>Os pontos que não podem faltar</summary><ul>' + "".join(f"<li>{p}</li>" for p in it["pontos"]) + "</ul></details>"
            if not PROF:
                o += caixa_duvida(titq)
            if PROF:
                o += '<div class="prof"><span>VERSÃO DO PROFESSOR · CONDUÇÃO</span>'
                o += "<ul>" + "".join(f"<li>{p}</li>" for p in it.get("conducao", [])) + "</ul>"
                if it.get("resposta"):
                    o += f'<div class="prof__resp"><b>Resposta</b>{it["resposta"]}</div>'
                if it.get("debrief"):
                    o += '<div class="prof__resp"><b>Perguntas de fechamento da atividade</b><ul>' + "".join(f"<li>{p}</li>" for p in it["debrief"]) + "</ul></div>"
                o += "</div>"
            o += "</article>"
    o += "</section>"
    return o


PUBLICADOS = {3}
FASES = (("O caminho da EI", 4),)
ABRE_ENC = "2026-11-30"   # a página do encontro extra abre no dia do encontro, no horário de Brasília


def parada_antes(atual):
    """Parada da atividade antes do encontro, entre a imersão e o encontro extra, sem número (o encontro segue como 3)."""
    tag = "span" if PROF else "a"
    href = "" if PROF else ' href="preparacao.html"'
    if atual == 3:
        cls, rod, dat = "feito", "Rever a sua história", ""
    else:
        cls, rod = "aqui", "Você está aqui"
        dat = f' data-aqui-ate="{ABRE_ENC}" data-depois-txt="Rever a sua história"'
    return (f'<{tag} class="parada parada--antes {cls}" data-parada="antes" style="--tom:#2F6B6F"{href}{dat}>'
            f'<span class="parada__foto" style="background-image:url({img_url("pa.jpg")})"><span class="parada__ic">{icone("pen-line", tam=22)}</span></span>'
            f'<span class="parada__k">ANTES DO ENCONTRO · ATÉ 29/11</span>'
            f'<b>A história do futuro</b><em>Uma manhã de 2028 na EI, contada por você</em><small class="parada__c">{rod}</small></{tag}>')


def caminho_html(atual, grande=False):
    """Mapa do caminho: as três paradas do programa e, antes do encontro extra, a atividade de preparação.
    atual: 0 no Meu mapa, "prep" na página Antes do encontro, 3 na página do encontro."""
    o = f'<div class="rota rota--4{" rota--grande" if grande else ""}">'
    o += ('<svg class="rota__linha" viewBox="0 0 1000 200" preserveAspectRatio="none" aria-hidden="true">'
          '<path d="M125,62 C210,62 290,138 375,138 S540,62 625,62 S790,138 875,138"/></svg>')
    for n, nome, data, tom, prod, grupo in CAMINHO:
        if n == 3:
            o += parada_antes(atual)
        cls = "feito" if n < 3 else ("aqui" if n == atual else "")
        pub = n in PUBLICADOS
        tag = "a" if pub and not PROF else "span"
        href = f' href="e{n}.html"' if tag == "a" else ""
        trava = ""
        if pub and n != atual and not PROF:
            trava = f' data-abre="{ABRE_ENC}" data-abre-txt="Abre no dia 30/11" data-aqui-desde="{ABRE_ENC}"'
        foto = f'background-image:url({img_url(f"p{n}.jpg")})'
        rod = ("Você está aqui" if n == atual else ("Abrir o encontro" if pub else "Concluído"))
        o += (f'<{tag} class="parada {cls}{"" if pub else " parada--feita"}" data-parada="{n}" style="--tom:{tom}"{href}{trava}>'
              f'<span class="parada__foto" style="{foto}"><span class="parada__n">{n}</span><span class="parada__ic">{icone(IC_ENC[n], tam=22)}</span></span>'
              f'<span class="parada__k">{e(grupo.upper())} · {e(data.split(" · ")[0])}</span>'
              f'<b>{e(nome)}</b><em>{e(prod)}</em><small class="parada__c">{rod}</small></{tag}>')
    o += '<div class="rota__fases">' + "".join(f'<span style="grid-column:span {c}">{e(f)}</span>' for f, c in FASES) + "</div>"
    return o + "</div>"


def pagina(titulo, corpo, pg, fontes_css, extra_js="", n_enc=None):
    nav = "" if PROF else ('<nav class="nav"><a href="index.html">Meu mapa</a><a href="preparacao.html">Antes do encontro</a>'
                           '<a href="e3.html">Encontro extra</a><a href="mentor.html">Mentor</a><a href="mentoria.html">Mentoria</a></nav><span class="conta" data-conta></span>')
    if n_enc is None:
        n_enc = int(pg[1:]) if pg.startswith("e") and pg[1:].isdigit() else 0
    cfg = "" if PROF else f'<script>window.CM4AI={{api:{json.dumps(API)},encontro:{n_enc}}};</script>'
    selo = '<span class="selo-prof">VERSÃO DO PROFESSOR</span>' if PROF else ""
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title><meta name="robots" content="noindex">
<style>{fontes_css}{CSS}{CSS_ONS}</style></head>
<body data-pg="{pg}">
<header class="topo"><a class="marca" href="{'#' if PROF else 'index.html'}"><img src="{MARCA}" alt=""><span><b>GINO TERENTIM</b><i>RETHINKING LEARNING</i></span></a>{selo}{nav}</header>
<main>{corpo}</main>
<footer class="rodape"><span>Workshop EI · ONS · Encontro extra de missão e visão · 30 de novembro de 2026</span><span>Rethinking Learning</span></footer>
{cfg}<script>{JS}{extra_js}</script></body></html>"""


CSS_ONS = """
.rota--3{grid-template-columns:repeat(3,1fr)}.rota--3 .rota__fases{grid-template-columns:repeat(3,1fr)}
.rota--4{grid-template-columns:repeat(4,1fr)}.rota--4 .rota__fases{grid-template-columns:repeat(4,1fr)}
@media (max-width:760px){.rota--3,.rota--4{grid-template-columns:1fr}}
.trava{display:none}html.fechado main>*{display:none!important}html.fechado main>.trava{display:block!important}
.trava__acao{display:flex;flex-wrap:wrap;align-items:center;gap:14px;margin:6px 0 18px}
.cartao--destaque{box-shadow:0 0 0 4px #fff,0 0 0 7px var(--tom);margin:6px 0 26px}
.cartao--destaque[hidden]{display:none!important}.cartao--destaque>span:nth-child(2){display:flex;flex-direction:column;gap:4px}
.trava__acao .btn{width:auto}
.cartao--destaque .cartao__btn{margin-left:auto;flex:none;background:#fff;color:var(--tom);border-radius:10px;padding:12px 18px;font-weight:700;font-size:16px}
@media (max-width:760px){.cartao--destaque{flex-wrap:wrap}.cartao--destaque .cartao__btn{margin-left:0}}
.caminho-aviso{display:inline-block;margin:6px 0 10px;padding:6px 14px;border-radius:14px;background:#FBEEE5;color:#B04A1C;
  font-weight:700;font-size:14px;letter-spacing:.4px}
.caminho-aviso--neutro{background:#F1ECE4;color:#5A5045}
ol.pergs{margin:4px 0 12px;padding-left:22px}ol.pergs li{font-weight:700;margin:4px 0;line-height:1.4}
.campo--det{border:1.5px solid #E2D9CD;border-radius:12px;padding:8px 14px;margin:10px 0;background:#FBF8F3}
.campo--det summary{cursor:pointer;font-weight:700;color:#B04A1C;padding:4px 0}
.imagem{border:2px dashed #E7B59C;border-radius:14px;padding:12px 16px;background:#FDF6F1}
.imagem__aj{display:block;margin:8px 0}.imagem__aj span{display:block;font-size:14px;color:#6E6259;margin-bottom:4px}
.imagem__acoes{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:8px 0 4px}
.imagem__acoes .btn svg{vertical-align:-4px}.imagem__rest{font-size:14px;color:#6E6259}
.imagem__msg{font-size:15px;color:#B04A1C;font-weight:700;min-height:1px;margin:4px 0}
.imagem--gerando .imagem__msg::after{content:"";display:inline-block;width:14px;height:14px;margin-left:8px;border:2px solid #B04A1C;
  border-right-color:transparent;border-radius:50%;animation:gira .8s linear infinite;vertical-align:-2px}
@keyframes gira{to{transform:rotate(360deg)}}
.imagem__fig{margin:10px 0 4px}.imagem__fig img{width:100%;border-radius:12px;display:block;box-shadow:none}
.imagem__fig figcaption{font-size:14px;color:#6E6259;margin:6px 0 8px;font-style:italic}
.voz{margin:8px 0 4px}
.voz__acoes{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:6px 0 4px}
.voz__acoes .btn svg{vertical-align:-4px}.voz__acoes .btn[disabled]{opacity:.5;cursor:default}
.voz__tempo{font-size:15px;font-weight:700;color:#B04A1C;font-variant-numeric:tabular-nums}
.voz--gravando .voz__tempo::before{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;background:#C62828;
  margin-right:8px;animation:pisca 1s ease-in-out infinite}
@keyframes pisca{50%{opacity:.25}}
.voz--gravando [data-voz-gravar]{background:#2A211C}
.voz__roteiro{border:1.5px solid #E2D9CD;border-radius:12px;padding:8px 14px;margin:8px 0;background:#FBF8F3;font-size:15px}
.voz__roteiro p{margin:2px 0 6px;color:#5A5045}.voz__roteiro ol{margin:0;padding-left:20px}.voz__roteiro li{margin:3px 0;color:#5A5045}
.voz__roteiro li b{color:#2A211C}
.voz__msg{font-size:15px;color:#B04A1C;font-weight:700;min-height:1px;margin:4px 0}
.voz--ocupado .voz__msg::after{content:"";display:inline-block;width:14px;height:14px;margin-left:8px;border:2px solid #B04A1C;
  border-right-color:transparent;border-radius:50%;animation:gira .8s linear infinite;vertical-align:-2px}
textarea.sugerido{border-color:#E7B59C;background:#FDF6F1}
/* ---------- Mentor de experimentos: conversa no estilo de aplicativo de mensagens ---------- */
.mentorx{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:24px;margin-top:28px;align-items:start}
.zap{display:flex;flex-direction:column;height:min(78vh,760px);min-height:520px;border-radius:22px;overflow:hidden;border:1px solid var(--linha);box-shadow:0 10px 30px rgba(42,33,28,.12);background:#EFE6DA}
.zap__topo{display:flex;align-items:center;gap:12px;padding:12px 16px;background:var(--tinta);color:#FBEEE5}
.zap__av{flex:none;width:44px;height:44px;border-radius:50%;background:var(--lar);display:flex;align-items:center;justify-content:center}
.zap__topo b{display:block;font-size:16px;line-height:1.2}
.zap__topo i{font-style:normal;font-size:12.5px;color:#D9CBBE}
.zap__fundo{flex:1;overflow-y:auto;padding:18px 14px 10px;display:flex;flex-direction:column;gap:8px;
  background-color:#EFE6DA;background-image:radial-gradient(rgba(201,162,77,.22) 1.2px,transparent 1.3px),radial-gradient(rgba(176,74,28,.08) 1.2px,transparent 1.3px);background-size:26px 26px,26px 26px;background-position:0 0,13px 13px}
.zap__msg{max-width:84%;padding:9px 12px 6px;border-radius:14px;font-size:15.5px;line-height:1.5;color:var(--tinta);box-shadow:0 1px 1.5px rgba(42,33,28,.12);position:relative;word-wrap:break-word}
.zap__msg p{margin:0 0 .45em}
.zap__msg p:last-child{margin:0}
.zap__msg ul,.zap__msg ol{margin:.2em 0 .45em;padding-left:1.2em}
.zap__msg li{margin:.1em 0}
.zap__msg--mentor{align-self:flex-start;background:#FFFFFF;border-top-left-radius:4px}
.zap__msg--pessoa{align-self:flex-end;background:#FCDCC8;border-top-right-radius:4px}
.zap__meta{display:flex;justify-content:flex-end;align-items:center;gap:8px;font-size:11.5px;color:var(--fraco);margin-top:2px}
.zap__visto{color:#2F6B6F;font-weight:700;letter-spacing:-2px}
.zap__copiar{font:inherit;font-size:11.5px;font-weight:600;color:var(--lar);background:none;border:0;padding:0;cursor:pointer}
.zap__aviso{align-self:center;max-width:90%;text-align:center;font-size:13.5px;background:#FFF6E6;color:var(--corpo);border-radius:10px;padding:7px 12px;box-shadow:0 1px 1px rgba(42,33,28,.08)}
.zap__aviso .btn{display:inline-block;margin-top:8px}
.zap__digitando{display:flex;gap:5px;padding:12px 14px}
.zap__digitando span{width:8px;height:8px;border-radius:50%;background:var(--fraco);opacity:.4;animation:zapd 1.2s infinite}
.zap__digitando span:nth-child(2){animation-delay:.2s}
.zap__digitando span:nth-child(3){animation-delay:.4s}
.zap__chips{display:flex;flex-wrap:wrap;gap:8px;padding:8px 12px;background:#E7DCCD}
.zap__chips button{flex:none;font:inherit;font-size:13.5px;font-weight:600;color:var(--tinta);background:#FFFFFF;border:1px solid var(--linha);border-radius:999px;padding:6px 12px;cursor:pointer}
.zap__chips button:hover{border-color:var(--lar);color:var(--lar)}
.zap__chips button:disabled{opacity:.5;cursor:default}
.zap__barra{display:flex;align-items:flex-end;gap:10px;padding:10px 12px;background:#E7DCCD}
.zap__barra textarea{flex:1;resize:none;font:inherit;font-size:15.5px;line-height:1.45;border:0;border-radius:22px;padding:10px 16px;background:#fff;color:var(--tinta);max-height:140px;outline-offset:2px}
.zap__barra button{flex:none;width:46px;height:46px;border-radius:50%;border:0;background:var(--lar);display:flex;align-items:center;justify-content:center;cursor:pointer}
.zap__barra button:disabled{opacity:.55;cursor:default}
.zap__barra [hidden]{display:none!important}
.zap__mic{touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;transition:transform .15s,background .15s}
.zap__barra--gravando .zap__mic{background:#C8372A;transform:scale(1.14);box-shadow:0 0 0 7px rgba(200,55,42,.18)}
.zap__grava{flex:1;min-width:0;display:flex;align-items:center;gap:12px;min-height:46px;background:#fff;border-radius:23px;padding:0 4px 0 6px}
.zap__barra .zap__grava-x{width:38px;height:38px;background:transparent}
.zap__barra .zap__grava-ok{width:38px;height:38px;margin-left:auto}
.zap__ponto{flex:none;width:10px;height:10px;border-radius:50%;background:#C8372A;animation:zapp 1s infinite}
.zap__grava-t{flex:none;font-weight:700;font-variant-numeric:tabular-nums;color:var(--tinta)}
.zap__grava-dica{flex:1;min-width:0;font-size:13.5px;color:var(--fraco);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.zap__msg--audio{min-width:min(270px,84%)}
.zap__audio{display:flex;align-items:center;gap:10px;margin:2px 0 6px}
.zap__audio-ic{flex:none;width:34px;height:34px;border-radius:50%;background:var(--lar);display:flex;align-items:center;justify-content:center}
.zap__onda{flex:1;display:flex;align-items:center;gap:2px;height:24px}
.zap__onda i{flex:1;max-width:4px;height:35%;border-radius:2px;background:#B04A1C;opacity:.5}
.zap__onda i:nth-child(2n){height:60%}
.zap__onda i:nth-child(3n){height:85%}
.zap__onda i:nth-child(5n){height:45%}
.zap__onda i:nth-child(7n){height:100%}
.zap__audio-dur{flex:none;font-size:12.5px;color:var(--corpo);font-variant-numeric:tabular-nums}
.zap__transc{margin:0;padding-top:6px;border-top:1px solid rgba(176,74,28,.2);font-size:14.5px;color:var(--corpo)}
.mentorx__lado{display:flex;flex-direction:column;gap:14px}
.mentorx__card{background:var(--papel);border:1px solid var(--linha);border-radius:16px;padding:18px 20px}
.mentorx__card h3{font-size:18px;margin:0 0 .5em}
.mentorx__card p{margin:0;font-size:15px}
.mentorx__passos{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.mentorx__passos li{display:flex;gap:12px;align-items:flex-start;font-size:15px}
.mentorx__passos .disco{flex:none;width:38px;height:38px}
.mentorx__passos b{display:block;color:var(--tinta)}
.mentorx{grid-template-columns:1fr}
.zap{height:76vh}
.zap__chips{flex-wrap:nowrap;overflow-x:auto}
.zap__limpar{margin-left:auto;flex:none;background:transparent;border:1px solid rgba(251,238,229,.45);color:#FBEEE5;border-radius:999px;padding:6px 12px;font:inherit;font-size:12.5px;line-height:1.2;cursor:pointer}
.zap__limpar:hover{background:rgba(251,238,229,.12)}
/* Mentor da rede de campeões: conversa e painel da rede lado a lado */
.mentorx--rede{grid-template-columns:minmax(0,1fr) minmax(0,1.15fr)}
.mentorx--rede{grid-template-columns:1fr}
@media (max-width:860px){.mentorx{grid-template-columns:1fr}.zap{height:76vh}.zap__chips{flex-wrap:nowrap;overflow-x:auto}}
@media (max-width:900px){.mentorx--rede{grid-template-columns:1fr}}
.zap [hidden]{display:none!important}
.zap__ctx{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;padding:8px 14px;background:#F6F2EC;border-bottom:1px solid var(--linha)}
.zap__ctx span{font-size:12.5px;font-weight:700;letter-spacing:1px;color:var(--fraco);text-transform:uppercase}
.zap__ctx div{display:flex;gap:6px;align-items:center}
.zap__ctx button{border:1.5px solid var(--linha);background:#fff;border-radius:16px;padding:4px 12px;font:inherit;font-size:14px;cursor:pointer;color:var(--tinta)}
.zap__ctx button[aria-pressed=true]{background:var(--tinta);border-color:var(--tinta);color:#FBEEE5;font-weight:700}
.pede-mentor{display:flex;gap:12px;align-items:center;margin:12px 0;padding:10px 14px;border-radius:14px;background:#F1ECE4;border-left:6px solid #B04A1C}
.pede-mentor b{color:var(--tinta)}.pede-mentor a{margin-left:auto;white-space:nowrap}
@media (max-width:760px){.pede-mentor{flex-wrap:wrap}.pede-mentor a{margin-left:0}}
"""


def caixa_duvida(atividade, rotulo="Perguntar ao facilitador sobre essa atividade"):
    return (f'<div class="duvidas" data-duvida="{e(atividade)}"><p class="mentor"><button type="button" class="btn btn--mentor" data-duvida-abrir>{rotulo}</button></p>'
            '<div class="duvidas__form" hidden><label class="duvidas__l">A sua dúvida para o Gino Terentim<textarea rows="4" placeholder="Escreva a dúvida com o contexto da atividade. Use o papel das pessoas, e não o nome."></textarea></label>'
            '<div class="duvidas__acoes"><button type="button" class="btn" data-duvida-enviar>Enviar a dúvida</button><button type="button" class="btn btn--sec" data-duvida-cancelar>Cancelar</button></div></div>'
            '<p class="duvidas__msg" aria-live="polite"></p><div class="duvidas__lista"></div></div>')


def barra():
    return ('<div class="aviso-conta" data-aviso-conta hidden><b>Entre com o seu e-mail para gravar as respostas na sua página do encontro.</b> Sem entrar, elas ficam só neste navegador. <a class="btn" href="index.html">Entrar</a></div>'
            '<div class="barra"><span class="barra__s" data-salvo>As respostas ficam gravadas na sua página do encontro.</span>'
            '<button type="button" class="btn btn--sec" data-exportar>Exportar as minhas respostas</button>'
            '<button type="button" class="btn btn--sec" data-imprimir>Imprimir ou salvar em PDF</button></div>')


def trava_html(fst):
    """Antes do dia 30/11, a página do encontro mostra só este aviso e o caminho para a atividade antes do encontro.
    O instrutor vê a página completa (a sessão dele é reconhecida pelo serviço); ?previa também abre."""
    js = ('(function(){var p=/[?&]previa\\b/.test(location.search);try{var s=JSON.parse(localStorage.getItem("onsei:sessao")||"null");'
          'if(s&&s.instr)p=true}catch(x){}if(!p&&new Date()<new Date("' + ABRE_ENC + 'T00:00:00-03:00"))'
          'document.documentElement.classList.add("fechado")})();')
    return ('<script>' + js + '</script><div class="trava" data-trava>'
            f'<section class="capa capa--foto" style="--tom:#B04A1C{fst}"><p class="capa__k">ENCONTRO EXTRA · 30 DE NOVEMBRO DE 2026 · 14H</p>'
            '<h1>Esta página abre <em>no dia do encontro</em></h1>'
            '<p class="capa__l">As atividades do encontro são feitas em grupo, no dia 30 de novembro, das 14h às 17h. Até lá, a sua tarefa é a atividade antes do encontro: '
            'a sua história do futuro, até domingo, 29 de novembro.</p></section>'
            '<section class="bloco bloco--abre"><div class="trava__acao"><a class="btn btn--mentor btn--grande" href="preparacao.html">Responder à atividade antes do encontro</a></div>'
            '<h3>Onde estamos no caminho</h3>' + caminho_html("prep") + '</section></div>')


def trava_mentor_html():
    """Antes do dia 30/11, a página do mentor mostra só o aviso; o instrutor e ?previa abrem a página completa."""
    js = ('(function(){var p=/[?&]previa\\b/.test(location.search);try{var s=JSON.parse(localStorage.getItem("onsei:sessao")||"null");'
          'if(s&&s.instr)p=true}catch(x){}if(!p&&new Date()<new Date("' + ABRE_ENC + 'T00:00:00-03:00"))'
          'document.documentElement.classList.add("fechado")})();')
    return ('<script>' + js + '</script><div class="trava" data-trava>'
            '<section class="capa" style="--tom:#B04A1C"><p class="capa__k">ENCONTRO EXTRA · 30 DE NOVEMBRO DE 2026 · 14H</p>'
            '<h1>O mentor abre <em>no dia do encontro</em></h1>'
            '<p class="capa__l">O Mentor da missão e da visão acompanha as salas durante o encontro de 30 de novembro. Até lá, a sua tarefa é a atividade antes do encontro: '
            'a sua história do futuro.</p></section>'
            '<section class="bloco bloco--abre"><div class="trava__acao"><a class="btn btn--mentor btn--grande" href="preparacao.html">Responder à atividade antes do encontro</a></div></section></div>')


MENTOR_CHIPS = ["Teste a nossa frase", "Nos ajude a chegar à história comum", "O que preservar da missão atual?",
                "A sala não chega a um acordo"]


def mentor_html():
    passos = [("door-open", "#2F6B6F", "A sua sala", "Escolha a sala e o que vocês constroem agora: a missão ou a visão 2028."),
              ("pen-line", "#B5781E", "O rascunho", "Escreva ou cole a frase da sala, ou os trechos das histórias, e faça o pedido."),
              ("list-checks", "#B04A1C", "O teste", "O mentor aplica o teste da missão ou da visão e faz uma pergunta por vez."),
              ("users", "#4E6E8E", "A plenária", "A frase continua sendo da sala; o mentor ajuda a chegar à plenária com ela clara.")]
    sal = "".join(f'<button type="button" data-ctx-sala="{n}" aria-pressed="false">Sala {n}</button>' for n in (1, 2, 3))
    foc = ('<button type="button" data-ctx-foco="missao" aria-pressed="false">Missão</button>'
           '<button type="button" data-ctx-foco="visao" aria-pressed="false">Visão 2028</button>')
    return (trava_mentor_html() +
            '<section class="capa" style="--tom:#B04A1C"><p class="capa__k">ENCONTRO EXTRA · SALAS DA MISSÃO E DA VISÃO</p>'
            '<h1>Mentor da <em>missão e da visão</em></h1>'
            '<p class="capa__l">Uma conversa para a sua sala chegar à frase dela: o mentor conhece o que a EI construiu na imersão, aplica o teste da missão e o da visão '
            'e faz perguntas, uma por vez, a partir do que vocês escrevem.</p></section>'
            '<div class="mentorx"><div class="zap" data-mentor data-mentor-on="on-line · EI">'
            f'<header class="zap__topo"><span class="zap__av">{icone("compass", "#FFFFFF", 24)}</span><div><b>Mentor da missão e da visão</b><i data-mentor-status>on-line · EI</i></div>'
            '<button type="button" class="zap__limpar" data-mentor-limpar>Limpar conversa</button></header>'
            f'<div class="zap__ctx"><div><span>A sua sala</span>{sal}</div><div><span>Agora</span>{foc}</div></div>'
            '<div class="zap__fundo" data-mentor-lista aria-live="polite"></div>'
            '<div class="zap__chips" data-mentor-chips>' + "".join(f'<button type="button" data-chip="{e(c)}">{e(c)}</button>' for c in MENTOR_CHIPS) + '</div>'
            f'<form class="zap__barra" data-mentor-form><div class="zap__grava" data-mentor-grava hidden><button type="button" class="zap__grava-x" data-grava-cancelar aria-label="Cancelar o áudio">{icone("trash-2", "#6E6259", 22)}</button>'
            '<span class="zap__ponto" aria-hidden="true"></span><span class="zap__grava-t" data-grava-tempo>0:00</span><span class="zap__grava-dica" data-grava-dica>Solte para enviar</span>'
            f'<button type="button" class="zap__grava-ok" data-grava-enviar aria-label="Enviar o áudio" hidden>{icone("send-horizontal", "#FFFFFF", 20)}</button></div>'
            '<textarea rows="1" placeholder="Escreva uma mensagem" aria-label="A sua mensagem"></textarea>'
            f'<button type="button" class="zap__mic" data-mentor-mic aria-label="Segure para gravar uma mensagem de voz" hidden>{icone("mic", "#FFFFFF", 22)}</button>'
            f'<button type="submit" aria-label="Enviar">{icone("send-horizontal", "#FFFFFF", 22)}</button></form></div>'
            '<aside class="mentorx__lado"><div class="mentorx__card"><h3>Como o mentor ajuda</h3><ul class="mentorx__passos">'
            + "".join(f'<li><span class="disco" style="--tom:{t}">{icone(ic, "#FFFFFF", 20)}</span><span><b>{e(ti)}</b>{e(tx)}</span></li>' for ic, t, ti, tx in passos) +
            '</ul></div><div class="mentorx__card"><h3>Reserva</h3><p>As mensagens são processadas pela API da Anthropic e ficam na planilha privada do encontro, aberta apenas ao Gino Terentim. '
            'O que cada sala escreve, sem nomes, ajuda o mentor a formular as perguntas que faz às outras salas; ele nunca cita nem atribui o que alguém escreveu. '
            'As mensagens de voz são transcritas pela OpenAI: fica só o texto, e o áudio não é guardado. Use o papel das pessoas, e não o nome.</p></div>'
            '<div class="mentorx__card"><h3>Dúvidas sobre o método</h3><p>O mentor conversa sobre a frase da sua sala. Para uma dúvida sobre a atividade, chame o Gino Terentim no Zoom.</p></div></aside></div>')


def encontro_html(enc):
    foto = FOTO_ENC.get(enc["n"])
    fst = f';--foto:url({img_url(foto)})' if foto else ""
    o = "" if PROF else trava_html(fst)
    o += f'<section class="capa capa--foto" style="--tom:{enc["tom"]}{fst}"><p class="capa__k">ENCONTRO EXTRA · {e(enc["data"].upper())}</p><h1>{enc["titulo"]}</h1>'
    o += f'<p class="capa__l">{e(enc["lede"])}</p></section>'
    o += '<section class="bloco bloco--abre"><div class="capaz"><b>Ao término deste encontro, os participantes serão capazes de:</b><ol>' + "".join(f"<li>{e(x)}</li>" for x in enc["capaz"]) + "</ol></div>"
    o += "<h3>Onde estamos no caminho</h3>" + caminho_html(enc["n"])
    o += '<h3>Neste encontro</h3><ol class="indice">' + "".join(f'<li style="--tom:{b["tom"]}"><a href="#{b["id"]}"><b>{e(b["num"])}</b> {e(b["nome"])}</a><span>{e(b.get("constroi", ""))}</span></li>' for b in enc["blocos"]) + "</ol>"
    if not PROF:
        o += barra()
    o += "</section>"
    for b in enc["blocos"]:
        o += bloco_html(b, enc)
    if not PROF:
        o += '<section class="bloco">' + barra() + "</section>"
    return o


def preparacao_html(p):
    o = ('<section class="capa capa--foto" style="--tom:#B04A1C;--foto:url(' + img_url("e3.jpg") + ')"><p class="capa__k">ANTES DO ENCONTRO · ATÉ 29 DE NOVEMBRO DE 2026</p>'
         '<h1>A história <em>do futuro</em></h1><p class="capa__l">Uma manhã de 2028 na EI, contada por você, no presente e com os detalhes que quiser. '
         'A história é o ponto de partida da visão 2028 no encontro de 30 de novembro: na sala, cada um lê o trecho mais forte, e o grupo escreve a história comum.</p></section>')
    o += ('<section class="bloco bloco--abre">' + ("" if PROF else "<h3>Onde estamos no caminho</h3>" + caminho_html("prep") + barra())
          + "</section>")
    for b in p["blocos"]:
        o += bloco_html(b, p)
    if not PROF:
        o += '<section class="bloco">' + barra() + "</section>"
    return o


def fontes(inline):
    o = ""
    for peso, arq in ((400, "Poppins-Regular.ttf"), (500, "Poppins-Medium.ttf"), (700, "Poppins-Bold.ttf")):
        if inline:
            b = base64.b64encode(open(os.path.join(RAIZ, "src", "fonts", arq), "rb").read()).decode()
            src = f"url(data:font/ttf;base64,{b})"
        else:
            src = f"url(fonts/{arq})"
        o += f"@font-face{{font-family:Poppins;font-weight:{peso};src:{src} format('truetype');font-display:swap}}"
    return o


if PROF:
    MARCA = "data:image/png;base64," + base64.b64encode(open(os.path.join(RAIZ, "src", "logo-gt-mark.png"), "rb").read()).decode()
    corpo = ('<section class="capa" style="--tom:#E5662C"><p class="capa__k">VERSÃO DO PROFESSOR · ENCONTRO EXTRA · 30/11/2026</p>'
             '<h1>Missão e <em>visão 2028</em></h1><p class="capa__l">O mesmo workbook da equipe da EI, com a condução, as respostas e as perguntas de fechamento de cada atividade. '
             'Arquivo único, para uso fora da internet. Não publicar.</p></section>')
    if PREP:
        corpo += preparacao_html(PREP)
    for enc in ENCONTROS:
        corpo += encontro_html(enc)
    os.makedirs(os.path.join(RAIZ, "professor"), exist_ok=True)
    VER = sys.argv[2] if len(sys.argv) > 2 else "v3"
    open(os.path.join(RAIZ, "professor", f"Workshop_EI_ONS_Encontro-Extra_Workbook-Professor_{VER}.html"), "w", encoding="utf-8").write(
        pagina(f"{TITULO} · Workbook · Versão do professor · {VER}", corpo, "prof", fontes(True)))
    print("professor ok")
else:
    MARCA = "logo-gt-mark.png"
    D = os.path.join(RAIZ, "docs")
    shutil.rmtree(D, ignore_errors=True); os.makedirs(os.path.join(D, "fonts"))
    for f in os.listdir(os.path.join(RAIZ, "src", "fonts")):
        shutil.copy(os.path.join(RAIZ, "src", "fonts", f), os.path.join(D, "fonts", f))
    shutil.copy(os.path.join(RAIZ, "src", "logo-gt-mark.png"), D)
    shutil.copytree(os.path.join(RAIZ, "src", "img"), os.path.join(D, "img"))
    if os.path.isdir(os.path.join(RAIZ, "src", "miro")):   # imagens do quadro do Miro, servidas ao Miro por endereço
        shutil.copytree(os.path.join(RAIZ, "src", "miro"), os.path.join(D, "miro"))
    open(os.path.join(D, ".nojekyll"), "w").close()
    F = fontes(False)
    for enc in ENCONTROS:
        open(os.path.join(D, f"e{enc['n']}.html"), "w", encoding="utf-8").write(
            pagina(f"{TITULO} · Workbook · 30 de novembro", encontro_html(enc), f"e{enc['n']}", F))
    if PREP:
        open(os.path.join(D, "preparacao.html"), "w", encoding="utf-8").write(
            pagina(f"{TITULO} · Antes do encontro · A história do futuro", preparacao_html(PREP), "preparacao", F, n_enc=PREP["n"]))
    idx = ('<section class="capa capa--foto" style="--tom:#E5662C;--foto:url(img/capa.jpg)"><p class="capa__k">WORKSHOP EI · ONS · ENCONTRO EXTRA · 30 DE NOVEMBRO DE 2026</p>'
           '<h1>O seu mapa de <em>navegação</em></h1><p class="capa__l">A página de cada participante no encontro extra de missão e visão. Aqui ficam as instruções de cada atividade, '
           'com o mesmo texto dos slides e do quadro do Miro, e o registro das suas respostas.</p></section>')
    idx += ('<section class="entrada" data-entrada hidden><div class="entrada__f"><div class="eyebrow" style="--tom:#E5662C"><span>ACESSO · A SUA PÁGINA DO ENCONTRO</span><i></i></div>'
            '<h2>Entre com o seu <em>e-mail</em></h2>'
            '<form novalidate><label for="f-email"><b>E-mail corporativo</b></label><input id="f-email" name="email" type="email" autocomplete="email" required placeholder="nome@ons.org.br">'
            '<label for="f-codigo"><b>Código de quatro números</b></label><input id="f-codigo" name="codigo" type="password" inputmode="numeric" pattern="[0-9]{4}" maxlength="4" autocomplete="current-password" required placeholder="••••">'
            '<label for="f-nome"><b>Nome, no primeiro acesso</b></label><input id="f-nome" name="nome" type="text" autocomplete="name" placeholder="Nome e sobrenome">'
            '<button class="btn btn--grande" type="submit">Abrir a minha página</button><p class="entrada__aviso" data-aviso aria-live="polite"></p></form></div>'
            '<ol class="entrada__passos">'
            f'<li><span class="disco" style="--tom:#B04A1C">{icone("mail")}</span><div><b>O e-mail corporativo</b><p>O mesmo endereço do convite do encontro.</p></div></li>'
            f'<li><span class="disco" style="--tom:#2F6B6F">{icone("key-round")}</span><div><b>Um código seu</b><p>No primeiro acesso, você escolhe quatro números. Nos acessos seguintes, o mesmo código abre a sua página, em qualquer aparelho.</p></div></li>'
            f'<li><span class="disco" style="--tom:#5E7D52">{icone("map-pin")}</span><div><b>O seu registro, atividade a atividade</b><p>Cada resposta é gravada na sua página assim que você escreve e fica disponível em qualquer aparelho.</p></div></li></ol></section>')
    idx += ('<section class="mapa-curso" data-mapa-curso><div class="mapa-curso__cab"><div><div class="eyebrow" style="--tom:#E5662C"><span>O CAMINHO DA EI</span><i></i></div>'
            '<h2><span data-ola-bloco hidden>Olá, <span data-ola></span>. </span>O seu <em>caminho</em></h2>'
            f'<p data-ate="{ABRE_ENC}">Até 29 de novembro, responda à atividade antes do encontro: a sua história do futuro. A página do encontro extra abre no dia 30, para o encontro on-line das 14h às 17h, horário de Brasília.</p>'
            f'<p data-desde="{ABRE_ENC}" hidden>Hoje é o encontro on-line, das 14h às 17h, horário de Brasília. Abra o encontro extra e deixe esta página aberta junto com o Zoom.</p></div>'
            f'<span class="rosa" aria-hidden="true">{icone("compass", "#C9A24D", 120, 1.1)}</span></div>'
            f'<a class="cartao cartao--mentor cartao--destaque" href="preparacao.html" style="--tom:#2F6B6F" data-ate="{ABRE_ENC}"><span class="disco" style="--tom:#E5662C">{icone("pen-line")}</span><span><span class="cartao__k">RESPONDA ANTES DO ENCONTRO · ATÉ 29 DE NOVEMBRO</span><b>A história do futuro</b><i>Uma manhã de 2028 na EI, contada por você; o workbook desenha a cena da sua história</i></span><span class="cartao__btn">Responder agora</span></a>'
            f'<a class="cartao cartao--mentor cartao--destaque" href="e3.html" style="--tom:#B04A1C" data-desde="{ABRE_ENC}" hidden><span class="disco" style="--tom:#E5662C">{icone("sunrise")}</span><span><span class="cartao__k">HOJE · ENCONTRO ON-LINE DAS 14H ÀS 17H</span><b>O encontro extra</b><i>As instruções de cada atividade e o seu registro, junto com o Zoom e o Miro</i></span><span class="cartao__btn">Abrir o encontro</span></a>'
            + caminho_html(0, True) +
            '<div class="cards3 cards3--claro"><div><b>Como usar</b><p>Abra o encontro do dia e registre as suas respostas à medida que cada atividade acontece. Sem conexão, o registro fica neste navegador e segue para a sua página na alteração seguinte.</p></div>'
            '<div><b>O fio da imersão</b><p>O encontro extra completa a sexta construção da imersão de 22 e 23 de outubro: a missão e a visão 2028 da EI.</p></div>'
            '<div><b>Reserva dos seus dados</b><p>As respostas ficam na planilha privada do encontro, aberta apenas ao Gino Terentim, e na sua página, protegida pelo seu código. Use o papel das pessoas, e não o nome.</p></div></div>'
            f'<a class="cartao cartao--mentor" href="mentoria.html" style="--tom:#2A211C"><span class="disco" style="--tom:#E5662C">{icone("messages-square")}</span><span><span class="cartao__k">DEPOIS DO ENCONTRO</span><b>Dúvidas para o Gino Terentim</b><i>Pergunte sobre o método e as atividades; a resposta volta para a sua página e para o seu e-mail</i></span></a></section>')
    open(os.path.join(D, "index.html"), "w", encoding="utf-8").write(pagina(f"{TITULO} · Workbook digital", idx, "index", F))
    m = ('<section class="capa" style="--tom:#E5662C"><p class="capa__k">DEPOIS DO ENCONTRO</p><h1>Dúvidas para o <em>Gino Terentim</em></h1>'
         '<p class="capa__l">Pergunte sobre o método e sobre as atividades do encontro. A dúvida chega ao Gino Terentim, e a resposta volta para a sua página do workbook e para o seu e-mail.</p></section>'
         '<section class="bloco bloco--abre"><div class="abas" role="tablist" aria-label="Dúvidas para o Gino Terentim">'
         f'<button type="button" class="aba" role="tab" id="aba-nova" aria-controls="painel-nova" aria-selected="true" data-aba="nova">{icone("message-square-plus", "currentColor", 22, 2)}Nova dúvida</button>'
         f'<button type="button" class="aba" role="tab" id="aba-enviadas" aria-controls="painel-enviadas" aria-selected="false" tabindex="-1" data-aba="enviadas">{icone("inbox", "currentColor", 22, 2)}Dúvidas enviadas<span class="selo-n" data-naolidas-aba hidden></span></button></div>'
         '<div class="aba__painel" role="tabpanel" id="painel-nova" aria-labelledby="aba-nova" data-painel-aba="nova">'
         '<h2>Como <em>perguntar</em></h2><ol class="passos">'
         '<li>Entre no workbook com o e-mail da inscrição e o seu código de quatro números.</li>'
         '<li>Em cada atividade, use o botão <b>Perguntar ao facilitador sobre essa atividade</b>. Para uma dúvida geral, use o botão abaixo.</li>'
         '<li>A resposta aparece na aba <b>Dúvidas enviadas</b> e junto da atividade, e chega no seu e-mail. No menu, o item Mentoria mostra quantas respostas você ainda não leu.</li></ol>'
         + caixa_duvida("Dúvida geral", "Escrever uma dúvida geral") +
         '<div class="cards3"><div><b>Reserva</b><p>As dúvidas ficam na planilha privada do encontro, aberta apenas ao Gino Terentim. Use o papel das pessoas, e não o nome, e mantenha fora do texto os dados reservados da sua organização.</p></div>'
         '<div><b>Uma boa pergunta</b><p>Traz o contexto, o que você já tentou e o ponto exato da dúvida.</p></div>'
         '<div><b>Prazo</b><p>As dúvidas ficam abertas até 14 de dezembro de 2026, duas semanas depois do encontro.</p></div></div>'
         '<article class="regua"><h3>Exemplo de pergunta, apenas ilustrativo</h3><p>“No teste da missão, como saber se um verbo de ação se entende fora da área? '
         'Na minha sala, “habilitar” dividiu o grupo.”</p></article></div>'
         '<div class="aba__painel" role="tabpanel" id="painel-enviadas" aria-labelledby="aba-enviadas" data-painel-aba="enviadas" hidden>'
         '<h2>As suas <em>dúvidas</em></h2><p class="aba__nota">Cada resposta nova chega com o selo <b>Nova</b> e passa a constar como lida quando você abre esta aba.</p>'
         '<div class="duvidas__todas" data-duvidas-todas></div></div></section>')
    pn = ('<section class="capa" style="--tom:#2A211C"><p class="capa__k">ÁREA DO PROFESSOR</p><h1>Painel de <em>dúvidas</em></h1>'
          '<p class="capa__l">As dúvidas da equipe chegam aqui em tempo real. A resposta aparece no workbook do participante e vai para o e-mail dele.</p></section>'
          '<section class="bloco bloco--abre painel">'
          '<div class="painel__entrada" data-p-entrada><label class="duvidas__l">Chave do painel<input type="password" autocomplete="current-password" data-p-chave></label>'
          '<div class="duvidas__acoes"><button type="button" class="btn" data-p-entrar>Abrir o painel</button><button type="button" class="btn btn--sec" data-p-enviar-chave>Receber a chave no e-mail</button></div></div>'
          '<p class="duvidas__msg" data-p-msg aria-live="polite"></p>'
          '<div data-p-quadro hidden><div class="painel__topo"><div class="painel__n"><b data-p-ag>0</b><span>aguardando</span></div><div class="painel__n painel__n--ok"><b data-p-rp>0</b><span>respondidas</span></div>'
          '<div class="painel__f"><button type="button" class="chip-f" data-p-filtro="aguardando">Aguardando</button><button type="button" class="chip-f" data-p-filtro="respondidas">Respondidas</button><button type="button" class="chip-f" data-p-filtro="todas">Todas</button>'
          '<select data-p-enc><option value="0">Todos os encontros</option>' + '<option value="3">Encontro extra</option>' + '</select></div>'
          '<div class="painel__h"><span data-p-hora></span><button type="button" class="btn btn--sec" data-p-sair>Sair</button></div></div>'
          '<div data-p-lista></div></div></section>')
    open(os.path.join(D, "painel.html"), "w", encoding="utf-8").write(pagina(f"Painel de dúvidas · {TITULO}", pn, "painel", F, PAINEL_JS))
    open(os.path.join(D, "mentoria.html"), "w", encoding="utf-8").write(pagina(f"{TITULO} · Mentoria", m, "mentoria", F))
    MJS = open(os.path.join(RAIZ, "src", "mentor.js"), encoding="utf-8").read()
    open(os.path.join(D, "mentor.html"), "w", encoding="utf-8").write(pagina(f"{TITULO} · Mentor da missão e da visão", mentor_html(), "mentor", F, MJS))
    print("site ok")
