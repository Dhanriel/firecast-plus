"""Roda os modulos do plugin na lua54 do Firecast com o SDK simulado: executa os asserts de cada arquivo."""
import ctypes, os, sys

lua = ctypes.CDLL(os.path.join(os.environ["LOCALAPPDATA"], "Firecast", "lua54x64.dll"))
lua.luaL_newstate.restype = ctypes.c_void_p
for f, a in [("luaL_openlibs", [ctypes.c_void_p]),
             ("luaL_loadbufferx", [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_char_p]),
             ("lua_pcallk", [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ssize_t, ctypes.c_void_p]),
             ("lua_tolstring", [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p])]:
    getattr(lua, f).argtypes = a
lua.lua_tolstring.restype = ctypes.c_char_p


def rodar(nome, codigo):
    L = lua.luaL_newstate()
    lua.luaL_openlibs(L)
    r = lua.luaL_loadbufferx(L, codigo, len(codigo), ("@" + nome).encode(), b"t") or lua.lua_pcallk(L, 0, 0, 0, 0, None)
    if r != 0:
        sys.exit(f"FALHOU ({nome}): " + lua.lua_tolstring(L, -1, None).decode("utf-8", "replace"))
    print("ok", nome)


def ler_plugin(arq):
    return open(os.path.join("plugin", arq), "rb").read()


# ------------------------------------------------------------------ ui.dlua
TESTE_UI = b"""
local preso = false
local janelas = {}
local httpCalls = {}
VHD = {fileExists = function() return true end,
       deleteFile = function() if preso then error("Acesso negado [piscar.txt]") end end,
       openFile = function() return {write = function() end, close = function() end} end}
Internet = {newHTTPRequest = function(m, u)
    local req = {method = m, url = u, headers = {}, listeners = {}}
    function req:setRequestHeader(k, v) self.headers[k] = v end
    function req:addEventListener(e, fn) self.listeners[e] = fn end
    function req:send(b) self.body = b; httpCalls[#httpCalls + 1] = self end
    return req
end}
_obj_newObject = function(t)
    local o = {tipo = t, isObjectAlive = true, closed = false}
    function o:setParent() end
    function o:beginUpdate() end
    function o:setName(n) self.name = n end
    function o:setWidth() end
    function o:setHeight() end
    function o:setTitle() end
    function o:addEventListener(e, fn) self[e] = fn end
    function o:close() self.closed = true; self.isObjectAlive = false end
    janelas[#janelas + 1] = o
    return o
end
_gui_assignInitialParentForForm = function() end
GUI = {fromHandle = function(h) return h end}
require = function(n) if n == "utils.lua" then return {binaryEncode = function(b, _, t) return #t end} end return {} end
local ui = load(UI_SRC, "@ui.dlua")()
assert(ui.escrever("piscar.txt", "1") == true)
preso = true
assert(ui.escrever("piscar.txt", "1") == false)
-- cores nomeadas
assert(ui.corHex("Black") == "#000000" and ui.corHex("Gold") == "#FFD700" and ui.corHex("#ff00aa80") == "#FF00AA")
assert(ui.corHex("desconhecida", "#123456") == "#123456")
-- JSON encode/decode incluindo aspas escapadas e par substituto UTF-16 (emoji)
local enc = ui.jsonEncode({acao = "aplicar", texto = 'a "b" \\\\ c\\nd', tamanho = 14, ok = true})
local dec = ui.jsonDecode(enc)
assert(dec.acao == "aplicar" and dec.texto == 'a "b" \\\\ c\\nd' and dec.tamanho == 14 and dec.ok == true)
assert(ui.jsonString('{"title":"Jogo \\\\"Epic\\\\" \\\\uD83D\\\\uDE00"}', "title") == 'Jogo "Epic" \xf0\x9f\x98\x80')
assert(ui.jsonUnescape("a\\\\uD800b") == "ab") -- substituto solitario descartado
-- HTTP helper manda X-Firecast-Plus
ui.httpHelper("POST", "/piscar", {x = 1})
assert(#httpCalls == 1 and httpCalls[1].headers["X-Firecast-Plus"] == "1" and httpCalls[1].url:find("127.0.0.1:47821/piscar", 1, true))
-- singleton de janela fecha a anterior
local f1 = ui.janela("frmTeste", "T1", 100, 100)
local f2 = ui.janela("frmTeste", "T2", 100, 100)
assert(f1.closed == true and f2.closed == false)
"""
rodar("ui.dlua", b"UI_SRC = [==[" + ler_plugin("ui.dlua") + b"]==]\n" + TESTE_UI)

# ------------------------------------------------------------------ chatinfo.dlua
TESTE_CHATINFO = """
require = function() return {} end
Firecast = {getCurrentUser = function() return {login = "eu"} end}
local info = load(CI_SRC, "@chatinfo.dlua")()
local k1, n1, g1 = info.aba({room = {codigoInterno = 1, nome = "M"}, chat = {medium = {kind = "pvtOnRoom"}}, pvtPlayer = {login = "alice", nick = "[§K2]Alice"}})
local k2, n2, g2 = info.aba({room = {codigoInterno = 1, nome = "M"}, chat = {medium = {kind = "pvtOnRoom"}}, pvtPlayer = {login = "bob", nick = "Bob"}})
assert(k1 ~= k2 and n1 == "Privado: Alice" and n2 == "Privado: Bob" and not g1 and not g2)
local kd, nd, gd = info.aba({room = nil, player = {login = "carl", nick = "Carl"}, chat = {medium = {kind = "direct"}}})
assert(kd == "direct:carl" and nd == "Direto: Carl" and not gd)
local kg, ng, gg = info.aba({
    room = {codigoInterno = 1, nome = "M", findJogador = function(_, l) return {login = l, nick = l:upper()} end},
    chat = {medium = {kind = "groupPvtOnRoom", groupId = "abcdef123456"}, participants = {"eu", "ana", "leo"}},
})
assert(kg == "group:abcdef123456" and ng == "Grupo: ANA, LEO" and gg == true)
""".encode("utf-8")
rodar("chatinfo.dlua", b"CI_SRC = [==[" + ler_plugin("chatinfo.dlua") + b"]==]\n" + TESTE_CHATINFO)

# ------------------------------------------------------------------ previa.dlua + turno.dlua + palavras.dlua
STUB_MOD = """
NDB = {load = function() return {} end}
Firecast = {Messaging = {listen = function() end}, getCurrentUser = function() return {login = "eu"} end}
Internet = {httpEncode = function(s) return s end}
Audio = {play = function() return {onError = function() end} end}
require = function(n)
    if n == "utils.lua" then return {
        binaryEncode = function(_, _, t) return #t end,
        removerAcentos = function(s) return (s:gsub("é", "e"):gsub("ã", "a")) end,
    } end
    return {}
end
local UI_MOD = load(UI_SRC, "@ui.dlua")()
local CI_MOD = load(CI_SRC, "@chatinfo.dlua")()
require = function(n)
    if n == "ui.dlua" then return UI_MOD end
    if n == "chatinfo.dlua" then return CI_MOD end
    if n == "utils.lua" then return {
        binaryEncode = function(_, _, t) return #t end,
        removerAcentos = function(s) return (s:gsub("é", "e"):gsub("ã", "a")) end,
    } end
    if n == "palavras.dlua" then return {tocar = function() end} end
    return {}
end
""".encode("utf-8")
for nome in ("previa.dlua", "turno.dlua"):
    src = b"UI_SRC = [==[" + ler_plugin("ui.dlua") + b"]==]\nCI_SRC = [==[" + ler_plugin("chatinfo.dlua") + b"]==]\n" + STUB_MOD + ler_plugin(nome)
    rodar(nome, src)

# ------------------------------------------------------------------ palavras.dlua (Talemark, palavra inteira, forcar)
TESTE_PALAVRAS = """
local cfg = {}
local toques = 0
local listeners = {}
NDB = {load = function() return cfg end}
Firecast = {Messaging = {listen = function(n, fn) listeners[n] = fn end}, getCurrentUser = function() return {login = "eu"} end}
Audio = {play = function() toques = toques + 1; return {onError = function() end} end}
require = function(n)
    if n == "ui.dlua" then return {novo = function() end} end
    if n == "chatinfo.dlua" then return {souEu = function() return false end} end
    if n == "utils.lua" then return {removerAcentos = function(s) return (s:gsub("á", "a"):gsub("é", "e"):gsub("ã", "a"):gsub("Ã", "a")) end} end
    return {}
end
local P = load(PAL_SRC, "@palavras.dlua")()
assert(P.adicionar("dragão") == true and P.adicionar("DRAGÃO") == false)
assert(P.achar("[§K4]o [§K2]dra[§K3]gão atacou!") == "dragão")
assert(P.adicionar("sol") == true)
cfg.palavraInteira = false
assert(P.achar("soldado") == "sol")
cfg.palavraInteira = true
assert(P.achar("soldado") == nil and P.achar("o sol brilha") == "sol")
P.tocar(nil, false)
P.tocar(nil, false)
assert(toques == 1) -- cooldown de 2s
P.tocar(nil, true)
assert(toques == 2) -- forcar ignora cooldown
""".encode("utf-8")
rodar("palavras.dlua", b"PAL_SRC = [==[" + ler_plugin("palavras.dlua") + b"]==]\n" + TESTE_PALAVRAS)

# ------------------------------------------------------------------ piscar.dlua (HTTP + migracao/poda)
TESTE_PISCAR = b"""
local cfg = {dados = table.concat({
    "m|10\t1\tMesa 10",
    "a|10|pvtOnRoom:nil:nil:nil:nil\t1\tPrivado legado",
    "a|10|group:1\t0\tGrupo silenciado",
    "a|10|group:2\t1\tG2", "a|10|group:3\t1\tG3", "a|10|group:4\t1\tG4", "a|10|group:5\t1\tG5",
    "a|10|group:6\t1\tG6", "a|10|group:7\t1\tG7", "a|10|group:8\t1\tG8", "a|10|group:9\t1\tG9",
    "a|10|group:10\t1\tG10", "a|10|group:11\t1\tG11", "a|10|group:12\t1\tG12", "a|10|group:13\t1\tG13",
    "a|10|group:14\t1\tG14", "a|10|group:15\t1\tG15", "a|10|group:16\t1\tG16", "a|10|group:17\t1\tG17",
}, "\\n")}
local httpCalls, listeners = {}, {}
NDB = {load = function() return cfg end}
Firecast = {Messaging = {listen = function(n, fn) listeners[n] = fn end}, getCurrentUser = function() return {login = "eu"} end}
local UI = {novo = function() end, httpHelper = function(m, p) httpCalls[#httpCalls + 1] = {m, p} end}
local CI = {
    souEu = function() return false end,
    mesa = function() return "10", "Mesa 10" end,
    aba = function() return "room", "Chat principal", false end,
}
require = function(n)
    if n == "ui.dlua" then return UI end
    if n == "chatinfo.dlua" then return CI end
    return {}
end
load(PIS_SRC, "@piscar.dlua")()
assert(not cfg.dados:find("pvtOnRoom:nil:nil:nil:nil", 1, true)) -- legado quebrado removido
assert(cfg.dados:find("a|10|group:1\t0\tGrupo silenciado", 1, true)) -- silenciado preservado
assert(not cfg.dados:find("a|10|group:2\t1\tG2", 1, true)) -- grupo antigo intacto podado
assert(cfg.dados:find("a|10|group:17\t1\tG17", 1, true)) -- grupo recente preservado
listeners.ChatMessage({})
assert(#httpCalls == 1 and httpCalls[1][1] == "POST" and httpCalls[1][2] == "/piscar")
"""
rodar("piscar.dlua", b"PIS_SRC = [==[" + ler_plugin("piscar.dlua") + b"]==]\n" + TESTE_PISCAR)

# ------------------------------------------------------------------ retomar.dlua (sem popup fixo, NDB, nomes)
TESTE_RETOMAR = b"""
local cfg = {dados = "123\thttps://vtt.firecast.app/artifacts/rooms/123\tSala de teste"}
local listeners, timers, abertos, arquivos, controles = {}, {}, {}, {["retomar.ativo"] = "1"}, {}
local janelasAbertas = 0
NDB = {load = function() return cfg end}
Firecast = {Messaging = {listen = function(nome, fn) listeners[nome] = fn end}}
GUI = {asyncOpenFirecastURI = function(uri, opcoes) abertos[#abertos + 1] = {uri, opcoes} end}
VHD = {
    fileExists = function(nome) return arquivos[nome] ~= nil end,
    deleteFile = function(nome) arquivos[nome] = nil end,
    openFile = function(nome) local valor = arquivos[nome]; return {size = #valor, read = function(_, bytes) for i = 1, #valor do bytes[i] = valor:byte(i) end return #valor end, close = function() end} end,
}
local UI = {
    janela = function(nome) janelasAbertas = janelasAbertas + 1; local f = {endUpdate = function() end, show = function() end, close = function() end}; return f, {} end,
    novo = function(_, _, props) props = props or {}; local c = {checked = props.checked, text = props.text, addEventListener = function(self, event, fn) self[event] = fn end, destroy = function() end}; controles[#controles + 1] = c; return c end,
}
setTimeout = function(fn, ms) timers[#timers + 1] = {fn = fn, ms = ms} end
require = function(n) if n == "ui.dlua" then return UI end end
local retomar = load(RETOMAR_SRC, "@retomar.dlua")()
-- migrou retomar.ativo -> cfg.ativo e apagou o arquivo legado
assert(cfg.ativo == true and arquivos["retomar.ativo"] == nil)
assert(#timers == 1 and timers[1].ms == 1000)
-- primeira execucao com sala salva abre a janela de controle (sem janela fixa "Firecast Plus")
timers[1].fn()
assert(janelasAbertas == 1)
-- desliga e confirma
for _, c in ipairs(controles) do
    if c.checked == true then c.checked = false end
    if c.text == "Confirmar escolha" then c.onClick() end
end
assert(cfg.ativo == false and cfg.controleEscolhido == true)
-- ignora me=false e links nao oficiais
listeners.MesaJoined({me = false, room = {firecastURI = "https://vtt.firecast.app/artifacts/rooms/456", nome = "Ignorar"}})
assert(not cfg.dados:find("456", 1, true))
listeners.MesaJoined({me = true, room = {firecastURI = "https://example.com/rooms/789", nome = "Nao salvar"}})
assert(not cfg.dados:find("789", 1, true))
listeners.MesaJoined({me = true, room = {firecastURI = "https://vtt.firecast.app/artifacts/rooms/456", nome = "Outra sala"}})
assert(cfg.dados:find("456\thttps://vtt.firecast.app/artifacts/rooms/456\tOutra sala", 1, true))
-- reabre controle via retomar.abrir(), liga e confirma
controles = {}
retomar.abrir()
for _, c in ipairs(controles) do
    if c.checked == false then c.checked = true end
    if c.text == "Confirmar escolha" then c.onClick() end
end
assert(cfg.ativo == true and #timers == 3 and timers[2].ms == 3000 and timers[3].ms == 4500)
timers[2].fn()
assert(#abertos == 1 and abertos[1][1] == "https://vtt.firecast.app/artifacts/rooms/123")
assert(abertos[1][2].newTab and abertos[1][2].autoFocus)
listeners.MesaParted({me = false, room = {firecastURI = "https://vtt.firecast.app/artifacts/rooms/456"}})
assert(cfg.dados:find("456", 1, true))
listeners.MesaParted({me = true, room = {firecastURI = "https://vtt.firecast.app/artifacts/rooms/456"}})
assert(not cfg.dados:find("456", 1, true))
-- sem salas salvas, nao abre nenhuma janela na inicializacao
cfg = {dados = ""}
janelasAbertas = 0
timers = {}
load(RETOMAR_SRC, "@retomar_vazio.dlua")()
timers[1].fn()
assert(janelasAbertas == 0)
"""
rodar("retomar.dlua", b"RETOMAR_SRC = [==[" + ler_plugin("retomar.dlua") + b"]==]\n" + TESTE_RETOMAR)

# ------------------------------------------------------------------ aura.dlua (cores nomeadas + 5 estilos + token retangular)
TESTE_AURA = b"""
NDB = {load = function() return {} end}
require = function() return {} end
local UI_MOD = load(UI_SRC, "@ui.dlua")()
require = function(n) if n == "ui.dlua" then return UI_MOD end return {} end
local Aura = load(AURA_SRC, "@aura.dlua")()
assert(#Aura.ESTILOS == 5)
local bitmap = {}
local token = {
    userData = {},
    image = {x = 10, y = 20, width = 80, height = 120},
    canvas = {findByName = function() return nil end, addBitmap = function() return bitmap end},
}
Aura.aplicar({sendDelayedUpdates = function() end}, token, {ligada = true, estilo = "chamas", cor = "Gold", tamanho = "2", forca = "2", url = "https://example.com/a.gif"})
assert(bitmap.colorMask == "#FFD700")
assert(math.abs(bitmap.width - (120 / 0.4)) < 0.01) -- maior lado (120)
local lido = Aura.ler(token)
assert(lido.cor == "#FFD700" and lido.estilo == "chamas")
"""
rodar("aura.dlua", b"UI_SRC = [==[" + ler_plugin("ui.dlua") + b"]==]\nAURA_SRC = [==[" + ler_plugin("aura.dlua") + b"]==]\n" + TESTE_AURA)

# ------------------------------------------------------------------ autonick.dlua
TESTE_AUTONICK = """
local cfg = {}
local enviadas, imps = {}, {}
NDB = {load = function() return cfg end}
Firecast = {Messaging = {listen = function() end}, getMesas = function() return {} end}
setTimeout = function() end
require = function(n)
    if n == "ui.dlua" then return {novo = function() end} end
    if n == "chatinfo.dlua" then return {nick = function(j) return j.nick end} end
    return {}
end
local AN = load(AN_SRC, "@autonick.dlua")()
assert(AN.resolverNick(1, 42, "[§K2]Kael") == "Kael")
assert(AN.salvarVinculo(1, 42, "[§K4]Kael O Mago", "https://img/a.png") == true)
assert(AN.resolverNick(1, 42, "Kael") == "[§K4]Kael O Mago")
local mesa = {
    codigoInterno = 1,
    meuJogador = {login = "eu", nick = "Outro", personagemPrincipal = 42},
    chat = {
        enviarMensagem = function(_, m) enviadas[#enviadas + 1] = m end,
        setImpersonation = function(_, o) imps[#imps + 1] = o end,
    },
    findBibliotecaItem = function(_, id) return {codigoInterno = id, nome = "Kael"} end,
}
cfg.personificar = true
assert(AN.processarMesa(mesa, false) == true)
assert(#enviadas == 1 and enviadas[1] == "/nick [§K4]Kael O Mago")
assert(#imps == 1 and imps[1].avatar == "https://img/a.png")
-- nao repete se personagemPrincipal nao mudou
assert(AN.processarMesa(mesa, false) == false and #enviadas == 1)
-- ao trocar personagem, usa nome da ficha quando nao ha vinculo salvo
mesa.meuJogador.personagemPrincipal = 99
mesa.findBibliotecaItem = function(_, id) return {codigoInterno = id, nome = "Lyra"} end
assert(AN.processarMesa(mesa, false) == true)
assert(#enviadas == 2 and enviadas[2] == "/nick Lyra")
""".encode("utf-8")
rodar("autonick.dlua", b"AN_SRC = [==[" + ler_plugin("autonick.dlua") + b"]==]\n" + TESTE_AUTONICK)

# ------------------------------------------------------------------ npc.dlua + modelos.dlua + logs.dlua + turno condicoes + mapa.dlua
TESTE_NOVOS = """
local cfg = {}
NDB = {load = function() return cfg end}
Firecast = {Messaging = {listen = function() end}, getCurrentUser = function() return {login = "eu"} end}
Audio = {play = function() return {onError = function() end} end}
SceneLib = {registerPlugin = function() end}
require = function(n)
    if n == "ui.dlua" then return {novo = function() end, corHex = function(c, d) return c or d end} end
    if n == "chatinfo.dlua" then return {nick = function(j) return j.nick end} end
    if n == "utils.lua" then return {removerAcentos = function(s) return (s:gsub("é", "e"):gsub("ã", "a")) end} end
    if n == "palavras.dlua" then return {tocar = function() end} end
    return {}
end
-- npc
local NPC = load(NPC_SRC, "@npc.dlua")()
assert(NPC.adicionar(10, "Bardo", "https://a/b.png") == true)
assert(#NPC.lista(10) == 1 and NPC.lista(10)[1].nome == "Bardo")
NPC.remover(10, "bardo")
assert(#NPC.lista(10) == 0)
-- modelos
cfg = {}
local MOD = load(MOD_SRC, "@modelos.dlua")()
assert(MOD.adicionar("Ataque", "acao", "Ataca\\ncom força!") == true)
assert(#MOD.lista() == 1 and MOD.lista()[1].modo == "acao" and MOD.lista()[1].texto:find("força", 1, true))
MOD.remover("ataque")
assert(#MOD.lista() == 0)
-- logs
local LOG = load(LOG_SRC, "@logs.dlua")()
local recs = {
    {timestamp = 1700000000, entity = {nick = "[§K2]Aria"}, msg = {content = "Lanço bola de fogo!"}},
    {timestamp = 1700000010, entity = {nick = "Kael"}, msg = {content = "Curar ferimentos"}},
}
local filt = LOG.filtrar(recs, "fogo")
assert(#filt == 1 and filt[1]:find("Aria: Lanço bola de fogo!", 1, true))
-- turno condicoes
local TUR = load(TUR_SRC, "@turno.dlua")()
local conds = TUR.lerCondicoes(TUR.serializarCondicoes({
    {nome = "Aria", condicao = "Veneno", rodadas = 1},
    {nome = "Aria", condicao = "Escudo", rodadas = 2},
    {nome = "Aria", condicao = "Marca", rodadas = 0},
    {nome = "Kael", condicao = "Fogo", rodadas = 1},
}))
local ficam, exp = TUR.avancarCondicoes(conds, "aria")
assert(#exp == 1 and exp[1].condicao == "Veneno")
assert(#ficam == 3)
-- mapa AoE + condicoes
local MAPA = load(MAPA_SRC, "@mapa.dlua")()
for _, f in ipairs({"circulo", "cone", "linha", "quadrado"}) do
    local p = MAPA.pathAoE(f, 3, 70, 45)
    assert(p:sub(1, 2) == "M " and p:sub(-1) == "Z", f)
end
local ops = {}
local tok = {
    userData = {}, image = {x = 0, y = 0, width = 70, height = 70},
    canvas = {
        findByName = function() return nil end,
        addPath = function() local o = {}; ops[#ops + 1] = o; return o end,
        addText = function() local o = {}; ops[#ops + 1] = o; return o end,
    },
}
MAPA.aplicarCondicoes({sendDelayedUpdates = function() end}, tok, {"fogo", "veneno"})
assert(tok.userData.fcplusCondicoes == "fogo,veneno" and #ops == 4)
""".encode("utf-8")
rodar("novos_modulos", (
    b"NPC_SRC = [==[" + ler_plugin("npc.dlua") + b"]==]\n"
    b"MOD_SRC = [==[" + ler_plugin("modelos.dlua") + b"]==]\n"
    b"LOG_SRC = [==[" + ler_plugin("logs.dlua") + b"]==]\n"
    b"TUR_SRC = [==[" + ler_plugin("turno.dlua") + b"]==]\n"
    b"MAPA_SRC = [==[" + ler_plugin("mapa.dlua") + b"]==]\n"
    + TESTE_NOVOS
))
